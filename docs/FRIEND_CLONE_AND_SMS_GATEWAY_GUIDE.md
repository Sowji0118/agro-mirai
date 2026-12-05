# Independent Clone & SMS Gateway Setup Guide (End-to-End)

This quick-reference guide explains everything your friend needs to take a ZIP of **AGRO MIRAI**, run their **own completely isolated instance** (separate backend, database, mobile app, push notifications, and admin dashboard), and wire **their own Android phone + SIM number** via **SMS Gateway for Android (`capcom6/android-sms-gateway`)** — whether hosting locally or in the cloud.

---

## 0. Before You ZIP & Send the Code (What NOT to Share)

Even though the code, theme, and features are identical, **never include your local secret, DB, or signing files** in the ZIP, or your friend's build could connect to your database, Firebase project, or EAS updates.

Exclude these gitignored files/folders when creating the ZIP (or use `git archive --format=zip HEAD -o agro-mirai-clean.zip`):

| Excluded path | Why your friend must NOT inherit yours |
|---|---|
| `.env` | Contains your Supabase, Render, Sarvam, Gemini, OpenRouter, Groq, SMTP, GEE, and SMSGate secrets |
| `agro_mirai.db`, `web/admin/tests/e2e/e2e.db` | Local SQLite databases with your test farmer/admin data |
| `mobile/google-services.json` | Tied to your Firebase project (`agro-mirai-push`) |
| `mobile/firebase-adminsdk-key.json` | Google service account key for your Firebase Cloud Messaging |
| `mobile/release-keys/` | Your Android release signing keystore + `credentials.txt` |
| `mobile/.env*`, `web/*/.env*` | Local environment overrides and Vercel link metadata (`.vercel/`) |
| `mobile/android/`, `mobile/ios/`, `node_modules/`, `.venv/` | Machine-specific native builds and dependencies (regenerated cleanly on friend's PC) |

---

## 1. Isolation Map: Your Instance vs. Friend's Instance

Every component below must belong independently to your friend so nothing crosses over:

| Layer | Where it's configured in code | Must be replaced for friend's own instance |
|---|---|---|
| **SMS Gateway phone & SIM** | Friend's spare/personal Android phone + `.env` (`SMS_GATEWAY_USER`, `SMS_GATEWAY_PASS`) | Friend's own SMSGate account / local server credentials |
| **Backend OTP switch** | `src/agro_mirai/api/app.py` reads `OTP_VERIFICATION_REQUIRED` | Set `OTP_VERIFICATION_REQUIRED=1` (**defaults to `0`/OFF in code!**) |
| **Database** | `DATABASE_URL` (SQLite) or `SUPABASE_URL` + `SUPABASE_KEY` | Your own SQLite file or Supabase project (`supabase/migrations/` / `migrations/postgres/`) |
| **Backend URL & Render** | `render.yaml`, `mobile/src/config.ts`, `web/*/vercel.json`, `render_logs.py` | Your own Render service URL (`PRODUCTION_API_BASE_URL`), `RENDER_SERVICE_ID`, and `RENDER_OWNER_ID` |
| **Mobile App Identity** | `mobile/app.json` (`android.package`, plus `eas init` fields) | Your Android package name (default `com.agromirai.mobile`), Expo/EAS project, and Firebase `google-services.json` |
| **Signing Key & Autofill Hash** | `mobile/plugins/withReleaseSigning.js`, `SMS_APP_HASH` | Friend's own keystore + newly derived 11-char `SMS_APP_HASH` |

---

## 2. How AGRO MIRAI Sends SMS OTPs Under the Hood

Knowing what the backend already does avoids guesswork:

1. **Auth toggle ([app.py](../src/agro_mirai/api/app.py#L257-L268))**:
   - `OTP_VERIFICATION_REQUIRED` **defaults to `"0"`**. When `"0"`, `POST /v2/auth/request-otp` immediately creates/logs in the farmer and returns `session_token` + `"otp_sent": false` without sending any SMS.
   - To enable real OTP login, your friend **must set `OTP_VERIFICATION_REQUIRED=1`**.
   - Even when `OTP_VERIFICATION_REQUIRED=0`, `build_otp_sender()` runs at startup and **refuses to boot if `FLASK_ENV=production` and `OTP_PROVIDER=log`**.
2. **Phone normalization ([auth_v2.py](../src/agro_mirai/api/routes/auth_v2.py#L43-L64))**:
   - Bare 10-digit Indian numbers (`6–9` followed by 9 digits) are normalized automatically to E.164 `+91XXXXXXXXXX`.
3. **Gateway request ([otp_providers.py](../src/agro_mirai/auth/otp_providers.py#L43-L230))**:
   - `build_otp_sender()` constructs `SmsGatewaySender` reading:
     - `SMS_GATEWAY_URL` (defaults to `https://api.sms-gate.app/3rdparty/v1/message` for Cloud mode; set to `http://<phone-local-ip>:8080/message` for LAN Local Server mode)
     - `SMS_GATEWAY_USER` and `SMS_GATEWAY_PASS` (HTTP Basic Auth)
     - `SMS_GATEWAY_DEVICE_ID` (optional — included as `"deviceId"` only when set, for multi-device accounts)
     - `SMS_APP_HASH` (optional 11-char Android SMS Retriever hash)
   - Payload sent by the backend:
     ```json
     {
       "textMessage": {
         "text": "<#> 123456 is your AGRO MIRAI login code.\n\n<optional 11-char SMS_APP_HASH>"
       },
       "phoneNumbers": ["+91XXXXXXXXXX"]
     }
     ```

---

## 3. Setting Up SMS Gate (`capcom6/android-sms-gateway`) on Friend's Phone

Your friend installs the open-source **SMS Gateway for Android™** app (`https://sms-gate.app` / `https://github.com/capcom6/android-sms-gateway`) on an Android phone with their active SIM card.

### 3.1 Install & Android System Permissions

1. **Download the app**: Google Play restricts `SEND_SMS` apps, so install the official signed APK from GitHub Releases (`capcom6/android-sms-gateway`) or F-Droid / `sms-gate.app`.
2. **Allow Restricted Settings (Android 13+ sideloaded APKs)**:
   - Open **Android Settings → Apps → See all apps → SMS Gateway**.
   - Tap the **three-dot menu (⋮)** in the top-right corner → **Allow restricted settings** (confirm with PIN/biometrics).
   - *If you skip this, Android greys out SMS permissions.*
3. **Grant app permissions**:
   - Open **SMS Gateway** and grant **SMS** permission (plus **Notifications** so the foreground service stays visible and alive).
4. **Disable Battery Optimization (Critical)**:
   - **Settings → Apps → SMS Gateway → App battery usage → Unrestricted** (disable battery optimization).
   - On Xiaomi/Realme/Oppo/Vivo/OnePlus phones, also enable **Autostart / Background running** and lock the app in Recents.
5. **Dual-SIM check**:
   - Ensure the phone has mobile signal and an active SMS pack/balance on the **default SMS SIM** (or pick the desired SIM slot inside SMSGate **Settings**).
   - Keep the phone powered/charged and online (Wi-Fi or mobile data).

### 3.2 Choosing Cloud Server vs. Local Server (How to Get Server Address, Username, Password & Device ID)

Inside the **SMS Gateway** Android app on the **Home** tab, there are two distinct server cards. Pick **Mode A (Cloud)** for almost all setups, or **Mode B (Local)** only for offline/LAN laptop demos.

---

#### Mode A: Cloud Server Mode (Recommended — Works for Both Local & Cloud Backends, Zero Code Edits)

In Cloud mode, the phone opens an outbound connection (FCM + SSE) to SMSGate's cloud relay (`api.sms-gate.app`), so **your backend does not need direct network access to the phone**. It works identically whether Flask runs on your friend's laptop (`localhost:5000`) or on Render.

1. Open **SMS Gateway** → **Home** tab.
2. Locate the **Cloud Server** card and toggle the switch **ON** (or tap **Connect / Start**).
3. **Where to find each value**:
   - **Server Address**:
     - Public Cloud (default): `https://api.sms-gate.app`
     - Exact send endpoint used by AGRO MIRAI: `https://api.sms-gate.app/3rdparty/v1/message` *(SMSGate's v1 docs also accept `/3rdparty/v1/messages`; `otp_providers.py` defaults to `/3rdparty/v1/message`)*.
     - *Self-hosted Private Cloud alternative*: If your friend hosts their own private SMSGate server container instead of `api.sms-gate.app`, open the app's **Settings → Cloud Server** and enter their self-hosted server URL before toggling Cloud Server ON (then wire `SMS_GATEWAY_URL` as shown in Mode B below).
   - **Username & Password**:
     - Automatically generated and displayed directly under the **Cloud Server** card on the **Home** tab as soon as it connects (look for the **Username** and **Password** lines with copy buttons).
     - You can also sign into the SMSGate Web Dashboard (`https://dashboard.sms-gate.app`) using that username & password to manage devices, rotate credentials, or inspect message delivery logs.
   - **Device ID**:
     - Displayed in the app under **Cloud Server / Settings** (and in `https://dashboard.sms-gate.app` or via `GET https://api.sms-gate.app/3rdparty/v1/devices`).
     - **When is Device ID needed?**
       - **1 phone on the account**: **Not needed at all.** Omit `SMS_GATEWAY_DEVICE_ID` and SMSGate automatically delivers via the single connected phone.
       - **2+ phones sharing the same SMSGate account**: Set `SMS_GATEWAY_DEVICE_ID=<device-id>` in `.env` or Render env vars — `SmsGatewaySender` automatically passes `"deviceId"` when set.

4. **Test Mode A with `curl` from friend's computer**:
   ```bash
   curl -X POST -u "<CLOUD_USERNAME>:<CLOUD_PASSWORD>" \
     -H "Content-Type: application/json" \
     -d '{"textMessage":{"text":"Test OTP 123456"},"phoneNumbers":["+91XXXXXXXXXX"]}' \
     https://api.sms-gate.app/3rdparty/v1/message
   ```
   A `200`/`201`/`202` JSON response followed by a real SMS from the friend's phone confirms SMSGate Cloud is working.

---

#### Mode B: Local Server Mode (LAN / Same-Wi-Fi Only)

In Local mode, the phone runs an HTTP server directly on port `8080`. It requires **zero internet dependency on external cloud relays**, **but** the backend MUST be able to reach the phone's IP:
- Works when Flask runs **locally on a laptop on the same Wi-Fi network** as the phone.
- Does **NOT** work from a public cloud backend (Render/Vercel) unless you expose the phone via VPN/tunnel (e.g., Tailscale/Cloudflare Tunnel).

1. Connect the Android gateway phone and the laptop running Flask to the **same Wi-Fi network**. *(Tip: set a static DHCP lease for the phone in the router so its local IP doesn't change.)*
2. Open **SMS Gateway** → **Home** tab.
3. Toggle the **Local Server** card **ON** and start the service.
4. **Where to find each value**:
   - **Server Address**: Shown directly on the **Local Server** card, e.g. `http://192.168.1.45:8080` (default port is **`8080`**; interactive Swagger docs live at `http://192.168.1.45:8080/docs`).
     - **Important endpoint difference**: Local Server uses the path **`/message`** (not `/3rdparty/v1/message`), so the full URL is:
       `http://192.168.1.45:8080/message`
   - **Username & Password**: Automatically generated and shown directly under the **Local Server** card on the **Home** tab (separate from Cloud credentials!).
   - **Device ID**: **Not applicable / not needed** in Local Server mode because requests go directly to that single phone's IP and port.

5. **Test Mode B with `curl` from the laptop on the same Wi-Fi**:
   ```bash
   curl -X POST -u "<LOCAL_USERNAME>:<LOCAL_PASSWORD>" \
     -H "Content-Type: application/json" \
     -d '{"textMessage":{"text":"Test OTP 123456"},"phoneNumbers":["+91XXXXXXXXXX"]}' \
     http://<PHONE_LOCAL_IP>:8080/message
   ```

6. **Configure `SMS_GATEWAY_URL` for Mode B (or Private Cloud URL)**:
   [`build_otp_sender()`](../src/agro_mirai/auth/otp_providers.py#L209-L230) already reads `SMS_GATEWAY_URL` from the environment (defaulting to `https://api.sms-gate.app/3rdparty/v1/message` when unset). Simply set `SMS_GATEWAY_URL=http://<PHONE_LOCAL_IP>:8080/message` in `.env`.

---

## 4. Setting Up Friend's Independent Backend (Local & Cloud)

### Option 4A: Run Backend Locally (Laptop)

```powershell
# From the extracted project root
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

# Seed SQLite DB with demo field data
python tools\seed_fixture.py --backend sqlite --db-path agro_mirai.db

# Create your friend's private .env
copy .env.example .env            # macOS/Linux: cp .env.example .env
```

Edit `.env` with your friend's own settings (minimum required for real SMS OTP):

```ini
FLASK_ENV=development
DATABASE_URL=agro_mirai.db
API_KEY=<generate-new-random-hex>
FLASK_SECRET_KEY=<generate-new-64-char-hex>
FARMER_ID=11111111-1111-4111-8111-111111111111

# --- ENABLE REAL SMS OTP (CRITICAL) ---
OTP_VERIFICATION_REQUIRED=1
OTP_PROVIDER=sms_gateway
SMS_GATEWAY_USER=<username-from-smsgate-app>
SMS_GATEWAY_PASS=<password-from-smsgate-app>

# Optional: only needed if you added SMS_GATEWAY_URL support for Local Server / Private Server
# SMS_GATEWAY_URL=http://192.168.1.45:8080/message

# Optional: 11-char Android autofill signature for friend's mobile build (see Section 5)
# SMS_APP_HASH=<friend-11-char-hash>
```

Start Flask (Windows PowerShell):
```powershell
$env:PYTHONPATH="src"
python -m flask --app agro_mirai.api.app:create_app run --host 0.0.0.0 --port 5000
```
*(Using `--host 0.0.0.0` lets your friend's physical phone reach the laptop backend over Wi-Fi.)*

---

### Option 4B: Host Friend's Backend in the Cloud (Render + Supabase)

1. **Create friend's own GitHub repo** from the ZIP and push it.
2. **Create a brand-new Supabase project** (see [CLI_OWNERSHIP_SETUP_GUIDE.md](CLI_OWNERSHIP_SETUP_GUIDE.md) for full Supabase CLI commands):
   - Apply all migrations using `supabase db push` (`supabase/migrations/`) or run `migrations/postgres/001`–`017` in chronological order.
   - Copy the new Supabase **Project URL** (`SUPABASE_URL`) and **Service Role key** (`SUPABASE_KEY` — required because `20261015000001_add_rls.sql` / `017_add_rls.sql` enables RLS).
3. **Deploy on your own Render account**:
   - [`render.yaml`](../render.yaml) is already pointed at `https://github.com/Sowji0118/agro-mirai` (`web` Blueprint with `-w 1 --threads 4`).
   - *(Keep `-w 1`! OTPs and rate limits live in process memory in `OtpStore` / `Flask-Limiter`; multiple workers break `/verify-otp`.)*
4. **Set Render Environment Variables**:
   - Core DB & security: `FLASK_ENV=production`, `PYTHONPATH=src`, `SUPABASE_URL`, `SUPABASE_KEY`, `FLASK_SECRET_KEY`, `API_KEY`, `FARMER_ID`
   - OTP & SMSGate (**Cloud Mode required** on Render unless tunneled):
     - `OTP_VERIFICATION_REQUIRED=1`
     - `OTP_PROVIDER=sms_gateway`
     - `SMS_GATEWAY_USER=<cloud-username-from-smsgate>`
     - `SMS_GATEWAY_PASS=<cloud-password-from-smsgate>`
     - `SMS_APP_HASH=<11-char-hash>` *(once mobile app is built)*
   - Render Admin Log Lookup (optional — [`render_logs.py`](../src/agro_mirai/api/render_logs.py#L26) requires explicit config, no hardcoded service ID):
     - `RENDER_API_KEY`, `RENDER_SERVICE_ID`, `RENDER_OWNER_ID`
   - AI / Weather / Voice / Push keys (friend's own keys as listed in [`.env.example`](../.env.example)):
     - `GEMINI_API_KEY_1..N`, `OPENROUTER_API_KEY_1..3`, `GROQ_API_KEY_1..3`, `SARVAM_API_KEY_1..3`, `OPENROUTER_VISION_API_KEY_1..3`, `GROQ_VISION_API_KEY_1..3`, `PLANT_DISEASE_API_KEY_1..3`, `OPENWEATHER_API_KEY`, `EE_SERVICE_ACCOUNT_JSON`

5. **Verify Backend OTP End-to-End before touching Mobile**:
   ```bash
   # 1. Trigger OTP SMS to friend's test number
   curl -X POST https://<friend-backend>/v2/auth/request-otp \
     -H "Content-Type: application/json" \
     -d '{"phone":"9876543210","name":"Test Farmer","preferred_language":"en"}'
   # Expected: {"is_new_farmer":true,"otp_sent":true,"phone":"+919876543210"}
   # And the SMS arrives from the friend's SMSGate phone!

   # 2. Verify OTP received on phone
   curl -X POST https://<friend-backend>/v2/auth/verify-otp \
     -H "Content-Type: application/json" \
     -d '{"phone":"9876543210","otp":"<6-digit-code-from-sms>"}'
   # Expected: HTTP 200 with farmer profile + session_token
   ```

---

## 5. Setting Up Friend's Independent Mobile App (`mobile/`)

Plain Expo Go cannot run this app (it uses `@maplibre/maplibre-react-native` and the custom Kotlin `SmsRetriever` native module). Your friend needs a **dev-client** or **release APK** built with their own config.

### 5.1 Disconnect From Your Backend, Firebase, and EAS Account

Update these files in `mobile/` before building:

1. **Backend URL ([`mobile/src/config.ts`](../mobile/src/config.ts#L51))**:
   - Currently points to `https://agro-mirai.onrender.com`. If your Render service receives a different `.onrender.com` slug, update `PRODUCTION_API_BASE_URL` to match:
     ```ts
     const PRODUCTION_API_BASE_URL = 'https://<your-render-service>.onrender.com';
     ```
   - *(For local testing on the same Wi-Fi, you don't even have to change `PRODUCTION_API_BASE_URL` if you run with `EXPO_PUBLIC_USE_LOCAL_BACKEND=true` or `EXPO_PUBLIC_API_BASE_URL=http://<laptop-ip>:5000`.)*

2. **App Identity & Expo/EAS ([`mobile/app.json`](../mobile/app.json#L1-L78))**:
   - `android.package` is cleanly set to `"com.agromirai.mobile"`, with previous Expo `owner`, `updates.url`, and `extra.eas.projectId` removed.
   - Run `npx eas init` inside `mobile/` so Expo writes **your** own `owner`, `updates.url`, and `extra.eas.projectId`.

3. **Firebase Project (`mobile/google-services.json`)**:
   - In the Firebase Console, your friend creates **their own Firebase project**, registers an Android app with their **new `android.package`** ID, downloads `google-services.json`, and saves it to `mobile/google-services.json`.
   - For push notifications in standalone APKs: generate a Firebase Service Account JSON key and upload it under their own EAS project via `npx eas credentials -p android` → `Push Notifications` → `Google Service Account Key (FCM V1)`.

4. **Android Release Keystore (Optional for local dev, Required for release APK)**:
   - [`withReleaseSigning.js`](../mobile/plugins/withReleaseSigning.js) falls back gracefully to Android's debug keystore if `mobile/release-keys/release.keystore` does not exist.
   - For a proper release APK, your friend generates their own keystore:
     ```bash
     keytool -genkeypair -v -storetype PKCS12 -keystore mobile/release-keys/release.keystore -alias agro-mirai-release -keyalg RSA -keysize 2048 -validity 10000
     ```
     and sets `RELEASE_KEYSTORE_PASSWORD` in the shell when building.

### 5.2 Install & Build Mobile App

```powershell
cd mobile
npm install
```

- **Local Dev Client (testing against local laptop backend on same Wi-Fi)**:
  ```powershell
  npx expo run:android
  # In PowerShell, start Metro pointing to the laptop backend:
  $env:EXPO_PUBLIC_USE_LOCAL_BACKEND="true"
  npx expo start --dev-client
  ```
- **Standalone Release APK (pointing to friend's Cloud Render backend)**:
  - Option 1 (Local Gradle build, after setting `PRODUCTION_API_BASE_URL` and optional `RELEASE_KEYSTORE_PASSWORD`):
    ```powershell
    npx expo prebuild --platform android --clean
    cd android
    .\gradlew assembleRelease
    # Output: mobile/android/app/build/outputs/apk/release/app-release.apk
    ```
  - Option 2 (EAS Cloud build):
    ```powershell
    npx eas build --platform android --profile release-apk
    ```

### 5.3 Getting the Friend's `SMS_APP_HASH` (For Silent OTP Autofill)

Because the friend changed `android.package` (and uses their own signing key), your old `SMS_APP_HASH` will **not** auto-fill on their APK!

1. Install and launch the **dev client** build on a physical Android phone.
2. Connect via USB (`adb devices`) and watch logs while opening the sign-in screen (`Onboarding.tsx` logs `getAppSignatures()` automatically in `__DEV__` builds):
   ```bash
   adb logcat -s ReactNativeJS:I SmsAppHash:D
   ```
3. Copy the 11-character base64 hash printed next to `SmsAppHash`.
4. Set `SMS_APP_HASH=<those-11-chars>` in the friend's backend `.env` / Render environment variables.
5. **Important note on separate debug vs. release keys**: The hash depends on `packageName + signing certificate`. If your friend generates a custom `release.keystore`, compute the hash from the **release APK** (install the release APK once and inspect the signing certificate SHA-256 or run Google's AppSignatureHelper / check `keytool -list -v -keystore release.keystore`), because the silent Retriever hash for a release APK only matches the release keystore!
6. *Good news*: Even if `SMS_APP_HASH` is omitted or doesn't match yet, [`SmsRetrieverModule.kt`](../mobile/modules/sms-retriever/android/src/main/java/expo/modules/smsretriever/SmsRetrieverModule.kt#L107-L159) runs Android's **SMS User Consent API** in parallel (shows a one-tap *"Allow Agro Mirai to read this SMS?"* system prompt) and manual 6-digit entry always works.

---

## 6. Setting Up Friend's Web Admin & Landing Page (Optional)

1. **Admin Dashboard (`web/admin/`)**:
   - **Local**:
     ```bash
     cd web/admin
     BACKEND_URL=http://localhost:5000 node dev-server.mjs
     # Open http://localhost:3100
     ```
   - **Cloud (Vercel)**: Verify [`web/admin/vercel.json`](../web/admin/vercel.json) and [`web/landing/vercel.json`](../web/landing/vercel.json) rewrites match your Render backend URL (pre-configured for `https://agro-mirai.onrender.com`), then deploy (`npx vercel --prod`).
   - **Seed an admin user** (see [`web/admin/tests/e2e/seed_admin.py`](../web/admin/tests/e2e/seed_admin.py) for the exact pattern: insert a `Farmer` with `role="admin"`, `email=...`, and `password_hash=hash_password(...)` into your SQLite/Supabase DB).
2. **Landing Page (`web/landing/`)**:
   - [`web/landing/admin/`](../web/landing/admin) mirrors `web/admin/` so both landing page and admin dashboard ship together on one Vercel project. Keep them in sync (`.github/workflows/deploy.yml` copies them automatically on deploy).
   - Publish your signed APK via GitHub Releases (`gh release create ...`) so `/download` and `index.html` download links work cleanly.

---

## 7. Quick Troubleshooting Checklist

| Symptom | Most Likely Cause & Fix |
|---|---|
| App logs straight in without asking for OTP (`"otp_sent": false`) | `OTP_VERIFICATION_REQUIRED` is `"0"` (the default). Set `OTP_VERIFICATION_REQUIRED=1` on the backend and restart. |
| Production deploy crashes on boot (`OtpProviderConfigError`) | `FLASK_ENV=production` cannot run with `OTP_PROVIDER=log`. Set `OTP_PROVIDER=sms_gateway`, `SMS_GATEWAY_USER`, and `SMS_GATEWAY_PASS`. |
| API returns HTTP 502 `"Couldn't send the code, try again"` | Wrong `SMS_GATEWAY_USER`/`SMS_GATEWAY_PASS`, SMSGate toggle turned off / phone offline / battery-killed, phone SIM out of SMS credit, or `SMS_GATEWAY_URL` points to an unreachable IP/port. |
| Using SMSGate Local Server fails with connection timeout | Backend is in the cloud (Render cannot reach `192.168.x.x`), phone & laptop are on different Wi-Fi subnets, or `SMS_GATEWAY_URL` is unset (defaults to `https://api.sms-gate.app/3rdparty/v1/message` instead of `http://<phone-ip>:8080/message`). |
| SMS arrives on farmer's phone, but OTP box does not auto-fill | `SMS_APP_HASH` is missing or was computed from the debug keystore while testing a release-signed APK (or SMS > 140 bytes). Note User Consent one-tap popup or typing the 6 digits manually still works. |
| Mobile app hits the wrong server or receives someone else's users | `PRODUCTION_API_BASE_URL` in `mobile/src/config.ts` does not match your Render backend URL, or `EXPO_PUBLIC_USE_LOCAL_BACKEND=true` wasn't set when starting Metro locally. |
