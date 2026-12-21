# Videoflix Backend

Django REST API for the Videoflix frontend: user registration with email activation, cookie-based JWT authentication, password reset, and a video library with HLS streaming (480p, 720p, 1080p).

## Stack

- Python 3.12, Django, Django REST Framework, djangorestframework-simplejwt
- PostgreSQL, Redis (cache and RQ job queue), django-rq
- ffmpeg (HLS conversion and thumbnails)
- Docker Compose (db, redis, backend, nginx web)

## Setup

1. Copy `.env.template` to `.env` and adjust the values.
2. Start the stack:

   ```powershell
   docker compose up --build
   ```

   The entrypoint runs migrations, collects static files, creates the superuser from `DJANGO_SUPERUSER_*`, and starts the RQ worker and gunicorn.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Django basics. `DEBUG` defaults to `False`. |
| `FRONTEND_URL` | Base URL used in activation and password reset links. |
| `CORS_ALLOWED_ORIGINS` | Frontend origins allowed to send credentials. |
| `DB_*`, `REDIS_*` | PostgreSQL and Redis connection. |
| `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_USE_SSL`, `DEFAULT_FROM_EMAIL` | Outgoing email. In Docker the backend service overrides these in `docker-compose.yml` to send to the local Mailpit SMTP server. |

Local emails (activation, password reset) are caught by Mailpit. Open the inbox at http://localhost:8025.

Auth cookies are `HttpOnly`, `SameSite=Lax`, and `Secure` when `DEBUG` is off.

## Endpoints (base path `/api/`)

| Method | Path | Description |
| --- | --- | --- |
| POST | `register/` | Create an inactive account and send the activation email. Returns 201. |
| GET | `activate/<uidb64>/<token>/` | Activate an account. Returns 200, or 400 for an invalid link. |
| POST | `login/` | Log in and set the `access_token` and `refresh_token` cookies. Returns 200. Invalid credentials return 400. |
| POST | `logout/` | Blacklist the refresh token and delete the cookies. Returns 400 without a refresh cookie, and 401 for an invalid token. |
| POST | `token/refresh/` | Issue a new access cookie. Returns 400 without a refresh cookie, and 401 for an invalid or blacklisted token. |
| POST | `password_reset/` | Send a reset email if the address exists. Always returns 200. |
| POST | `password_confirm/<uidb64>/<token>/` | Set a new password. Body: `new_password`, `confirm_password`. |
| GET | `video/` | List videos (newest first). Requires the `access_token` cookie. Cached for 15 minutes. |
| GET | `video/<id>/<resolution>/index.m3u8` | HLS manifest. Requires authentication. |
| GET | `video/<id>/<resolution>/<segment>/` | HLS `.ts` segment. Requires authentication. |

Videos are converted in the background (RQ) after they are created. Thumbnails are stored in `media/thumbnails/` and are publicly served by nginx under `/media/`. Original and HLS files live in `private_media/`, which nginx does not serve.

## Tests

Tests run against PostgreSQL and Redis from the compose stack. Run them without the gunicorn entrypoint:

```powershell
docker compose run --rm --no-deps --entrypoint sh backend -c "coverage run --source=auth_app,video_app manage.py test --noinput && coverage report -m --fail-under=95"
```
