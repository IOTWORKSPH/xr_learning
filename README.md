# XR Learning

A starting point for an educator platform with augmented reality lessons. The Python package and folder name is `xr_learning`; the product name is **XR Learning**.

## Stack

- Python 3.12 in `.venv`
- Django 5.2 LTS for accounts, database models, templates, and staff administration
- django-allauth for email registration, login, and Google OAuth
- SQLite for local development; PostgreSQL is a future deployment choice
- Browser-based AR is planned; no AR SDK or frontend build chain is installed yet

## Start on Windows (PowerShell)

The virtual environment, local `.env`, installed dependencies, and database have been initialized on this computer.

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/ to create an account. After registration, choose Student, Teacher, or Both. The role is saved to your profile, and your workspace reflects that choice. Change it later from the workspace. Roles do not grant staff permissions. Staff administration remains at http://127.0.0.1:8000/admin/ .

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

## Automatic Ubuntu deployment

GitHub Actions checks pushes and pull requests. Pushes to `main` can deploy to **https://immersive.ptcsibugay.online/** after the one-time server, SSH secrets, DNS, and TLS setup in [deploy/README.md](deploy/README.md). Set repository variable `DEPLOY_ENABLED=true` only when that setup is complete. Production uses Gunicorn, systemd, persistent storage, and the server's actual public web server: **Apache on the current server**. The guide includes Apache/Nginx paths, certificate renewal, partial setup recovery, and a Windows-safe bundle command for new servers.

## Structure

```text
config/          Django settings, routes, ASGI and WSGI entry points
accounts/        User model, role onboarding, authentication, workspace, tests
experiences/     Experience ownership, title, explanation, trigger metadata
templates/       Landing page, compact authentication, role selection, workspace
static/          Responsive site styles and CSS illustration
manage.py        Development commands
```

The custom user model is configured before the first migration so it can be extended later. Experiences begin as private lesson drafts. Choosing a trigger type alone does not enable AR; prepare the required materials and review the lesson before publishing.

## Next implementation stages

The teacher studio is available at `/dashboard/teacher/`, with personal draft counts, a searchable experience library, a studio guide, and guided draft creation/editing. The four-step builder covers lesson basics, learning content, student access, and review. It includes editable starter examples, a writing outline, live text preview, validation that returns to the relevant step, unsaved-change protection, and Save draft & exit. A final Save & preview lesson action opens the owner's private saved preview. With JavaScript disabled, all sections remain available as one form.

Drafts store the title, learning goal, explanation, optional reflection question, and planned QR/image opening method. Reflection questions are prompts, not automatically graded quizzes. All draft queries, edits, and previews are restricted to the signed-in owner. Existing drafts retain their original content and can be extended with the new optional fields.

The opening method can be QR, image, or both. Dual-access drafts appear in both QR and image filters and counts while remaining one experience. `/dashboard/teacher/experiences/new/?starter=circuit-breaker` opens a pre-filled plug-in circuit breaker lesson for review; GET does not create a record, overwrite an existing draft, or publish anything. The lesson starter is generic visual-identification content, not installation instruction. Confirm the actual manufacturer/model before choosing a photo or 3D asset. References are recorded in `experiences/starters.py`.

Accounts with Both roles get a workspace dropdown that switches immediately when JavaScript is available, with a submit-button fallback. The selected workspace is remembered during the session. Single-role accounts see their assigned workspace without a switcher; server-side role checks also protect each workspace. Returning users proceed to their workspace after login; Account preferences opens role selection when they want to change it.

The student workspace at `/dashboard/student/` has its own blue/teal discovery design, Discover, My learning, and Learner guide navigation. Three clearly labeled built-in practice lessons include concept illustrations, guided reading, and a server-validated knowledge check. Correct answers save completion to the learner's account; progress and completed lessons are private to that user. This practice collection is separate from educators' private drafts. It is illustrated reading, not a live AR/3D viewer.

## Photos, 3D and image AR

After saving a lesson, choose **Add photos & AR**. The Materials & AR studio supports:

- Reference JPEG/JFIF, PNG and WebP photos, normalized to JPEG with EXIF metadata removed (8 MB / 16 megapixels each, five per upload, ten per lesson).
- Self-contained, uncompressed GLB 2.0 models with embedded materials (20 MB). External asset URLs and unsupported required compression extensions are rejected. These checks are structural limits, not complete Khronos certification or a guarantee of model accuracy.
- On-device compilation of one reference photo into a MindAR image target. Download and print that exact photo without changing its crop. This recognizes the flat image, not arbitrary angles of a physical object.
- An owner-only learner preview, rotatable 3D, supported WebXR/Android Scene Viewer/Apple Quick Look surface AR, and a separate image-tracking camera view. Browser dependencies are self-hosted under `static/vendor/`; see its attribution file.
- Explicit review and publication, learner catalog entries, a copyable share URL, and downloadable QR codes. Publish activates `/share/<uuid>/`: visitors see the title, learning goal, a short excerpt (up to 35 words), and a thumbnail capped at 640 x 480. Full lessons and original files require a signed-in account with a selected role. QR opens this public preview; it does not anchor a model to an object. Existing `/learn/<uuid>/` links send anonymous visitors to the preview. Direct scanner links still require login.

