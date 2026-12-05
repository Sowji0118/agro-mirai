# Antigravity 1-Paste Complete Setup Prompt

Open this extracted `agro-mirai` folder in **Antigravity**, copy **everything inside the prompt block below**, paste it into the Antigravity chat, and press Enter.

Whenever GitHub, Supabase, Render, Vercel, Firebase, or Expo/EAS needs your sign-in or authorization, **Antigravity will run the CLI command and automatically pop open the browser window for you — just click "Authorize" (and reply "done" when asked).**

---

```markdown
You are setting up my completely independent, production-ready deployment and ownership of **AGRO MIRAI** under my own accounts (`Sowji0118`), strictly from this workspace using CLI automation wherever possible.

## Core Execution Rules (MUST FOLLOW)
1. **CLI-First & Fully Independent:** Wire everything strictly to **my own** accounts (GitHub `Sowji0118/agro-mirai`, my Supabase, my Render, my Vercel, my Firebase, my Expo/EAS, my Android SMSGate phone, my AI keys). Never reference or deploy to any previous owner's account or URLs. (Note: Cloudflare/Wrangler is NOT used in this repo.)
2. **Auto-Open Browser for Every Login / Authorize Step:**
   - Before each platform step, test CLI auth status (`gh auth status`, `npx supabase projects list`, `render workspace current`, `npx vercel whoami`, `npx firebase projects:list`, `npx eas whoami`).
   - Whenever any tool is **not authorized**, run its interactive CLI login command (`gh auth login --web -h github.com`, `npx supabase login`, `render login`, `npx vercel login`, `npx firebase login`, `npx eas login`).
   - **CRITICAL:** If a CLI prints an OAuth/verification URL or doesn't automatically open a browser tab from your terminal session, immediately open that URL in my default desktop browser (`Start-Process "<URL>"` on Windows, `open "<URL>"` on macOS, `xdg-open "<URL>"` on Linux), tell me clearly *"I opened the browser login/authorization window for <service> — please click Authorize and let me know when done"*, and STOP/WAIT cleanly for my reply before continuing.
3. **Never Ask Me for Values You Can Read via CLI or Files:** Fetch IDs, URLs, keys, and tokens programmatically (`supabase projects api-keys`, `render services list --output json`, `~/.render/cli.yaml`, `web/landing/.vercel/project.json`) and generate strong random secrets (`FLASK_SECRET_KEY`, `API_KEY`, `CNN_SERVICE_TOKEN`) with Python `secrets.token_hex`.
4. **Keep `.env` and Credentials Out of Git:** Never commit `.env`, `mobile/google-services.json`, `mobile/firebase-adminsdk-key.json`, `mobile/release-keys/`, or `.db` files. Verify `git status` before every push.

---

## Step-by-Step Setup Sequence

### Phase 1: Local Tooling & Python Environment
1. Detect OS and check/install missing CLIs automatically (`gh`, `node`/`npm`, `python` 3.12+, `supabase`, `vercel`, `eas-cli`, `firebase-tools`, and `render` CLI if missing — install npm global CLIs with `npm install -g supabase vercel eas-cli firebase-tools`, and GitHub/Render CLIs via `winget`/`brew` as needed).
2. Create `.venv` if missing, install `-r requirements-dev.txt`, and run baseline checks:
   - `python tools/check_specs.py`
   - `ruff check src tools tests --select E4,E7,E9,F`

### Phase 2: GitHub Auth (`Sowji0118`)
1. Run `gh auth status`. If not signed in as `Sowji0118`, run `gh auth login --web --git-protocol https` and ensure the browser opens automatically so I can click **Authorize**. Wait for my confirmation if needed, then verify `gh auth status` shows `Sowji0118` active and configure `git remote origin` -> `https://github.com/Sowji0118/agro-mirai.git`.

