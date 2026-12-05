# Complete CLI-First Ownership & Cloud Setup Guide

> **Want Antigravity to run everything for you automatically?**  
> Open [`ANTIGRAVITY_SETUP_PROMPT.md`](../ANTIGRAVITY_SETUP_PROMPT.md) and **copy-paste that entire prompt block directly into Antigravity** (or paste the same prompt below). Whenever a CLI login or web authorization is missing, Antigravity will run the CLI commands and **automatically pop open your browser so you only click "Authorize"**.

This guide gives **Sowjanya (`Sowji0118`)** — and any Antigravity AI agent running inside the extracted workspace — an **end-to-end, CLI-first workflow** to stand up every cloud account, database, deployment, secret, Android APK, and SMS OTP gateway independently from scratch.

> **Service audit summary:** AGRO MIRAI uses **GitHub, Supabase, Render, Vercel, Firebase (FCM), Expo/EAS, and SMSGate** (`capcom6/android-sms-gateway`). **Cloudflare / Wrangler / Workers is NOT used anywhere** in the repository, so you do **not** need a Cloudflare account.

---

## 0. Browser Auto-Open Auth Rule (for Antigravity)

Whenever any CLI is not yet authorized, Antigravity checks status first, runs the CLI login command, and explicitly opens any OAuth/console URL in the OS default browser so you never have to hunt for links:
- **Windows PowerShell:** `Start-Process "<URL>"`
- **macOS:** `open "<URL>"`
- **Linux:** `xdg-open "<URL>"`

After opening the authorization page, Antigravity pauses cleanly and waits until you click **Authorize** and confirm.

---

## 1. Install Required CLIs & Prepare Workspace

```powershell
# 1. GitHub CLI
winget install --id GitHub.cli -e

# 2. Global Node CLIs (Supabase, Vercel, Expo/EAS, Firebase)
npm install -g supabase vercel eas-cli firebase-tools

# 3. Render CLI (macOS: brew install render | Windows: https://github.com/render-oss/cli/releases)

# 4. Python environment & baseline checks
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python tools/check_specs.py
ruff check src tools tests --select E4,E7,E9,F
```

Authenticate GitHub CLI via browser OAuth:
```powershell
gh auth login --web --git-protocol https
gh auth switch --user Sowji0118
gh auth status
```

---

## 2. Database: Supabase CLI (`SUPABASE_URL` & `SUPABASE_KEY`)

Everything in `supabase/migrations/` (and mirrored in `migrations/postgres/001`–`017`) is kept in chronological order:

```powershell
# Log in via browser & inspect orgs
npx supabase login
npx supabase orgs list

# Create brand-new Supabase Postgres project
npx supabase projects create "agro-mirai" --org-id <YOUR_ORG_ID> --db-password "<STRONG_DB_PASSWORD>" --region ap-south-1

# Link workspace & push all schema + RLS migrations automatically
npx supabase link --project-ref <YOUR_PROJECT_REF>
npx supabase db push

# Fetch URL and service_role key via CLI
npx supabase projects api-keys --project-ref <YOUR_PROJECT_REF>
```

Record:
- `SUPABASE_URL=https://<YOUR_PROJECT_REF>.supabase.co`
- `SUPABASE_KEY=<service_role_key>` *(Backend uses `service_role` because RLS is enabled on user/chat/push tables.)*

---

## 3. Backend Hosting: Render CLI, Blueprint & REST Env Sync

[`render.yaml`](../render.yaml) defines two free web services pointing at `https://github.com/Sowji0118/agro-mirai`:
1. **`agro-mirai`** — Main Flask API (`PYTHONPATH=src gunicorn -w 1 --threads 4 --timeout 120 -b 0.0.0.0:$PORT "agro_mirai.api.app:create_app()"`)
2. **`agro-mirai-cnn`** — ONNX MobileNetV2 Leaf Disease Service (`services/cnn-onnx`)

```powershell
# Log in with Render CLI (opens browser OAuth for 1-click Authorize)
render login
render workspace current
render services list --output json
```

- If `agro-mirai` and `agro-mirai-cnn` do not exist under your Render workspace yet, open `https://dashboard.render.com/blueprints/new` (`Start-Process "https://dashboard.render.com/blueprints/new"`), select **`Sowji0118/agro-mirai`**, and click **Apply**.
- **Automation tip (Env Vars via REST API):** The Render CLI stores your session API key in `~/.render/cli.yaml` (`api.key`). Antigravity can push env vars cleanly to both services via `PUT https://api.render.com/v1/services/<SERVICE_ID>/env-vars` without manual dashboard typing.

