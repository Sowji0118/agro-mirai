// End-to-end coverage for the real admin dashboard: starts a seeded
// Flask backend (SQLite, e2e-only DB file) plus the same dev-server.mjs
// proxy production uses (see README.txt), then drives it with a real
// browser. BACKEND_PORT/PROXY_PORT differ from the README's own
// defaults (5000/3100) so this never collides with a dev server a
// person already has running locally.
import { defineConfig } from '@playwright/test';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PYTHON = process.env.E2E_PYTHON || path.join(__dirname, '..', '..', '.venv', 'Scripts', 'python.exe');
const BACKEND_PORT = 5057;
const PROXY_PORT = 3157;

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 30000,
  fullyParallel: false,
  retries: 0,
  reporter: [['list']],
  use: {
    baseURL: `http://localhost:${PROXY_PORT}`,
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: `"${PYTHON}" tests/e2e/seed_admin.py && "${PYTHON}" -m flask --app agro_mirai.api.app:create_app() run --port ${BACKEND_PORT}`,
      cwd: __dirname,
      port: BACKEND_PORT,
      timeout: 30000,
      reuseExistingServer: false,
      env: {
        PYTHONPATH: path.join(__dirname, '..', '..', 'src'),
        DATABASE_URL: path.join(__dirname, 'tests', 'e2e', 'e2e.db'),
        FLASK_SECRET_KEY: 'e2e-test-secret-key-not-for-prod',
        SESSION_COOKIE_SAMESITE: 'Lax',
        OTP_PROVIDER: 'log',
        TRUST_PROXY: '0',
      },
    },
    {
      command: `node dev-server.mjs`,
      cwd: __dirname,
      port: PROXY_PORT,
      timeout: 15000,
      reuseExistingServer: false,
      env: {
        BACKEND_URL: `http://localhost:${BACKEND_PORT}`,
        PORT: String(PROXY_PORT),
      },
    },
  ],
});
