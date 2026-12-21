# 🎬 Videoflix Backend

> Django REST API for the Videoflix frontend: registration with email activation, login with JWT cookies, password reset, and a video library with HLS streaming (480p, 720p, 1080p).

---

## 🚀 Beginner's Guide

### 1️⃣ What you need

| Tool | Purpose | Link |
| --- | --- | --- |
| 🐳 **Docker Desktop** | Starts all services (database, backend, Mailpit …) | [docker.com](https://www.docker.com/products/docker-desktop/) |
| 🌐 **Browser** | To test the frontend | – |
| 💻 **Live Server** (optional) | Serves the frontend at `http://127.0.0.1:5500` | VS Code extension |

> 💡 **You do not need to install Python, PostgreSQL, or ffmpeg.** Everything runs in Docker containers.

After installing, start Docker Desktop and wait until the bottom left shows **"Engine running"**.

### 2️⃣ Create the configuration

1. Open PowerShell in the `Videoflix_backend` folder.
2. Copy the template:

   ```powershell
   Copy-Item .env.template .env
   ```

3. Open the `.env` file. The default values are enough for testing. Important:

   | Variable | Meaning |
   | --- | --- |
   | `DJANGO_SUPERUSER_PASSWORD` | Password for the admin login (username `admin`) |

   > ✉️ Docker automatically switches the email settings to the local test server **Mailpit**. You don't need to change anything there.

### 3️⃣ Start the backend

```powershell
docker compose up -d
```

> ⏳ The first start takes a few minutes because Docker downloads the images. Migrations, the admin user, and background jobs start automatically.

Check the status:

```powershell
docker compose ps
```

All services (`db`, `redis`, `mailpit`, `backend`, `web`) should show **running** or **healthy**.

To stop:

```powershell
docker compose down
```

### 4️⃣ Important addresses

| 🔗 What | 📍 Address |
| --- | --- |
| Backend API | http://127.0.0.1:8000/api/ |
| Admin area (upload videos) | http://127.0.0.1:8000/admin/ |
| Test mailbox (Mailpit) | http://localhost:8025 |
| Job overview (video processing) | http://127.0.0.1:8000/django-rq/ |

🔑 Admin login: username `admin`, password = `DJANGO_SUPERUSER_PASSWORD` from the `.env` file.

### 5️⃣ Register a user

1. In the frontend, go to **Register** and enter an email and password.
2. Find the activation email **in Mailpit** at http://localhost:8025. It is not sent to your real mailbox as long as no real SMTP server is configured.
3. Click the activation link in the email.
4. Log in in the frontend. ✅

### 6️⃣ Upload videos

> 📌 Videos are **not** uploaded in the frontend. Use the admin area.

1. Open http://127.0.0.1:8000/admin/ and log in as `admin`.
2. Choose **Videos** → **Add video**.
3. Enter a title, a description, and the video file (e.g. `.mp4`), then save.
4. Processing runs in the background: the video is converted to 480p, 720p, and 1080p, and a thumbnail is created. Check the progress at http://127.0.0.1:8000/django-rq/
5. When the job is finished, the video appears in the frontend. Until then, the list shows *"Oops... there are no videos !"*.

> ℹ️ The message `404 /favicon.ico` in the browser console is harmless. Only an icon is missing.

### 7️⃣ Troubleshooting

| ❌ Problem | ✅ Solution |
| --- | --- |
| `ERR_CONNECTION_REFUSED` | Docker is not running or the backend is not started. Run `docker compose up -d`. |
| `could not translate host name "db"` | Old containers are on the wrong network. Run `docker compose down`, then `docker compose up -d`. |
| Login: "Account is not activated" | Open the activation email in Mailpit and click the link. |
| View logs | `docker compose logs -f backend` |

> ⚠️ `docker compose down` keeps the database and videos. Only `docker compose down -v` deletes **everything**.

---

## 🧱 Stack

- Python 3.12, Django, Django REST Framework, djangorestframework-simplejwt
- PostgreSQL, Redis (cache and RQ job queue), django-rq
- ffmpeg (HLS conversion and thumbnails)
- Docker Compose (db, redis, mailpit, backend, nginx web)

---

## ⚙️ Setup (Developers)

1. Copy `.env.template` to `.env` and adjust the values.
2. Build and start the stack:

   ```powershell
   docker compose up --build
   ```

   The entrypoint runs migrations, collects static files, creates the superuser from `DJANGO_SUPERUSER_*`, and starts the RQ worker and gunicorn.

---

## 🔧 Environment variables

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Django basics. `DEBUG` defaults to `False`. |
| `FRONTEND_URL` | Base URL used in activation and password reset links. |
| `CORS_ALLOWED_ORIGINS` | Frontend origins allowed to send credentials. |
| `DB_*`, `REDIS_*` | PostgreSQL and Redis connection. |
| `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_USE_SSL`, `DEFAULT_FROM_EMAIL` | Outgoing email. In Docker the backend service overrides these in `docker-compose.yml` to send to the local Mailpit SMTP server. |

> ✉️ Local emails (activation, password reset) land in Mailpit: http://localhost:8025

🍪 Auth cookies are `HttpOnly`, `SameSite=Lax`, and also `Secure` when `DEBUG=False`.

---

## 📡 Endpoints (base path `/api/`)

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

> 🎞️ Videos are converted in the background (RQ) after they are created. Thumbnails are stored in `media/thumbnails/` and served publicly under `/media/`. Original and HLS files live in `private_media/`, which nginx does **not** serve.

---

## 🧪 Tests

Tests run against PostgreSQL and Redis from the compose stack, without the gunicorn entrypoint:

```powershell
docker compose run --rm --no-deps --entrypoint sh backend -c "coverage run --source=auth_app,video_app manage.py test --noinput && coverage report -m --fail-under=95"
```
