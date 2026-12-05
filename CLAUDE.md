# AGRO MIRAI — Project Rules & Agent Guide

All AI coding assistants and Antigravity workflows in this workspace should follow these conventions.

## Stack
- **Backend**: Python 3.12 + **Flask 3.1.3** (`src/agro_mirai/`)
- **Mobile**: React Native 0.86 + Expo SDK 57 + TypeScript (`mobile/`)
- **Admin Dashboard & Landing**: Plain HTML/JS + Tailwind + Alpine.js (`web/admin/`, synced into `web/landing/admin/` and deployed via Vercel)
- **Database**: Supabase PostgreSQL (prod, RLS enabled) + SQLite (local dev/tests)
- **Voice & AI**: Sarvam AI cloud primary + self-hosted AI4Bharat/Piper (`services/voice`), Gemini / OpenRouter / Groq cascades, Plant.id / Kindwise + ONNX MobileNetV2 CNN (`services/cnn-onnx`)
- **OTP SMS**: `capcom6/android-sms-gateway` (`OTP_PROVIDER=sms_gateway`) + Android SMS Retriever (`SMS_APP_HASH`)
- *(Note: Cloudflare Workers/Wrangler is **not** used in this project.)*

## Ownership & CLI Setup Guides
- 1-paste Antigravity automation prompt (CLIs + browser auto-open OAuth): [ANTIGRAVITY_SETUP_PROMPT.md](ANTIGRAVITY_SETUP_PROMPT.md)
- End-to-end CLI setup (Supabase CLI, Render Blueprints/CLI/API, Vercel CLI, GitHub `gh` CLI, Firebase CLI, Expo EAS CLI): [docs/CLI_OWNERSHIP_SETUP_GUIDE.md](docs/CLI_OWNERSHIP_SETUP_GUIDE.md)
- Independent SMSGate & mobile isolation walkthrough: [docs/FRIEND_CLONE_AND_SMS_GATEWAY_GUIDE.md](docs/FRIEND_CLONE_AND_SMS_GATEWAY_GUIDE.md)

## Hard Rules

### Never break these
1. **`farmer_id` isolation** — every `/v2` DB query is scoped to the authenticated farmer (`g.farmer_id`). Never leak cross-farmer data.
2. **API response shapes** — `/v2/*` JSON shapes and keys are mobile & admin dashboard contracts; additive only without versioning.
3. **`SMS_APP_HASH` & OTP provider behavior** — `OTP_VERIFICATION_REQUIRED` defaults to `"0"` in `app.py`; set `"1"` for real OTP enforcement and configure `SMS_GATEWAY_USER`/`SMS_GATEWAY_PASS` (`SMS_GATEWAY_URL` for local server mode).
4. **`MEM_CACHE` in `mobile/src/hooks.ts`** — zero-flicker tab switching depends on key parity (`rec:${id}:${keep}`, `sum:${id}`, `irr:${id}`, `dis:${id}:${lang}`). Keep `FieldForm.tsx` and tab keys identical.
5. **`AnimatedSplashScreen.tsx` 2250ms timer** — release-tuned. Leave alone.
6. **`DEVICE_GLOBAL_KEYS` in `mobile/src/storage.ts`** — notification persistence keys stay device-global across account switches.
7. **Database migrations** — keep `supabase/migrations/` and `migrations/postgres/` (`001`–`017`) append-only and in sync with `migrations/sqlite/`. Never edit applied migrations.
8. **Single-worker gunicorn (`-w 1 --threads 4`)** — `OtpStore` and `Flask-Limiter` state live in memory per worker process.

### Code style
- **Python**: Flask blueprints in `src/agro_mirai/api/routes/`, explicit timeouts and structured `ApiError` degradation (never bare 500s on external API failures), Ruff clean on `E4,E7,E9,F`.
- **TypeScript**: Strict mode (`npx tsc --noEmit`), use theme tokens from `mobile/src/theme.ts`, keep React hooks above any early `return`.
- **No leaked secrets or debug DBs**: Never commit `.env`, `google-services.json`, `mobile/release-keys/`, or `.db` files.

## Verification Commands

```powershell
# 1. Spec & OpenAPI contract check
python tools/check_specs.py

# 2. Python lint (CI rules)
ruff check src tools tests --select E4,E7,E9,F

# 3. Core backend tests
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m pytest --ignore=tests/voice --ignore=tests/vision --ignore=services/cnn-inference --ignore=services/voice --ignore=services/cnn-onnx -q

# 4. Microservice & vision/voice suites
.\.venv\Scripts\python.exe -m pytest services/cnn-onnx/tests services/cnn-inference/tests services/voice/tests tests/vision -q

# 5. Admin dashboard unit suite (Vitest)
cd web/admin; npm test

# 6. Mobile TypeScript & Jest suites
cd mobile; npx tsc --noEmit; npx jest --watchAll=false --no-cache
```
