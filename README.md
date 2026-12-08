# my-fastapi-project

Два микросервиса на FastAPI, данные хранятся в SQLite.

| Сервис | Папка | Порт | Описание |
|---|---|---|---|
| ToDo | `todo_app` | 8000 | CRUD для списка задач |
| Short URL | `shorturl_app` | 8001 | Сокращение ссылок |

Документация Swagger у каждого сервиса доступна по адресу `/docs`.

## API

**ToDo**

- `POST /items` — создать задачу (`title`, `description`, `completed`)
- `GET /items` — список задач
- `GET /items/{item_id}` — задача по id
- `PUT /items/{item_id}` — обновить задачу
- `DELETE /items/{item_id}` — удалить задачу

**Short URL**

- `POST /shorten` — принимает `{"url": "..."}`, возвращает короткую ссылку
- `GET /{short_id}` — редирект на полный URL
- `GET /stats/{short_id}` — информация о ссылке (полный URL, дата создания, число переходов)

## Локальный запуск

```bash
cd todo_app
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Для `shorturl_app` то же самое, порт 8001. База создаётся в папке `data/` рядом с `main.py`.

## Запуск в Docker

```bash
docker volume create todo_data
docker volume create shorturl_data

docker build -t yorkskiy/todo-service:latest todo_app/
docker build -t yorkskiy/shorturl-service:latest shorturl_app/

docker run -d --name todo -p 8000:80 -v todo_data:/app/data yorkskiy/todo-service:latest
docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data yorkskiy/shorturl-service:latest
```

После запуска:

- ToDo: http://localhost:8000/docs
- Short URL: http://localhost:8001/docs

База лежит в именованном томе, поэтому данные сохраняются после `docker restart` и пересоздания контейнера.

## Образы на Docker Hub

```bash
docker run -d -p 8000:80 -v todo_data:/app/data yorkskiy/todo-service:latest
docker run -d -p 8001:80 -v shorturl_data:/app/data yorkskiy/shorturl-service:latest
```