### Phase 3: Supabase Database (CLI + All Migrations)
1. Check `npx supabase projects list`. If unauthorized, run `npx supabase login` (opening browser auth URL automatically) and wait for me to authorize.
2. Check if I already have an `agro-mirai` project or create one via:
   - `npx supabase orgs list` -> pick my org ID
   - Generate a strong DB password, save it locally (never commit), and run:
     `npx supabase projects create "agro-mirai" --org-id <ORG_ID> --db-password "<DB_PASS>" --region ap-south-1`
3. Link & push all schema + RLS migrations (`supabase/migrations/`):
   - `npx supabase link --project-ref <PROJECT_REF>`
   - `npx supabase db push`
4. Fetch keys via `npx supabase projects api-keys --project-ref <PROJECT_REF>` and extract `SUPABASE_URL` (`https://<PROJECT_REF>.supabase.co`) and `service_role` key (`SUPABASE_KEY`).

### Phase 4: Render Services & Env Sync (CLI + Auto Browser + Render API)
1. Check `render workspace current`. If unauthorized, run `render login` (and auto-open any auth URL printed by Render CLI in browser) and wait for me to click **Authorize**.
2. Run `render services list --output json` to check if `agro-mirai` and `agro-mirai-cnn` already exist.
   - If they do NOT exist yet, auto-open **`https://dashboard.render.com/blueprints/new`** in my browser (`Start-Process` / `open` / `xdg-open`), tell me to select **`Sowji0118/agro-mirai`** (`render.yaml`) and click **Apply / Deploy Blueprint**, and wait for my "done".
   - Once created, run `render services list --output json` to read my real `RENDER_SERVICE_ID`, `RENDER_OWNER_ID`, main API URL (`https://...onrender.com`), and CNN service URL (`https://...onrender.com`).
