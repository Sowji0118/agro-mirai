import { describe, it, expect, beforeEach, vi } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ADMIN_JS_PATH = path.resolve(__dirname, '..', 'admin.js');

function loadAdminSandbox(fetchImpl) {
  const registered = {};
  const alpineInitListeners = [];
  const docListeners = {};
  const winListeners = {};
  const store = {};
  let cookieStr = '';

  const localStorage = {
    getItem: (k) => (k in store ? store[k] : null),
    setItem: (k, v) => { store[k] = String(v); },
    removeItem: (k) => { delete store[k]; },
  };

  class CustomEventPolyfill {
    constructor(type, init = {}) {
      this.type = type;
      this.detail = init.detail;
    }
  }

  const sandbox = {
    console,
    Date,
    Math,
    JSON,
    Object,
    Array,
    String,
    Number,
    Boolean,
    Error,
    Promise,
    CustomEvent: CustomEventPolyfill,
    Chart: function () { return { destroy() {} }; },
    EventSource: function () {},
    fetch: fetchImpl,
    localStorage,
    Alpine: {
      data(name, fn) { registered[name] = fn; },
    },
    location: { hash: '' },
    history: { replaceState() {} },
    document: {
      addEventListener(ev, fn) {
        (docListeners[ev] = docListeners[ev] || []).push(fn);
        if (ev === 'alpine:init') alpineInitListeners.push(fn);
      },
      get cookie() { return cookieStr; },
      set cookie(val) { cookieStr = String(val); },
      getElementById() { return null; },
    },
    window: null,
  };

  sandbox.window = {
    location: sandbox.location,
    history: sandbox.history,
    localStorage,
    addEventListener(ev, fn, opts) {
      (winListeners[ev] = winListeners[ev] || []).push({ fn, once: !!(opts && opts.once) });
    },
    dispatchEvent(ev) {
      const list = (winListeners[ev.type] || []).slice();
      for (const entry of list) {
        entry.fn(ev);
        if (entry.once) {
          winListeners[ev.type] = winListeners[ev.type].filter((x) => x !== entry);
        }
      }
    },
  };

  const code = fs.readFileSync(ADMIN_JS_PATH, 'utf8');
  vm.runInNewContext(code, sandbox, { filename: 'admin.js' });
  alpineInitListeners.forEach((fn) => fn());

  return { sandbox, registered, store, getCookie: () => cookieStr };
}

describe('adminApp & component fixes', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('registers liveLogsPage alongside core Alpine components on alpine:init', () => {
    const { registered } = loadAdminSandbox(vi.fn());
    expect(typeof registered.liveLogsPage).toBe('function');
    expect(typeof registered.adminApp).toBe('function');
    expect(typeof registered.farmersPage).toBe('function');
    expect(typeof registered.farmerDetailPage).toBe('function');
  });

  it('resets authed=false and clears cached session when /v2/admin/overview returns 401', async () => {
    const fetchMock = vi.fn(async () => ({
      ok: false,
      status: 401,
      json: async () => ({ error: { message: 'unauthorized' } }),
    }));
    const { sandbox, store, getCookie } = loadAdminSandbox(fetchMock);
    store.admin_session = JSON.stringify({ authed: true, email: 'admin@example.com' });

    const app = sandbox.adminApp();
    app.authed = true;
    app.$watch = vi.fn();
    app.init();

    await new Promise((r) => setTimeout(r, 15));

    expect(app.authed).toBe(false);
    expect(store.admin_session).toBeUndefined();
    expect(getCookie()).toContain('expires=Thu, 01 Jan 1970');
  });

  it('removes deleted farmer and clears detailId on admin-farmer-deleted without duplicate listeners', async () => {
    const farmersPayload = {
      items: [
        { id: 'f1', name: 'Asha', phone: '+91111', district: 'Bellary', state: 'KA', preferred_language: 'kn' },
        { id: 'f2', name: 'Ravi', phone: '+91222', district: 'Raichur', state: 'KA', preferred_language: 'te' },
      ],
    };
    const fetchMock = vi.fn(async () => ({
      ok: true,
      status: 200,
      json: async () => farmersPayload,
    }));
    const { sandbox } = loadAdminSandbox(fetchMock);

    const page = sandbox.farmersPage();
    page.detailId = 'f1';
    page.load();
    page.load(); // calling load twice should not duplicate the listener

    await new Promise((r) => setTimeout(r, 15));
    expect(page.farmers.map((x) => x.id)).toEqual(['f1', 'f2']);

    sandbox.window.dispatchEvent(new sandbox.CustomEvent('admin-farmer-deleted', { detail: 'f1' }));
    expect(page.farmers.map((x) => x.id)).toEqual(['f2']);
    expect(page.detailId).toBeNull();
  });
});
