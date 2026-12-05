# Complete CLI-First Ownership & Cloud Setup Guide

This guide gives **Sowjanya (`Sowji0118`)** — and any Antigravity AI agent running inside the extracted project workspace — an **end-to-end, CLI-first workflow** to stand up every cloud account, database, deployment, secret, Android APK, and SMS OTP gateway independently from scratch.

> **Service audit summary:** AGRO MIRAI uses **GitHub, Supabase, Render, Vercel, Firebase (FCM), Expo/EAS, and SMSGate** (`capcom6/android-sms-gateway`). **Cloudflare / Wrangler / Workers is NOT used anywhere** in the repository, so you do **not** need a Cloudflare account.

---

## 0. Install Required CLIs

Verify or install these tools on Windows PowerShell (or macOS/Linux):

```powershell
# 1. GitHub CLI
winget install --id GitHub.cli -e

# 2. Global Node CLIs (Supabase, Vercel, Expo/EAS, Firebase)
npm install -g supabase vercel eas-cli firebase-tools

# 3. Render CLI (check https://render.com/docs/cli or Scoop/Homebrew)
# brew install render   # macOS/Linux
# winget / zip binary from https://github.com/render-oss/cli/releases

# Verify Python 3.12 + Git + Java 17 (needed only if compiling APK locally)
python --version
git --version
gh --version
```

---

## 1. Extract & Open Workspace

1. Download or clone **`https://github.com/Sowji0118/agro-mirai`** (`main` branch).
2. Extract/open the folder in **Antigravity**.
3. Log in to GitHub CLI as **`Sowji0118`**:
   ```powershell
   gh auth login
   gh auth switch --user Sowji0118
   gh auth status
   ```
4. Create Python virtual environment and run baseline offline checks before wiring accounts:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements-dev.txt
   python tools/check_specs.py
   ruff check src tools tests --select E4,E7,E9,F
   ```

---

## 2. Database: Supabase CLI (`SUPABASE_URL` & `SUPABASE_KEY`)

Everything in `supabase/migrations/` is kept in chronological order (`001` through `quota_alerts`, plus RLS):

```powershell
# Log in & list/create organization
npx supabase login

# Create a brand-new Supabase Postgres project (pick your org ID, region ap-south-1 for India)
npx supabase projects create "agro-mirai" --org-id <YOUR_ORG_ID> --db-password "<STRONG_DB_PASSWORD>" --region ap-south-1

# Link workspace & push all 16+ schema + RLS migrations automatically
npx supabase link --project-ref <YOUR_PROJECT_REF>
npx supabase db push

# Fetch your URL and keys via CLI
npx supabase projects api-keys --project-ref <YOUR_PROJECT_REF>
```

Record:
- `SUPABASE_URL=https://<YOUR_PROJECT_REF>.supabase.co`
- `SUPABASE_KEY=<service_role_key>` *(Backend uses `service_role` because RLS is enabled on user/chat/push tables.)*

---

## 3. Backend Hosting: Render CLI & Blueprint (`render.yaml`)

[`render.yaml`](../render.yaml) defines two free web services pointing at `https://github.com/Sowji0118/agro-mirai`:
1. **`agro-mirai`** — Main Flask API (`PYTHONPATH=src gunicorn -w 1 --threads 4 --timeout 120 -b 0.0.0.0:$PORT "agro_mirai.api.app:create_app()"`)
2. **`agro-mirai-cnn`** — ONNX MobileNetV2 Leaf Disease Service (`services/cnn-onnx`)

```powershell
# Log in with Render CLI
render login
render workspace current
```

Deploy from Blueprint or create the Blueprint once in Render (linking GitHub `Sowji0118/agro-mirai`), then verify service IDs & owner ID cleanly from CLI:

```powershell
render services list --output json
```

Copy:
- Main API live URL (e.g. `https://agro-mirai.onrender.com` or your assigned `https://agro-mirai-xxxx.onrender.com`)
- `RENDER_SERVICE_ID` (`srv-...`) and `RENDER_OWNER_ID` (`tea-...` or `usr-...`), plus create a **Render API Key** (`rnd_...`) if you want Admin Dashboard **Live Logs** & **OTP Lookup** enabled.