3. Ask me in ONE concise batch for my free-tier keys & SMSGate credentials (and auto-open their signup/console tabs in my browser for any service I don't have keys for yet!):
   - Required/Core: `SARVAM_API_KEY_1` (`https://console.sarvam.ai`), `GEMINI_API_KEY_1` (`https://aistudio.google.com/apikey`), `GROQ_API_KEY_1` (`https://console.groq.com`), `OPENROUTER_API_KEY_1` (`https://openrouter.ai`)
   - Optional extra vision/satellite/weather: `OPENROUTER_VISION_API_KEY_1`, `GROQ_VISION_API_KEY_1`, `PLANT_DISEASE_API_KEY_1` (`https://kindwise.com`), `OPENWEATHER_API_KEY`, `EE_SERVICE_ACCOUNT_JSON`
   - SMS OTP Phone (`capcom6/android-sms-gateway`): guide me to open SMS Gateway on my Android phone -> grant SMS + Unrestricted Battery -> turn ON **Cloud Server** -> give you the `SMS_GATEWAY_USER` and `SMS_GATEWAY_PASS` shown under Cloud Server (or if using Local Server LAN mode for local tests, URL + local username/password).
4. Push ALL env vars to both Render services (`agro-mirai` and `agro-mirai-cnn`) programmatically using the API key in `~/.render/cli.yaml` (`api.key`) via Render's REST API `PUT https://api.render.com/v1/services/<ID>/env-vars` (preserving `FLASK_ENV=production`, `PYTHONPATH=src`, `OTP_VERIFICATION_REQUIRED=1`, `OTP_PROVIDER=sms_gateway`, matching `CNN_SERVICE_URL` + `CNN_SERVICE_TOKEN`, `RENDER_API_KEY`, `RENDER_SERVICE_ID`, `RENDER_OWNER_ID`), then trigger a deploy (`render deploys create <SERVICE_ID> --confirm` or REST API) and wait until `/health` returns `200 ok`.
5. Also write my local `.env` (gitignored) from `.env.example` with those Supabase/app credentials and **seed my Admin dashboard login** into Supabase Postgres using `SupabaseDataStore` + `hash_password(...)` (ask me for my chosen admin email & password, or show a generated secure password).

### Phase 5: Sync Render Hostname + Deploy Vercel (`web/landing` + `/admin`)
1. Check my actual Render main API URL (`https://...onrender.com`). If it differs from `https://agro-mirai.onrender.com`, automatically update:
   - `mobile/src/config.ts` (`PRODUCTION_API_BASE_URL`)
   - `web/admin/vercel.json` (destination URLs)
   - `web/landing/vercel.json` (destination URLs)
2. Check `npx vercel whoami`. If unauthorized, run `npx vercel login` (auto-opening the Vercel OAuth browser URL) and wait for me to click **Authorize**.
3. Copy fresh admin SPA files into `web/landing/admin/` (`index.html`, `admin.js`, `style.css`, `tailwind.generated.css`, `logo-mark.png`, `favicon.ico` — `.gitignore` ignores `web/landing/admin`).
4. Inside `web/landing`, run `npx vercel link --yes` (or `npx vercel link`) and `npx vercel --prod --yes` to deploy the unified Landing + `/admin` site, and read `VERCEL_ORG_ID` + `VERCEL_LANDING_PROJECT_ID` from `web/landing/.vercel/project.json`. Also update `CORS_ORIGINS` on Render if needed and update `web/landing/index.html`, `download.html`, `robots.txt`, `sitemap.xml`, `llms.txt` to my live Vercel domain if not `agro-mirai.vercel.app`.
5. Auto-open **`https://vercel.com/account/tokens`** in my browser so I can click **Create Token** and paste `VERCEL_TOKEN` once.

### Phase 6: Wire GitHub Actions via `gh` CLI
1. Set GitHub Actions secrets & keep-alive variables automatically on `Sowji0118/agro-mirai`:
   - `gh secret set VERCEL_TOKEN` / `VERCEL_ORG_ID` / `VERCEL_LANDING_PROJECT_ID`
   - `gh secret set SUPABASE_URL` / `SUPABASE_KEY` (plus `SMTP_USER` / `SMTP_PASS` / `QUOTA_ALERT_EMAIL` if I want quota alerts)
   - `gh variable set API_HEALTH_URL --body "<MY_API_URL>/health"`
   - `gh variable set CNN_HEALTH_URL --body "<MY_CNN_URL>/health"`

### Phase 7: Firebase FCM, Expo/EAS, APK Build & `SMS_APP_HASH`
1. Check `npx firebase projects:list`. If unauthorized, run `npx firebase login` (auto-opening Google OAuth browser window) and wait for me to authorize.
2. Create a unique Firebase project + Android app (`com.agromirai.mobile`), download `mobile/google-services.json` via:
   - `npx firebase projects:create ...`
   - `npx firebase --project=<PROJECT_ID> apps:create android com.agromirai.mobile`
   - `npx firebase --project=<PROJECT_ID> apps:sdkconfig android -o mobile/google-services.json`
   And open Firebase Console Project Settings -> Service Accounts in my browser (`https://console.firebase.google.com/project/<PROJECT_ID>/settings/serviceaccounts/adminsdk`) so I can download `mobile/firebase-adminsdk-key.json` with 1 click if enabling FCM pushes.
3. Inside `mobile`, run `npm install`, check `npx eas whoami` (if not logged in, open `https://expo.dev` / run `npx eas login` and wait), run `npx eas init` (linking my own `owner`, `updates.url`, `extra.eas.projectId` in `mobile/app.json`), and guide/run `npx eas credentials -p android` for FCM V1 upload.
4. Build the release APK (`npx eas build -p android --profile release-apk` or local Gradle `./gradlew assembleRelease` if Android SDK + JDK 17 exist locally), publish it to GitHub Releases (`gh release create`), verify `SMS_APP_HASH` from app startup logs (`adb logcat -s ReactNativeJS:I SmsAppHash:D`), set `SMS_APP_HASH` on Render, and push any final config updates cleanly to `Sowji0118/agro-mirai`.

### Phase 8: Final Verification
Verify live endpoints (`/health`, OTP SMS test with `curl` to `POST /v2/auth/request-otp`, Vercel `/` and `/admin/` login, mobile APK install/login) and give me a clean summary of all my live URLs and accounts.
```
