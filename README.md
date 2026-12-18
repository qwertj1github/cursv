# MasterClass API
Сервер записи на мастер-классы: FastAPI + SQLite. Учебный режим без авторизации; не публикуйте реальные персональные данные.

## Запуск
После публикации замените OWNER на имя GitHub и при необходимости имя репозитория:
```sh
docker pull ghcr.io/OWNER/masterclass-backend:latest
docker run --rm -p 8000:8000 -v masterclass-data:/data ghcr.io/OWNER/masterclass-backend:latest
```
Локально: `docker build -t masterclass-backend .`, затем `docker run --rm -p 8000:8000 -v masterclass-data:/data masterclass-backend`.
Без Docker: `python -m pip install -r requirements-dev.txt`, `python -m uvicorn app:app --port 8000`.
Swagger: http://localhost:8000/docs. Тесты: `python -m pytest -q`.
GitHub Pages: Settings → Pages → Source → GitHub Actions. После публикации сделайте пакет GHCR публичным и добавьте ссылку на Pages в About репозитория.