### Required Render Environment Variables (`agro-mirai` & `agro-mirai-cnn`)
Keep `-w 1` on `agro-mirai` (in-memory `OtpStore` + rate limiting depend on single worker):

```ini
# Main API (agro-mirai)
FLASK_ENV=production
PYTHONPATH=src
SUPABASE_URL=https://<YOUR_PROJECT_REF>.supabase.co
SUPABASE_KEY=<your-supabase-service-role-key>
FLASK_SECRET_KEY=<64-char-random-hex>
API_KEY=<32-char-random-hex>
FARMER_ID=11111111-1111-4111-8111-111111111111

# Real SMS OTP via your Android phone + capcom6 SMSGate app
OTP_VERIFICATION_REQUIRED=1
OTP_PROVIDER=sms_gateway
SMS_GATEWAY_USER=<cloud-username-from-smsgate-app>
SMS_GATEWAY_PASS=<cloud-password-from-smsgate-app>
# SMS_GATEWAY_URL=https://api.sms-gate.app/3rdparty/v1/message
# SMS_GATEWAY_DEVICE_ID=<only-needed-for-multi-phone-accounts>
# SMS_APP_HASH=<11-char-hash-from-your-signed-APK>

# CNN Microservice wiring (set matching CNN_SERVICE_TOKEN on both agro-mirai & agro-mirai-cnn!)
CNN_SERVICE_URL=https://<your-cnn-service>.onrender.com
CNN_SERVICE_TOKEN=<random-48-char-hex>

# Optional Admin Live Logs & OTP Lookup
RENDER_API_KEY=<key-from-cli.yaml-or-dashboard>
RENDER_SERVICE_ID=<srv-...>
RENDER_OWNER_ID=<tea-...>

# Free-tier AI / Voice / Weather keys (all your own accounts; see .env.example)
SARVAM_API_KEY_1=<...>
GEMINI_API_KEY_1=<...>
GROQ_API_KEY_1=<...>
OPENROUTER_API_KEY_1=<...>
OPENROUTER_VISION_API_KEY_1=<...>
GROQ_VISION_API_KEY_1=<...>
PLANT_DISEASE_API_KEY_1=<...>
OPENWEATHER_API_KEY=<...>
EE_SERVICE_ACCOUNT_JSON=<google-earth-engine-service-account-json>
```

> **If Render assigns a URL other than `https://agro-mirai.onrender.com`:** update that hostname in [`mobile/src/config.ts`](../mobile/src/config.ts), [`web/admin/vercel.json`](../web/admin/vercel.json), and [`web/landing/vercel.json`](../web/landing/vercel.json), then commit & push.

### Seed Your First Production Admin User (Supabase)
With `.env` configured with `SUPABASE_URL` and `SUPABASE_KEY` *(note: `web/admin/tests/e2e/seed_admin.py` targets local E2E SQLite only; use `SupabaseDataStore` for Supabase production)*:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -c "import uuid; from datetime import datetime, timezone; from agro_mirai.auth.password import hash_password; from agro_mirai.persistence.models import Farmer; from agro_mirai.persistence.supabase_store import SupabaseDataStore; s = SupabaseDataStore(); now = datetime.now(timezone.utc); s.save_farmer(Farmer(id=str(uuid.uuid4()), created_at=now, updated_at=now, name='Admin', preferred_language='en', email='<YOUR_ADMIN_EMAIL>', password_hash=hash_password('<STRONG_PASSWORD>'), role='admin')); print('Admin seeded cleanly')"
```

---

## 4. Web Landing + Admin Dashboard: Vercel CLI

`web/landing` serves **both** the public landing page (`/`) and the Admin Dashboard SPA (`/admin/`, copied from `web/admin/` at deploy time) from a **single** Vercel project.

```powershell
# Authenticate Vercel CLI (opens browser OAuth)
npx vercel login

# Copy fresh web/admin static assets into web/landing/admin (same as CI; gitignored)
Copy-Item web\admin\index.html,web\admin\admin.js,web\admin\style.css,web\admin\tailwind.generated.css,web\admin\logo-mark.png,web\admin\favicon.ico web\landing\admin\ -Force

