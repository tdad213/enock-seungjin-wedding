# 강에녹 ♥ 유승진 모바일 청첩장

2027년 4월 10일 토요일 오후 12시 30분 · 선학컨벤션 1층 블리스홀

카카오톡이나 브라우저에서 링크만 누르면 누구나 열 수 있는 공개 웹 청첩장입니다.
피클(Pickle) 앱 없이도 열리고, 하객이 남긴 미니미와 축하 메시지는 서버에 저장되어
모든 방문자가 같은 "하객 미니미 축하 정원"을 함께 봅니다.

## 구성

- `templates/index.html` — 청첩장 화면 (모바일 청첩장 디자인, 갤러리, 미니미 빌더)
- `static/photos/` — 웨딩 사진 36장 (갤러리 29장 + 히어로·스티커·베이비·폴라로이드·OG 이미지)
- `app.py` — Flask 앱. 하객 미니미 API와 SQLite 저장
- `requirements.txt`, `Procfile` — Render 배포용

## API

| Method | Path | 설명 |
| --- | --- | --- |
| GET | `/api/minimis` | 하객 미니미 목록 (최신순) |
| POST | `/api/minimis` | 미니미 + 축하 메시지 남기기 |
| DELETE | `/api/minimis/<id>` | 내가 남긴 미니미 삭제 (`X-Owner-Token` 필요) |

## 로컬 실행

```bash
pip install -r requirements.txt
flask --app app run
```

## 배포

Render Web Service에서 이 저장소를 연결하고 아래 명령으로 실행합니다.

```
gunicorn app:app
```
