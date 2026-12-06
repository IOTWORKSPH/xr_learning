# XR Learning

A starting point for an educator platform with augmented reality lessons. The Python package and folder name is `xr_learning`; the product name is **XR Learning**.

## Stack

- Python 3.12 in `.venv`
- Django 5.2 LTS for accounts, database models, templates, and staff administration
- SQLite for local development; PostgreSQL is a future deployment choice
- Browser-based AR is planned; no AR SDK or frontend build chain is installed yet

## Start on Windows (PowerShell)

The virtual environment, local `.env`, installed dependencies, and database have been initialized on this computer.

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/ and http://127.0.0.1:8000/admin/ . The admin uses staff accounts. Public educator signup is not implemented yet. Do not give ordinary educators staff access as a substitute for a teacher dashboard.

Activation is optional:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use the full Python path shown above; changing execution policy is unnecessary.

## Recreate the environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
Copy-Item .env.example .env
```

Set `DJANGO_SECRET_KEY` in `.env` to a unique random value before running Django. Generate one with:

```powershell
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
.\.venv\Scripts\python.exe manage.py migrate
```

`requirements.txt` defines allowed dependency ranges; `requirements.lock.txt` records the exact installed versions. `.env`, `.venv`, uploaded media, and the local database are ignored by Git.

Repository: https://github.com/IOTWORKSPH/xr_learning

## Structure

```text
config/          Django settings, routes, ASGI and WSGI entry points
accounts/        Custom educator user model and staff administration
experiences/     Experience ownership, title, explanation, trigger metadata
templates/       Starter landing page
manage.py        Development commands
```

The custom user model is configured before the first migration so it can be extended later. Experience records are drafts of lesson metadata; choosing a trigger type does not enable scanning or recognition.

## Next implementation stages

1. Educator registration, login, and a dashboard with ownership-based access.
2. Validated GLB/glTF uploads, explanations, and lesson authoring.
3. Publish controls and QR links to a mobile learner viewer. QR scanning opens a URL; it does not itself anchor a model to an object.
4. Image-target compilation and browser camera tracking to anchor 3D content to teaching materials.
5. Annotations, narration, learner interaction, and progress tracking.
6. Evaluate object recognition separately; recognizing arbitrary tools needs additional technology and testing.

Browser camera access needs HTTPS on deployed/mobile environments (localhost is a development exception). Test the chosen AR approach on real Android and iOS devices before committing to an SDK. No camera, model rendering, QR generation, or tracking is implemented in this setup.

## Verify

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

This configuration is for local development. Production setup still needs hosting, HTTPS, secret management, a database and media storage plan, and Django deployment checks.
