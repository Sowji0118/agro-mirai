// admin.js is a plain script (no build step, no module system -- see
// README.txt) consumed by Alpine via x-data="pageFn()" directly in
// index.html. To unit-test its page-component factory functions and
// helpers without re-architecting the shipped file into ES modules,
// this loader runs the real file's source in the current (jsdom) global
// context with vm.runInThisContext, so its top-level `function name(){}`
// declarations land on globalThis exactly like a plain <script> tag
// would in a browser -- then tests call them directly (e.g.
// global.liveLogsPage(), global.esc('<x>')).
import fs from 'fs';
import path from 'path';
import vm from 'vm';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

export function loadAdminJs() {
  const src = fs.readFileSync(path.join(__dirname, '..', 'admin.js'), 'utf8');
  vm.runInThisContext(src, { filename: 'admin.js' });
}
