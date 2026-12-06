# AGRO MIRAI — Final HOD Showcase Cleanup Prompt (Antigravity 1-Paste)

Download this prompt file from the `deliverables` branch, open your working **`agro-mirai` (`main` branch)** folder in **Antigravity**, copy **everything inside the markdown prompt block below**, paste it into Antigravity chat, and press Enter.

This prompt removes all documentation, AI setup instructions, engineering journals, dev/training scaffolding, unused tests, and any AI-style or prior-author (`Ritesh`) code comments/traces — **while strictly keeping every runtime file required for your mobile app, Render API, ONNX CNN service, Supabase database, Vercel landing page, and Admin dashboard to run cleanly for your HOD showcase.**

---

```markdown
You are preparing this **AGRO MIRAI** repository for my final HOD showcase and project demonstration.

My goal: strip away **all** documentation, AI instructions, internal module/architecture journals, unused dev/training/test scaffolding, and any comments or traces mentioning AI assistants (`Claude`, `Antigravity`, etc.) or any prior author (`Ritesh`), leaving **only the clean, essential runtime and deployment code** required for the mobile app, Render backend, CNN ONNX service, Vercel landing page + admin dashboard, and Supabase migrations to keep working seamlessly.

## Strict Safety Rules (DO NOT BREAK PRODUCTION)
1. **Create a safety backup branch first:** Before deleting or rewriting anything, run `git status` to ensure no uncommitted secrets exist, and create a local safety backup branch: `git branch backup-pre-hod-clean`.
2. **Never delete or commit gitignored runtime credentials:** Preserve local `.env`, `mobile/google-services.json`, `mobile/firebase-adminsdk-key.json`, `mobile/release-keys/`, and `.vercel/` untouched and verify `.gitignore` still excludes them.
3. **Preserve live ownership endpoints:** Keep my active production endpoints and IDs intact across `mobile/src/config.ts`, `mobile/app.json`, `mobile/app.config.js`, `render.yaml`, `web/admin/vercel.json`, and `web/landing/vercel.json` (do NOT revert them to placeholder or old URLs).
4. **Test before pushing:** Only commit and push once the verification gate at the end passes with zero broken imports or build errors.

---

## Step 1: Relocate Runtime Asset Out of `specs/` Before Deleting `specs/`
`src/agro_mirai/acquisition/earth_engine.py` currently reads `specs/domains/fixtures/ndvi_cache.json` as its offline fallback (`DEFAULT_CACHE_PATH`).
1. Copy `specs/domains/fixtures/ndvi_cache.json` to `src/agro_mirai/acquisition/ndvi_cache.json`.
2. Update `DEFAULT_CACHE_PATH` in `src/agro_mirai/acquisition/earth_engine.py` to:
   `Path(__file__).resolve().parent / "ndvi_cache.json"`.
3. Only after that relocation works cleanly, delete `specs/` in Step 2.

---

## Step 2: Keep ONLY Essential Runtime & Deployment Files
Keep these directories and files strictly intact (aside from scrubbing AI/module comments in Step 4):

- **Core Flask Backend (`src/agro_mirai/`):**
  - `app.py`, `__init__.py`, `acquisition/` (plus relocated `ndvi_cache.json`), `api/`, `auth/`, `feedback/`, `models/` (including `models/data/ecocrop_crops.json`), `persistence/`, `processing/`, `voice/` (keep every module imported by `app.py`, routes, or `voice_client.py` unless Step 3 confirms zero callers).
- **Active CNN Service (`services/cnn-onnx/`):**
  - `app.py`, `requirements.txt`, `model/disease_cnn_mobilenetv2.onnx`, `model/disease_cnn_class_names.json`, `model/disease_cnn_calibration.json`.
- **Mobile App (`mobile/`):**
  - `App.tsx`, `app.json`, `app.config.js`, `eas.json`, `index.ts`, `package.json`, `package-lock.json`, `tsconfig.json`, `icons.tsx`, `assets/`, `modules/`, `plugins/`, and non-test source files under `mobile/src/`.
- **Web Landing + Admin Dashboard (`web/`):**
  - `web/landing/`: `index.html`, `download.html`, `assets/`, `vercel.json`, `robots.txt`, `sitemap.xml`, `.gitignore`, `site.webmanifest`, `favicon.ico`, and verification HTML files (clean `llms.txt` can be removed with docs).
  - `web/admin/`: ONLY the 6 shipped static assets + proxy/routing files (`index.html`, `admin.js`, `style.css`, `tailwind.generated.css`, `logo-mark.png`, `favicon.ico`, `vercel.json`, `.gitignore`, plus `dev-server.mjs` if kept for local demo — remove Tailwind/test configs).
- **Database Migrations (`supabase/migrations/` and `migrations/`):**
  - Keep `supabase/migrations/` (required for `npx supabase db push`) and optionally `migrations/` SQL files if kept for local SQLite schema setup.
- **Deploy & Runtime Configs:**
  - `render.yaml`, `requirements.txt`, `.env.example`, `.gitignore`, `.gitattributes`.
  - `.github/workflows/deploy.yml`, `.github/workflows/keep_alive.yml`, `.github/workflows/publish-update.yml`.
  - **Only if cron sweeps are enabled:** keep `tools/push_sweep.py` + `.github/workflows/push_sweep.yml` and `tools/quota_alert_sweep.py` + `.github/workflows/quota_alert_sweep.yml`; otherwise delete both pairs cleanly.

---

## Step 3: Remove All Documentation, AI Instructions, & Unnecessary Dev/Training Files
Delete all of the following (never remove an active runtime dependency without checking imports via grep + AST):

1. **AI Instructions & Documentation:**
   - `CLAUDE.md`, `ANTIGRAVITY_SETUP_PROMPT.md`, `.claude/`, `.superpowers/` (if present).
   - `docs/` (entire directory).
   - `decisions/` (entire directory).
   - `README.md` (remove completely, or ask only if I want a tiny 5-line title README).
   - `web/admin/README.txt`, `web/landing/llms.txt`.
2. **Spec Files & Unused Raw Training Datasets:**
   - `specs/` (only AFTER relocating `ndvi_cache.json` in Step 1!).
   - `data/` (`data/README.md`, `data/raw/*.csv` — first grep `src/` and `services/cnn-onnx/` to confirm 0 runtime reads of `data/`).
3. **Unused Legacy Services, Tests, Dev Dependencies & Training Scripts:**
   - `services/cnn-inference/`, `services/voice/`, `docker-compose.yml` (check `git grep` first: `render.yaml` deploys only `agro-mirai` and `services/cnn-onnx`; if `src/agro_mirai/voice/remote_voice.py` or `voice_client.py` optionally hits `VOICE_SERVICE_URL`, do NOT break `voice_client.py` imports when removing `services/voice/`).
   - `tests/` (entire folder) and `services/cnn-onnx/tests/`.
   - `requirements-dev.txt`.
   - `web/admin/tests/`, `web/admin/playwright.config.js`, `web/admin/vitest.config.js`, `web/admin/package.json`, `web/admin/package-lock.json`, `web/admin/tailwind.config.js`, `web/admin/tailwind.input.css` (keep `web/admin/tailwind.generated.css`!).
   - `mobile/src/__tests__/` and any `*.test.ts` / `*.test.tsx` inside `mobile/src/`.
   - `.github/workflows/ci.yml` (since `tests/` and `tools/check_specs.py` are being removed, CI would fail otherwise).
   - Unused `tools/` scripts (first grep `src/` and kept `.github/workflows/`): remove `backup_supabase.py`, `build_ecocrop_table.py`, `calibrate_disease_cnn.py`, `check_specs.py`, `eval_disease_cnn_forgetting.py`, `feedback_report.py`, `gen_migrations.py`, `generate_voice_fixtures.py`, `seed_fixture.py`, `seed_ndvi_cache.py`, `train_disease_cnn.py`, `train_disease_cnn_plantdoc.py` (keep `tools/` only if `push_sweep.py` / `quota_alert_sweep.py` stay active; if deleted, remove `tools/` completely).

---

## Step 4: Deep Scrub of AI-Generated Traces, "Module" Numbers & Former Author Mentions
Run a full-repo search across every remaining tracked text/code file (`.py`, `.ts`, `.tsx`, `.js`, `.html`, `.css`, `.json`, `.yml`, `.txt`, `.sh`):

```bash
git grep -inE "ritesh|claude|antigravity|anthropic|copilot|llm-generated|module [0-9]|blocker [ab]|decisions/|specs/core|specs/domains|docs/|xi27|agromirai\.vercel|com\.ritesh|honest caveat|handoff|session [0-9]"
```

For **every** match in retained files (`src/agro_mirai/`, `services/cnn-onnx/`, `mobile/`, `web/`, `requirements.txt`, `.env.example`, `.github/workflows/`):
1. **Rewrite docstrings & comments** to read like crisp, ordinary human software engineering comments (remove all `"Module 03"`, `"Module 19"`, `"Module 54"`, `"ADR 00xx"`, `"see decisions/..."`, `"see docs/..."`, `"Blocker A/B"`, `"per CLAUDE.md"`, and conversational AI-journal explanations while preserving functional code and comments explaining non-obvious business logic).
2. **Clean `requirements.txt` & `.env.example`** by removing module/ADR references while keeping clear deployment variable comments.
3. **Check `web/landing/index.html`** copy so it focuses cleanly on product features and results without dev-journal meta commentary, keeping my working download/API links intact.
4. Confirm git author identity on new commits uses `Sowjanya N` (matching my GitHub account `Sowji0118`). *(Ask me first before doing any history-rewriting force-push/squash if I want old commits cleaned too.)*

---

## Step 5: Mandatory Verification Gate Before Committing & Pushing
Run ALL checks after the final edit:

1. **Zero AI/Ritesh/doc-ref scan:**
   Re-run `git grep -inE "ritesh|claude|antigravity|module [0-9]|decisions/|specs/core|docs/|xi27|agromirai\.vercel|com\.ritesh"` and confirm **zero matches**.
2. **Backend boot & `/health` smoke check:**
   ```powershell
   $env:PYTHONPATH = "src"
   python -c "from agro_mirai.api.app import create_app; app = create_app(); r = app.test_client().get('/health'); print(r.status_code, r.get_json()); assert r.status_code == 200"
   ```
3. **NDVI cache relocation check:**
   ```powershell
   $env:PYTHONPATH = "src"
   python -c "from agro_mirai.acquisition.earth_engine import DEFAULT_CACHE_PATH; assert DEFAULT_CACHE_PATH.exists(), DEFAULT_CACHE_PATH; print('NDVI cache OK:', DEFAULT_CACHE_PATH)"
   ```
4. **Admin JS syntax check & Deploy bundle check:**
   ```powershell
   node --check web/admin/admin.js
   ```
   Confirm `.github/workflows/deploy.yml` still points cleanly to the exact 6 files present in `web/admin/`.
5. **Mobile TypeScript compile check:**
   ```powershell
   cd mobile; npx tsc --noEmit; cd ..
   ```
6. **Push & Live Health Check:**
   - Stage, commit (with clean commit message), and push to `origin main` (`https://github.com/Sowji0118/agro-mirai`).
   - Verify live backend (`curl https://agro-mirai-rhww.onrender.com/health`) and Vercel landing page (`https://landing-beta-rust-27.vercel.app`) return HTTP `200`, and confirm Vercel CD deployment succeeds if GitHub Actions `Deploy (Vercel)` runs.
```
