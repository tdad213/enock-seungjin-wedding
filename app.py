"""강에녹 ♥ 유승진 모바일 청첩장 (공개 웹 버전).

Flask 웹앱: templates/index.html(청첩장 화면) + static/photos(웨딩 사진 35장).
하객 미니미는 SQLite(minimis.db)에 저장해 모든 방문자가 같은 정원을 본다.
"""

import hashlib
import os
import sqlite3
import time

from flask import Flask, jsonify, render_template, request, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PHOTO_DIR = os.path.join(BASE_DIR, "static", "photos")
DB_PATH = os.environ.get("MINIMIS_DB") or os.path.join(BASE_DIR, "minimis.db")

# 화면(빌더)에서 고를 수 있는 값만 저장한다. 색상·소품 값이 SVG에 그대로 들어가므로 화이트리스트로 제한한다.
SPECIES = {"human", "rabbit", "bear", "cat", "dog"}
HAIRS = {"fluffy", "bangs", "long", "bun"}
OUTFITS = {"suit", "dress", "beige", "knit", "hanbok", "tux", "wedding"}
PROPS = {"", "💐", "🎈", "📸", "💖"}
HAIR_COLORS = {"#3A2A24", "#7B543E", "#C99B6B", "#F7C9D4", "#FFF8EE", "#4A3228"}

NAME_MAX = 14
MSG_MAX = 140
POSTS_PER_HOUR = 30  # 같은 IP가 한 시간에 남길 수 있는 미니미 수 (스팸 방지)

app = Flask(__name__)


def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS minimis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                msg TEXT NOT NULL,
                species TEXT NOT NULL DEFAULT 'human',
                hair TEXT NOT NULL DEFAULT 'fluffy',
                hair_color TEXT NOT NULL DEFAULT '#3A2A24',
                outfit TEXT NOT NULL DEFAULT 'suit',
                prop TEXT NOT NULL DEFAULT '',
                owner_hash TEXT,
                created_at REAL NOT NULL
            )
            """
        )


def hash_token(token):
    if not token:
        return None
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def row_to_item(row, owner_hash):
    return {
        "id": row["id"],
        "name": row["name"],
        "msg": row["msg"],
        "species": row["species"],
        "hair": row["hair"],
        "hairColor": row["hair_color"],
        "outfit": row["outfit"],
        "prop": row["prop"],
        "ts": int(row["created_at"] * 1000),
        "mine": bool(owner_hash) and row["owner_hash"] == owner_hash,
    }


_rate = {}  # ip -> [타임스탬프, ...]


def rate_limited(ip):
    now = time.time()
    hits = [t for t in _rate.get(ip, []) if now - t < 3600]
    _rate[ip] = hits
    return len(hits) >= POSTS_PER_HOUR


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/healthz")
def healthz():
    return jsonify(ok=True)


@app.route("/photos/<path:filename>")
def photos(filename):
    return send_from_directory(PHOTO_DIR, filename, max_age=31536000)


@app.route("/api/minimis", methods=["GET"])
def list_minimis():
    owner_hash = hash_token(request.headers.get("X-Owner-Token"))
    with db() as conn:
        rows = conn.execute("SELECT * FROM minimis ORDER BY created_at DESC, id DESC").fetchall()
    items = [row_to_item(r, owner_hash) for r in rows]
    return jsonify(count=len(items), minimis=items)


@app.route("/api/minimis", methods=["POST"])
def create_minimi():
    ip = (request.headers.get("X-Forwarded-For") or request.remote_addr or "").split(",")[0].strip()
    if rate_limited(ip):
        return jsonify(error="잠시 후에 다시 남겨 주세요."), 429

    data = request.get_json(silent=True) or {}
    name = " ".join(str(data.get("name") or "").split())
    msg = " ".join(str(data.get("msg") or "").split())
    if not name or not msg:
        return jsonify(error="성함과 축하 메시지를 모두 적어 주세요."), 400
    if len(name) > NAME_MAX or len(msg) > MSG_MAX:
        return jsonify(error="성함은 14자, 메시지는 140자까지 쓸 수 있어요."), 400

    species = data.get("species") if data.get("species") in SPECIES else "human"
    hair = data.get("hair") if data.get("hair") in HAIRS else "fluffy"
    hair_color = data.get("hairColor") if data.get("hairColor") in HAIR_COLORS else "#3A2A24"
    outfit = data.get("outfit") if data.get("outfit") in OUTFITS else "suit"
    prop = data.get("prop") if data.get("prop") in PROPS else ""
    owner_hash = hash_token(request.headers.get("X-Owner-Token"))

    with db() as conn:
        cur = conn.execute(
            """INSERT INTO minimis (name, msg, species, hair, hair_color, outfit, prop, owner_hash, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (name, msg, species, hair, hair_color, outfit, prop, owner_hash, time.time()),
        )
        new_id = cur.lastrowid
        row = conn.execute("SELECT * FROM minimis WHERE id = ?", (new_id,)).fetchone()

    _rate.setdefault(ip, []).append(time.time())
    return jsonify(minimi=row_to_item(row, owner_hash)), 201


@app.route("/api/minimis/<int:minimi_id>", methods=["DELETE"])
def delete_minimi(minimi_id):
    owner_hash = hash_token(request.headers.get("X-Owner-Token"))
    with db() as conn:
        row = conn.execute("SELECT * FROM minimis WHERE id = ?", (minimi_id,)).fetchone()
        if row is None:
            return jsonify(error="이미 삭제되었어요."), 404
        if not owner_hash or row["owner_hash"] != owner_hash:
            return jsonify(error="내가 남긴 미니미만 삭제할 수 있어요."), 403
        conn.execute("DELETE FROM minimis WHERE id = ?", (minimi_id,))
    return jsonify(ok=True, id=minimi_id)


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
