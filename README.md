# KanMind Backend

KanMind Backend is a REST API for the KanMind Kanban board. It is built with Django and Django REST Framework and provides everything the KanMind frontend needs: user registration and login, boards with members, tasks with assignees and reviewers, and comments on tasks. It is intended for developers who want to run the backend locally together with the KanMind frontend, or use the API directly with a tool such as Postman or curl.

## Quickstart

**Prerequisites:** Python 3.12 or newer, Git, and optionally the KanMind frontend (it expects the API on port 8000).

1. Clone the repository and enter the project folder:
   ```bash
   git clone <repository-url>
   cd kanmind
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv

   # Windows (PowerShell)
   venv\Scripts\Activate.ps1
   # macOS / Linux
   source venv/bin/activate
   ```
3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create your local configuration file from the template:
   ```bash
   # Windows (PowerShell)
   copy .env.example .env
   # macOS / Linux
   cp .env.example .env
   ```
5. Generate a secret key and paste it into `.env` as the value of `SECRET_KEY`:
   ```bash
   python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
   ```
6. Create the database:
   ```bash
   python manage.py migrate
   ```
7. Start the development server:
   ```bash
   python manage.py runserver
   ```
8. Check that it works by registering a first user:
   ```bash
   curl -X POST http://127.0.0.1:8000/api/registration/ \
     -H "Content-Type: application/json" \
     -d '{"fullname": "Jane Doe", "email": "jane@example.com", "password": "<your-password>", "repeated_password": "<your-password>"}'
   ```
   A successful response (`201`) contains a `token`, `fullname`, `email` and `user_id`.

## Usage

### Configuration

Settings are read from the `.env` file in the project root (next to `manage.py`). This file is listed in `.gitignore` and must never be committed.

| Variable        | Description                                                        | Example                  |
|-----------------|--------------------------------------------------------------------|--------------------------|
| `SECRET_KEY`    | Django secret key. Required, the server will not start without it. | *(generate your own)*    |
| `DEBUG`         | `True` for local development. Defaults to `False` if not set.      | `True`                   |
| `ALLOWED_HOSTS` | Comma-separated list of host names the server may serve.           | `localhost,127.0.0.1`    |

Other things you may want to change in `core/settings.py`:

- **Frontend origin:** `CORS_ALLOWED_ORIGINS` lists the origins that may call the API. By default these are the Angular development server on port 4200 (`localhost` and `127.0.0.1`). If your frontend runs on another port or host, add it to this list.
- **Database:** SQLite is used by default and stored in `db.sqlite3` (created by `migrate`, not part of the repository). To use another database, change the `DATABASES` setting.
- **Server port:** run `python manage.py runserver 8080` to use a different port. The frontend then has to be configured to use the same port.

Optionally, create an admin user to inspect the data at `/admin/`:

```bash
python manage.py createsuperuser
```

### Authentication

The API uses token authentication. Register or log in to receive a token, then send it in the `Authorization` header of every other request:

```
Authorization: Token <your-token>
```

All endpoints require a valid token except registration and login.

### API endpoints

All endpoints are prefixed with `/api/`.

**Authentication**

| Method | Endpoint         | Description                                                   |
|--------|------------------|---------------------------------------------------------------|
| POST   | `registration/`  | Register with `fullname`, `email`, `password`, `repeated_password`. |
| POST   | `login/`         | Log in with `email` and `password`.                           |

**Boards**

| Method | Endpoint                | Description                                                       | Access          |
|--------|-------------------------|-------------------------------------------------------------------|-----------------|
| GET    | `boards/`               | List all boards you own or are a member of.                       | Logged in       |
| POST   | `boards/`               | Create a board (`title`, `members` as user IDs). You become the owner and a member. | Logged in |
| GET    | `boards/{board_id}/`    | Board details with members and tasks.                             | Owner, members  |
| PATCH  | `boards/{board_id}/`    | Change the title and/or the member list.                          | Owner, members  |
| DELETE | `boards/{board_id}/`    | Delete the board including its tasks and comments.                | Owner only      |
| GET    | `email-check/?email=`   | Look up a user by email (returns `id`, `email`, `fullname`).      | Logged in       |

**Tasks and comments**

| Method | Endpoint                                  | Description                                                    | Access                    |
|--------|-------------------------------------------|----------------------------------------------------------------|---------------------------|
| GET    | `tasks/assigned-to-me/`                   | Tasks where you are the assignee.                              | Logged in                 |
| GET    | `tasks/reviewing/`                        | Tasks where you are the reviewer.                              | Logged in                 |
| POST   | `tasks/`                                  | Create a task on a board.                                      | Board members             |
| PATCH  | `tasks/{task_id}/`                        | Update a task. The board cannot be changed.                    | Board members             |
| DELETE | `tasks/{task_id}/`                        | Delete a task.                                                 | Task creator, board owner |
| GET    | `tasks/{task_id}/comments/`               | List the comments of a task, oldest first.                     | Board members             |
| POST   | `tasks/{task_id}/comments/`               | Add a comment (`content`).                                     | Board members             |
| DELETE | `tasks/{task_id}/comments/{comment_id}/`  | Delete a comment.                                              | Comment author            |

Task fields:

- `title`, `description`, `due_date` (format `YYYY-MM-DD`)
- `status`: `to-do`, `in-progress`, `review` or `done`
- `priority`: `low`, `medium` or `high`
- `assignee_id` and `reviewer_id`: optional user IDs. These users must be members of the task's board.

Example: create a task on board `1`.

```bash
curl -X POST http://127.0.0.1:8000/api/tasks/ \
  -H "Authorization: Token <your-token>" \
  -H "Content-Type: application/json" \
  -d '{"board": 1, "title": "Write documentation", "status": "to-do", "priority": "medium", "due_date": "2026-12-31"}'
```

Error responses use standard HTTP status codes: `400` for invalid input, `401` if not logged in, `403` if you lack permission, and `404` if the resource does not exist.

### Project structure

```
core/             Project settings and root URL configuration
user_auth_app/    Registration and login
boards_app/       Boards, members, email check
tasks_app/        Tasks and comments
```

Each app keeps its API code (serializers, views, permissions, URLs) in an `api/` subfolder. To add a new endpoint, add the view in the matching app's `api/views.py` and register it in that app's `api/urls.py`.