### Required Render Environment Variables (`agro-mirai`)
Set all of these on your Render service before going live (`-w 1` is mandatory for in-memory `OtpStore` + rate limiting):

```ini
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

# Optional microservice URLs (point to your agro-mirai-cnn Render URL)
CNN_SERVICE_URL=https://<your-cnn-service>.onrender.com
CNN_SERVICE_TOKEN=<matching-shared-secret>

# Optional Admin Live Logs & OTP Lookup
RENDER_API_KEY=<rnd_...>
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

> **If Render assigns a URL other than `https://agro-mirai.onrender.com`:** update that hostname in `mobile/src/config.ts`, `web/admin/vercel.json`, and `web/landing/vercel.json`, then commit & push.

---

## 4. Web Landing + Admin Dashboard: Vercel CLI

`web/landing` serves **both** the public landing page (`/`) and the Admin Dashboard SPA (`/admin/`, synced from `web/admin/`) from a **single** Vercel project.

```powershell
# Authenticate Vercel CLI
npx vercel login

# Copy fresh web/admin static assets into web/landing/admin (same as CI)
Copy-Item web\admin\index.html,web\admin\admin.js,web\admin\style.css,web\admin\tailwind.generated.css,web\admin\logo-mark.png,web\admin\favicon.ico web\landing\admin\ -Force

# Link & deploy from web/landing
cd web\landing
npx vercel link
npx vercel --prod --yes
cd ..\..
```

Find your IDs for GitHub Actions auto-deploy inside generated `web/landing/.vercel/project.json` (gitignored):
- `projectId` → `VERCEL_LANDING_PROJECT_ID`
- `orgId` → `VERCEL_ORG_ID`
- Token from Vercel Account Settings → `VERCEL_TOKEN`

### Seed Your First Admin Login
```powershell
# With .env pointing to your Supabase project:
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe web\admin\tests\e2e\seed_admin.py
```
*(Or create an admin user row in SQLite/Supabase using `hash_password(...)` and `role="admin"`.)*

---

## 5. Wire GitHub Actions via `gh` CLI

Configure repo secrets and keep-alive health URLs completely from the CLI so `.github/workflows/deploy.yml`, `keep_alive.yml`, and `quota_alert_sweep.yml` run cleanly under your account:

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
   Also download a **Firebase Service Account JSON** (Firebase Console → Project Settings → Service Accounts → Generate New Private Key) so you can upload FCM V1 credentials to EAS.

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
   # Interactive prompt: Android -> production -> Push Notifications -> Google Service Account Key (FCM V1)
   npx eas credentials -p android

   # Cloud build OR local Gradle build:
   npx eas build -p android --profile release-apk
   ```
   *(Or local Gradle build with your own keystore generated in `mobile/release-keys/release.keystore`: `npx expo prebuild --platform android --clean` → `cd android && .\gradlew.bat assembleRelease`.)*

4. **Publish APK to GitHub Releases (`gh` CLI)**:
   ```powershell
   certutil -hashfile app-release.apk SHA256
   gh release create v2.9.0 .\app-release.apk --repo Sowji0118/agro-mirai --title "AGRO MIRAI v2.9.0" --notes "Signed ARM64 release APK + SHA-256 checksum."
   ```

---

## 7. SMS Gateway (`capcom6`) & `SMS_APP_HASH` Verification

Follow [`FRIEND_CLONE_AND_SMS_GATEWAY_GUIDE.md`](FRIEND_CLONE_AND_SMS_GATEWAY_GUIDE.md) Sections 3 and 5.3:
- Enable **Cloud Server** in the SMS Gateway app on your own Android phone with active SIM & battery optimization set to **Unrestricted**.
- Copy `Username` and `Password` to Render (`SMS_GATEWAY_USER`, `SMS_GATEWAY_PASS`), and set `OTP_VERIFICATION_REQUIRED=1` + `OTP_PROVIDER=sms_gateway`.
- Read the 11-char `SMS_APP_HASH` from `adb logcat -s ReactNativeJS:I SmsAppHash:D` on your newly signed app and set `SMS_APP_HASH` on Render for zero-tap OTP autofill.