Changing lesson text/materials or removing an asset makes the lesson private again. Unpublishing revokes the public preview, thumbnail, learner lesson, and asset access. Preview and thumbnail responses use no-store headers. The URL stays stable when republished. Login/signup preserve the lesson destination, including new-account role selection. Original photos and targets use authenticated `/learning-assets/<uuid>/` routes; keep direct `/media/` denied in the web server. Authorized full lesson views issue 30-minute signed model capabilities at `/ar-assets/<uuid>/model.glb` so Android Scene Viewer can fetch a GLB without the browser session cookie. Capabilities bind the viewer, active model, publication state and lesson revision; edits, unpublishing, asset replacement or account deactivation revoke further fetches. Public share previews never contain a model capability. A signed-in `/learn/<uuid>/ar-source/` endpoint renews an expired capability; the learner taps AR again after renewal to preserve native-app user activation. Capability responses use no-store headers. Current Apache/Nginx configs proxy these authenticated routes without additional aliases. Total upload requests must remain below the web server's 25 MB limit: upload a large model separately from photos. Back up both the shared database and shared media.

The teacher **How-to guides** page at `/dashboard/teacher/guide/` covers photographing objects, sourcing or commissioning models, optional external image-to-3D services, image preparation, publication, device support, and troubleshooting. This app does not automatically reconstruct 3D from photos or send them to an external AI provider. The supplied circuit-breaker illustration generator in `experiences/illustration.py` creates only approximate exterior geometry; dimensions and internal mechanisms are unverified. Review all AI-assisted/approximate assets before teaching.

Camera access requires HTTPS (localhost is a development exception), permission, WebGL and a compatible browser. The scanner offers webcam selection, retries the default camera if a preferred camera is unavailable, and retains the browser error name with permission/hardware-specific recovery instructions. Pending acquisition and active camera tracks are released when cancelled or when leaving the page. Run `node --test tests/camera-access.test.cjs` for camera request/error regression checks. Android surface placement requires an ARCore-supported phone/tablet, current Google Play Services for AR and the Google app; Chrome is the recommended launch browser. iPhone/iPad use Safari and Quick Look. Native viewers may fall back to 3D on devices without AR support. Real Android/iOS tracking and surface-placement tests remain necessary; desktop rendering and compilation do not prove physical tracking quality. A browser/device without AR can still display the 3D model and reference photos.

## Interactive learning hotspots

Teachers open **Learning hotspots** from Materials & AR. Rotate/zoom the model, choose **Place a new point**, and tap its surface. Add a label, explanation, optional HTTPS video/YouTube/website link, and link button text. Save, edit, reposition, reorder, and remove points in the same editor. There is a 20-point limit. Drag/pinch gestures do not place points; required coordinates, finite bounds, surface normals and HTTPS URLs are checked on the server. Text is rendered safely, and link targets open in a new tab without a referrer. Uploaded video hosting and inline YouTube embeds are not part of this feature.

Hotspots are tied to the specific `ExperienceAsset`, not just the lesson. Replacing a model keeps the old points attached to the old asset and shows an empty point set for the new model. Mutations are restricted to the owning teacher and return the lesson to private draft status for review and republishing. Public share previews do not contain hotspot explanations or resource links.

Learners can tap numbered 3D markers or accessible part-name buttons to open an explanation card. Printed-image AR projects markers using the same model coordinates after centering/scaling, hides them when tracking is lost, and closes cards when the camera stops. WebXR moves the card into the model-viewer's HTML overlay for the AR session, restoring it on exit; physical-device overlay support still needs verification. Native Apple Quick Look and Android Scene Viewer do not carry these webpage controls.

Future work includes animation-ready model authoring for ON/OFF demonstrations, narration, learner progress for published lessons, and separately evaluated object recognition.

## Verify

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

This configuration is for local development. Production setup still needs hosting, HTTPS, secret management, a database and media storage plan, and Django deployment checks.

## Enable Google sign-in

Google sign-in uses django-allauth's OAuth flow. Until credentials are present, the landing page shows an unavailable Google button; email signup remains usable.

1. In Google Cloud, configure the OAuth consent screen and create an OAuth client of type **Web application**.
2. For local development, add this authorized redirect URI exactly: `http://127.0.0.1:8000/accounts/google/login/callback/`. If you use localhost, also register `http://localhost:8000/accounts/google/login/callback/`.
3. Add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` to your local `.env`. Do not commit credentials. Restart the development server after changing `.env`.
4. If the consent screen is in testing mode, add your Google account to its test users. Register your HTTPS production callback separately when deploying.

Use environment credentials only; do not also create a duplicate Google SocialApp in Django admin. The Google button submits a CSRF-protected POST to start authorization. New Google users go through the same role selection as email users. Never automatically link accounts merely because an unverified email matches.

OAuth authorization redirect is covered by an automated test with dummy credentials. A real callback requires valid Google credentials and a browser consent flow; it has not been tested against a live Google account.

Email signup currently uses local-development settings: email verification is disabled, and outgoing email is printed to the server console. Configure SMTP/email delivery, mandatory email verification, shared rate-limit caching, and production security settings before opening public registration. Existing staff users can continue logging into the admin with their usernames.

The atom scene is a CSS illustration, not an active AR viewer. Google Fonts enhance typography when available, with local font fallbacks. The page supports narrow screens, keyboard focus, and reduced-motion preferences.