# Link & deploy from web/landing
cd web\landing
npx vercel link
npx vercel --prod --yes
cd ..\..
```

Extract IDs directly from `web/landing/.vercel/project.json` (`projectId` -> `VERCEL_LANDING_PROJECT_ID`, `orgId` -> `VERCEL_ORG_ID`) and open `https://vercel.com/account/tokens` (`Start-Process "https://vercel.com/account/tokens"`) for `VERCEL_TOKEN`.

---

## 5. Wire GitHub Actions via `gh` CLI

```powershell
# Vercel CD secrets (.github/workflows/deploy.yml)
gh secret set VERCEL_TOKEN --repo Sowji0118/agro-mirai
gh secret set VERCEL_ORG_ID --repo Sowji0118/agro-mirai
gh secret set VERCEL_LANDING_PROJECT_ID --repo Sowji0118/agro-mirai

# Quota Alert Sweep secrets (.github/workflows/quota_alert_sweep.yml)
gh secret set SUPABASE_URL --repo Sowji0118/agro-mirai
gh secret set SUPABASE_KEY --repo Sowji0118/agro-mirai
gh secret set SMTP_USER --repo Sowji0118/agro-mirai
gh secret set SMTP_PASS --repo Sowji0118/agro-mirai
gh secret set QUOTA_ALERT_EMAIL --repo Sowji0118/agro-mirai

# Keep-Alive ping URLs (.github/workflows/keep_alive.yml)
gh variable set API_HEALTH_URL --body "https://<your-api-service>.onrender.com/health" --repo Sowji0118/agro-mirai
gh variable set CNN_HEALTH_URL --body "https://<your-cnn-service>.onrender.com/health" --repo Sowji0118/agro-mirai
```

---

## 6. Mobile App, Firebase FCM & EAS CLI (`mobile/`)

1. **Firebase Project & Android Push (`firebase-tools` CLI)**:
   ```powershell
   npx firebase login
   npx firebase projects:create <unique-firebase-project-id> --display-name "AGRO MIRAI Push"
   npx firebase --project=<unique-firebase-project-id> apps:create android com.agromirai.mobile
   npx firebase --project=<unique-firebase-project-id> apps:sdkconfig android -o mobile\google-services.json
   ```
   Open Firebase Service Accounts (`https://console.firebase.google.com/project/<unique-firebase-project-id>/settings/serviceaccounts/adminsdk`) to generate and save `mobile/firebase-adminsdk-key.json` (gitignored).

2. **Initialize Expo / EAS Project (`eas-cli`)**:
   ```powershell
   cd mobile
   npm install
   npx eas login
   npx eas init
   ```
   `eas init` automatically populates **your** `owner`, `updates.url`, and `extra.eas.projectId` in `mobile/app.json`.

3. **Upload FCM Credentials & Build Release APK**:
   ```powershell
   # Interactive menu: Android -> production -> Push Notifications -> Google Service Account Key (FCM V1)
   npx eas credentials -p android

   # Cloud build (or local Gradle build: npx expo prebuild --platform android --clean -> cd android && .\gradlew.bat assembleRelease)
   npx eas build -p android --profile release-apk
   ```

4. **Publish APK to GitHub Releases (`gh` CLI)**:
   ```powershell
   certutil -hashfile app-release.apk SHA256
   gh release create v2.9.0 .\app-release.apk --repo Sowji0118/agro-mirai --title "AGRO MIRAI v2.9.0" --notes "Signed ARM64 release APK + SHA-256 checksum."
   ```

---

## 7. SMS Gateway (`capcom6`) & `SMS_APP_HASH` Verification

Follow [`FRIEND_CLONE_AND_SMS_GATEWAY_GUIDE.md`](FRIEND_CLONE_AND_SMS_GATEWAY_GUIDE.md) Sections 3 and 5.3:
- Enable **Cloud Server** in SMS Gateway (`capcom6`) on your Android phone with active SIM and battery optimization set to **Unrestricted**.
- Copy `Username` and `Password` to Render (`SMS_GATEWAY_USER`, `SMS_GATEWAY_PASS`) with `OTP_VERIFICATION_REQUIRED=1` and `OTP_PROVIDER=sms_gateway`.
- Read the 11-char `SMS_APP_HASH` from `adb logcat -s ReactNativeJS:I SmsAppHash:D` on your built app and set `SMS_APP_HASH` on Render for zero-tap OTP autofill.
