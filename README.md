# MasterClass API
Сервер записи на мастер-классы: FastAPI + SQLite. Учебный режим без авторизации; не публикуйте реальные персональные данные.

## Запуск
```sh
docker pull ghcr.io/qwertj1github/cursv:latest
docker run -d --name cursv -p 127.0.0.1:8080:8000 -v masterclass-data:/data ghcr.io/qwertj1github/cursv:latest
```
После запуска откройте [сайт](https://qwertj1github.github.io/lab4/) и укажите адрес сервера `http://127.0.0.1:8080`. [Swagger в контейнере](http://127.0.0.1:8080/docs).

## Запуск из исходников
Локально: `docker build -t masterclass-backend .`, затем `docker run --rm -p 8000:8000 -v masterclass-data:/data masterclass-backend`.
Без Docker: `python -m pip install -r requirements-dev.txt`, `python -m uvicorn app:app --port 8000`.
Swagger: http://localhost:8000/docs. Тесты: `python -m pytest -q`.
GitHub Pages: Settings → Pages → Source → GitHub Actions. После публикации сделайте пакет GHCR публичным и добавьте ссылку на Pages в About репозитория.
