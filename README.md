# 🎬 Videoflix Backend

> Django REST API for the Videoflix frontend: registration with email activation, login with JWT cookies, password reset, and a video library with HLS streaming (480p, 720p, 1080p).

---

## 🚀 Beginner's Guide (explained simply)

> 🧒 Imagine the project is a **toy box**. Docker is the **box** that holds all the toys (database, server, mailbox …) already packed. You just unpack them and switch them on.

### 1️⃣ What you need

| Tool | What it does | Link |
| --- | --- | --- |
| 🐳 **Docker Desktop** | Unpacks all the toys and switches them on | [docker.com](https://www.docker.com/products/docker-desktop/) |
| 🔀 **Git** | Fetches the project from GitHub onto your computer | [git-scm.com](https://git-scm.com/downloads) |
| 🌐 **Browser** | For trying things out | – |
| 💻 **Live Server** (optional) | Serves the frontend at `http://127.0.0.1:5500` | VS Code extension |
| 🐍 **Python 3.12+** (optional) | Only for the local environment in step 3 | [python.org](https://www.python.org/downloads/) |

> 💡 **For the Docker setup you do NOT need to install Python, PostgreSQL, Redis, or ffmpeg.** They are already inside the box (Docker).

**Windows:** Docker Desktop needs the **WSL 2** backend (the default on current versions). If Docker asks for it, install WSL with `wsl --install` in an administrator PowerShell and restart the computer.

After installing, **open** Docker Desktop and wait until the bottom left shows **"Engine running"**.

### 2️⃣ Get the project (clone it)

"Cloning" means making a **copy** of the project from GitHub onto your computer.

1. Open PowerShell in the folder where the project should go.
2. Copy the project and move into its folder:

   ```powershell
   git clone https://github.com/rmmejder-DA/Videoflix_backend.git
   cd Videoflix_backend
   ```

   > 📁 You are now in the `Videoflix_backend` folder. Run all the following commands **inside this folder**.

### 3️⃣ Create and activate the Python environment (optional, for local development)

If you want to work locally with Python (e.g., running tests, using Django shell outside Docker), create and activate the virtual environment:

**Create the virtual environment (all platforms):**
```powershell
python -m venv env
```

**Activate it on Windows (PowerShell):**
```powershell
.\env\Scripts\Activate.ps1
```

> ⚠️ If PowerShell reports that running scripts is disabled, allow local scripts once for your user and try again:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```
> Alternatively, use `.\env\Scripts\activate.bat` in `cmd`.

**Activate it on macOS/Linux:**
```bash
source env/bin/activate
```

**Install dependencies (optional, only if you're using the environment locally):**
```powershell
pip install -r requirements.txt
```

> ℹ️ This step is **optional**. If you're only using Docker, you can skip it and go directly to step 4. Docker has all dependencies built in and you do NOT need a local Python environment to run the backend.
>
> ℹ️ Installing the requirements locally does **not** start the server. The local `manage.py` commands would also need PostgreSQL and Redis running on your computer, which the Docker setup provides for you.

### 4️⃣ Create the settings (the `.env` file)

The `.env` file holds the project's **settings**, for example passwords.

> ❗ **This step is required.** `docker compose up` stops with `env file .env not found` if the `.env` file does not exist.

1. Copy the template:

   ```powershell
   Copy-Item .env.template .env
   ```

2. Open the `.env` file. The default values are enough for testing. The only important one is:

   | Variable | Meaning |
   | --- | --- |
   | `DJANGO_SUPERUSER_PASSWORD` | Password for the admin login (username `admin`) |

### 4️⃣b Set up email sending (required for activation emails)

The backend sends the activation email (after registration) and the password reset email to the address the user enters. It does this through an SMTP mail account that **you** configure in your `.env`. The `.env.template` contains placeholders only. Without a working account, registration still works, but no email is sent.

> 📖 For background on how Django sends email and which `EMAIL_*` settings exist, see the official guide: https://docs.djangoproject.com/en/5.2/topics/email/

**Step 1: Choose a mail account.** Any account with SMTP access works, for example Gmail, Outlook, GMX, Web.de, or your own mail server. Your provider's help pages list the SMTP settings.

**Step 2: Create a password for the app, if the provider requires one.** Gmail, for example, needs 2-step verification and an **App Password** (https://myaccount.google.com/apppasswords). A normal login password is rejected. Other providers may offer a similar "app password" or "SMTP password" setting.

**Step 3: Fill in the `EMAIL_*` values in your `.env`:**

| Variable | Meaning | Example (Gmail) |
| --- | --- | --- |
| `EMAIL_BACKEND` | Leave as is | `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST` | SMTP server of your provider | `smtp.gmail.com` |
| `EMAIL_PORT` | SMTP port (587 for TLS, 465 for SSL) | `587` |
| `EMAIL_HOST_USER` | Your login, usually the email address | `your_address@gmail.com` |
| `EMAIL_HOST_PASSWORD` | Password or app password from step 2 | `your_app_password` |
| `EMAIL_USE_TLS` | `True` for port 587, otherwise `False` | `True` |
| `EMAIL_USE_SSL` | `True` for port 465, otherwise `False` | `False` |
| `DEFAULT_FROM_EMAIL` | Sender address shown to users | `your_address@gmail.com` |

Use only one of `EMAIL_USE_TLS` or `EMAIL_USE_SSL` set to `True`.

Common SMTP servers: Gmail `smtp.gmail.com`, Outlook/Hotmail `smtp-mail.outlook.com`, GMX `mail.gmx.net`, Web.de `smtp.web.de`. Always check your provider's current documentation.

**Step 4: Test it.** Register a user with a real address and check its inbox and spam folder.

> 🔒 Never commit the app password. Keep it only in your local `.env`.

**Step 5: Send a direct test email (optional, without registration).** Start the stack first, then run:

```powershell
docker exec videoflix_backend python manage.py shell -c "from django.core.mail import send_mail; from django.conf import settings; print(send_mail('Videoflix Test', 'Test-Mail', settings.DEFAULT_FROM_EMAIL, ['your_address@gmail.com']))"
```

- Output `1`: the mail was accepted by the SMTP server. Check the inbox and spam folder.
- A traceback: the end of the output shows the reason, e.g. `SMTPAuthenticationError 535` means the app password is wrong or missing.

> ℹ️ Changes to the email settings need a container restart: `docker compose up -d --force-recreate backend`. A plain `docker compose restart` does **not** reload the `.env` file.

> ℹ️ Emails are sent by the RQ worker in the background. Check its errors with `docker compose logs backend`. Failed jobs are not retried automatically: after fixing the settings, register a **new** test user.

#### Certificate error behind an antivirus or proxy (`CERTIFICATE_VERIFY_FAILED`)

If the log shows `certificate verify failed: self-signed certificate in certificate chain`, a program on your computer (e.g. Norton, Kaspersky, Avast, Bitdefender, or a company proxy) scans HTTPS traffic and replaces the certificate. The container does not trust that root certificate.

1. Find out which scanner is active. With the backend running, this command prints the issuer name of the certificate that Gmail is presented with (e.g. `Norton Web/Mail Shield Root`). It only reads the certificate and does not change any code:

   ```powershell
   docker exec videoflix_backend python -c "import smtplib,ssl,re;s=smtplib.SMTP('smtp.gmail.com',587,timeout=10);s.ehlo();s.starttls(context=ssl._create_unverified_context());print(re.findall(rb'[\x20-\x7e]{4,}',s.sock.getpeercert(binary_form=True)))"
   ```

   Then export the root certificate of that scanner, e.g. Norton: `Get-ChildItem Cert:\LocalMachine\Root | Where-Object { $_.Subject -match "Norton" }`, or ask your IT department.
2. Save it as PEM in the folder `certs\` (the project folder is mounted into the container as `/app`, so this file is then available as `/app/certs/norton-root-ca.pem`). Run in PowerShell in the project folder:

   ```powershell
   New-Item -ItemType Directory -Force certs
   $c = Get-ChildItem Cert:\LocalMachine\Root | Where-Object { $_.Subject -match "Norton" } | Select-Object -First 1
   $b64 = [Convert]::ToBase64String($c.RawData, 'InsertLineBreaks')
   "-----BEGIN CERTIFICATE-----`n$b64`n-----END CERTIFICATE-----" | Set-Content -Encoding ascii certs\norton-root-ca.pem
   ```

   If several Norton certificates are found, list them with `Get-ChildItem Cert:\LocalMachine\Root | Where-Object { $_.Subject -match "Norton" } | Format-List Subject, NotAfter` and pick the one whose name matches the issuer from step 1. The `certs\` folder is listed in `.gitignore`, so the certificate is not committed.
3. Add this line to `.env`:

   ```
   SSL_CERT_FILE=/app/certs/norton-root-ca.pem
   ```

4. Recreate the backend: `docker compose up -d --force-recreate backend`

> 🔒 Do **not** turn off certificate checks in the code. Only trust the root certificate of your own security software.
>
> ℹ️ Remove `SSL_CERT_FILE` from `.env` when you use the project on a computer without this software.

### 5️⃣ Start the backend

```powershell
docker compose up -d
```

> ⏳ The **first time** takes a few minutes because Docker downloads everything. After that, it runs on its own: database migrations, the admin account, and background jobs.

Check that everything is running:

```powershell
docker compose ps
```

All services (`db`, `redis`, `backend`, `web`) should show **running** or **healthy**.

To switch it off:

```powershell
docker compose down
```

### 6️⃣ Important addresses

| 🔗 What | 📍 Address |
| --- | --- |
| Backend API | http://127.0.0.1:8000/api/ |
| Admin area (upload videos) | http://127.0.0.1:8000/admin/ |
| Job overview (video processing) | http://127.0.0.1:8000/django-rq/ |

🔑 Admin login: username `admin`, password = `DJANGO_SUPERUSER_PASSWORD` from the `.env` file.

### 7️⃣ Create a user

1. In the frontend, click **Register** and enter an email and password.
2. Find the activation email in the inbox of the registered address. Check the spam folder too.
3. Click the activation link in the email.
4. Log in in the frontend. ✅

### 8️⃣ Upload videos

> 📌 Videos are **not** uploaded in the frontend, but in the admin area.

1. Open http://127.0.0.1:8000/admin/ and log in as `admin`.
2. Choose **Videos** → **Add video**.
3. Enter a title, a description, and the video file (e.g. `.mp4`), then save.
4. In the background, the video is converted to 480p, 720p, and 1080p, and a thumbnail is created. See the progress at http://127.0.0.1:8000/django-rq/
5. When the job is done, the video appears in the frontend. Until then, it shows *"Oops... there are no videos !"*.

> ℹ️ The message `404 /favicon.ico` in the browser console is harmless. Only a small icon is missing.

### 9️⃣ Things to keep an eye on

| 👀 What | 💬 Why |
| --- | --- |
| 🔒 **Never upload `.env` to GitHub** | It contains passwords and the `SECRET_KEY`. The file is already in `.gitignore`, so keep it that way! |
| 🔑 **Change the passwords** | The defaults in `.env.template` are only for testing. Change them before any real use. |
| 🐳 **Is Docker running?** | Nothing works without Docker Desktop. |
| 🧹 **`docker compose down` is safe** | It keeps the database and videos. Only `docker compose down -v` deletes **everything**. |
| 🔄 **Update the project** | `git pull` fetches the latest changes. Then run `docker compose up --build`. |
| 📜 **Finding errors** | The logs show what is happening: `docker compose logs -f backend` |
| 📁 **Videos & data** | `private_media/` and `media/` stay on your computer and are not uploaded (`.gitignore`). |

### 🔟 When something doesn't work

| ❌ Problem | ✅ Solution |
| --- | --- |
| `ERR_CONNECTION_REFUSED` | Docker is not running or the backend is not started. Run `docker compose up -d`. |
| `could not translate host name "db"` | Old containers are on the wrong network. Run `docker compose down`, then `docker compose up -d`. |
| `env file .env not found` | You skipped step 4. Run `Copy-Item .env.template .env` in the project folder. |
| `exec ./backend.entrypoint.sh: no such file or directory` | Git converted the line endings to Windows style (CRLF). Run `git config core.autocrlf false`, delete the folder, and clone again. Alternatively, convert `backend.entrypoint.sh` to LF in your editor. |
| `Cannot connect to the Docker daemon` / `error during connect` | Docker Desktop is not running. Start it and wait for "Engine running". |
| `port is already allocated` (8000 or 5432) | Another program uses that port. Stop it or change the port mapping in `docker-compose.yml`. |
| `running scripts is disabled on this system` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once (see step 3). |
| Login: "Account is not activated" | Open the activation email in your inbox and click the link. |
| No activation email arrives | Check the email settings in step 4️⃣b and the backend logs (`docker compose logs backend`). After fixing them, register a new user. |
| `SSLCertVerificationError ... self-signed certificate in certificate chain` | Antivirus or proxy scans HTTPS. See "Certificate error behind an antivirus or proxy" in step 4️⃣b. |
| `SMTPAuthenticationError 535` | Wrong login or missing app password. See step 4️⃣b, step 2. |
| Video list shows HLS error, browser console `404` for `index.m3u8` | The video has no converted files. The original file is missing or conversion failed. Upload the video again in the admin area and check http://127.0.0.1:8000/django-rq/. |
| Look at the logs | `docker compose logs -f backend` |

---

## 🧱 Stack

- Python 3.12 (Docker image `python:3.12-alpine`), Django, Django REST Framework, djangorestframework-simplejwt
- PostgreSQL, Redis (cache and RQ job queue), django-rq
- ffmpeg (HLS conversion and thumbnails, installed in the backend image)
- Docker Compose (db, redis, backend, nginx web)

### Python packages (`requirements.txt`)

These are installed automatically inside Docker. They are only needed manually for the optional local environment (step 3).

| Package | Version | Purpose |
| --- | --- | --- |
| Django | 6.1.4 | Web framework |
| djangorestframework | 3.18.3 | REST API |
| djangorestframework-simplejwt | 5.5.1 | JWT login with cookies, token blacklist |
| PyJWT | 2.15.1 | JWT handling |
| django-cors-headers | 4.9.0 | CORS for the frontend |
| django-redis | 7.0.0 | Redis cache backend |
| django-rq / rq | 4.2.0 / 3.1.0 | Background jobs (video conversion) |
| redis | 8.2.0 | Redis client |
| psycopg2-binary | 2.9.13 | PostgreSQL driver |
| whitenoise | 6.12.0 | Static files |
| gunicorn | 27.0.1 | WSGI server |
| python-dotenv | 1.2.4 | Reads the `.env` file |
| croniter, python-dateutil, tzdata, sqlparse, asgiref, click, coverage | see file | Dependencies and test coverage |

### Docker services (`docker-compose.yml`)

| Service | Image | Purpose |
| --- | --- | --- |
| `db` | `postgres:latest` | Database |
| `redis` | `redis:latest` | Cache and job queue |
| `backend` | built from `backend.Dockerfile` | Django, RQ worker, gunicorn |
| `web` | `nginx:latest` | Reverse proxy on port 8000 |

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
| `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_USE_SSL`, `DEFAULT_FROM_EMAIL` | Outgoing email via SMTP (e.g. Gmail with an app password). |
| `SSL_CERT_FILE` | Optional. Path (inside the container) to a root certificate that is trusted for SMTP, e.g. `/app/certs/norton-root-ca.pem`. Only needed behind an antivirus or proxy that scans HTTPS. |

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
