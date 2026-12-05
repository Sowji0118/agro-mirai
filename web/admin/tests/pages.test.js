import { describe, it, expect, beforeAll, beforeEach, afterEach, vi } from 'vitest';
import { loadAdminJs } from './loadAdminJs.js';

beforeAll(() => { loadAdminJs(); });

function mockFetchSequence(responses) {
  let i = 0;
  global.fetch = vi.fn(async () => {
    const r = responses[Math.min(i, responses.length - 1)];
    i++;
    return { ok: true, status: 200, json: async () => r };
  });
}

function mockFetchOnce(response, opts = {}) {
  global.fetch = vi.fn(async () => ({
    ok: opts.ok !== false, status: opts.status || 200, json: async () => response,
  }));
}

// lookup()/_poll() are fire-and-forget by design (Alpine never awaits
// them) -- they don't return their internal promise chain, so a test
// can't just `await page.lookup()`. This flushes the microtask queue
// enough times for `api()`'s own .then()/.catch() chain to settle.
async function flushMicrotasks() {
  // A macrotask boundary (not just a handful of microtask resolves)
  // reliably drains promise chains of any depth -- needed here since
  // api()'s own .then()/.catch() plus a page's nested self.load() can
  // stack several hops deeper than a fixed microtask count covers.
  await new Promise((resolve) => setTimeout(resolve, 0));
}

// ── adminApp ─────────────────────────────────────────────────────────────────

describe('adminApp()', () => {
  it('ships exactly the 8 documented nav items, Live Logs included', () => {
    const app = global.adminApp();
    const views = app.navItems.map(i => i.view);
    expect(views).toEqual(['overview', 'farmers', 'fields', 'bugs', 'audit', 'otps', 'logs', 'admins']);
  });

  it('every nav item has a non-empty label and hash', () => {
    const app = global.adminApp();
    app.navItems.forEach(item => {
      expect(item.label.length).toBeGreaterThan(0);
      expect(typeof item.hash).toBe('string');
    });
  });

  describe('_routeFromHash()', () => {
    it.each([
      ['', 'overview'],
      ['farmers', 'farmers'],
      ['fields', 'fields'],
      ['bugs', 'bugs'],
      ['audit', 'audit'],
      ['otps', 'otps'],
      ['logs', 'logs'],
      ['admins', 'admins'],
      ['something-unknown', 'overview'],
    ])('maps hash %j to view %j', (hash, expected) => {
      const app = global.adminApp();
      global.location.hash = hash ? '#/' + hash : '';
      app._routeFromHash();
      expect(app.view).toBe(expected);
    });

    it('resets unreadBugs to 0 when routing into the bugs tab', () => {
      const app = global.adminApp();
      app.unreadBugs = 5;
      global.location.hash = '#/bugs';
      app._routeFromHash();
      expect(app.unreadBugs).toBe(0);
    });

    it('leaves unreadBugs untouched when routing elsewhere', () => {
      const app = global.adminApp();
      app.unreadBugs = 5;
      global.location.hash = '#/farmers';
      app._routeFromHash();
      expect(app.unreadBugs).toBe(5);
    });
  });

  describe('navigate()', () => {
    it('sets view directly', () => {
      const app = global.adminApp();
      app.navigate('logs');
      expect(app.view).toBe('logs');
    });

    it('resets unreadBugs when navigating to bugs', () => {
      const app = global.adminApp();
      app.unreadBugs = 3;
      app.navigate('bugs');
      expect(app.unreadBugs).toBe(0);
    });
  });

  describe('showToast()', () => {
    beforeEach(() => vi.useFakeTimers());
    afterEach(() => vi.useRealTimers());

    it('shows the message with the given type', () => {
      const app = global.adminApp();
      app.showToast('Saved', 'success');
      expect(app.toast).toMatchObject({ show: true, msg: 'Saved', type: 'success' });
    });

    it('defaults to type "info" when none given', () => {
      const app = global.adminApp();
      app.showToast('Hi');
      expect(app.toast.type).toBe('info');
    });

    it('auto-hides after 4 seconds', () => {
      const app = global.adminApp();
      app.showToast('Saved', 'success');
      expect(app.toast.show).toBe(true);
      vi.advanceTimersByTime(4000);
      expect(app.toast.show).toBe(false);
    });

    it('replacing the toast clears the previous auto-hide timer', () => {
      const app = global.adminApp();
      app.showToast('First');
      vi.advanceTimersByTime(3000);
      app.showToast('Second');
      vi.advanceTimersByTime(3000);
      // only 3s have passed since "Second" -- still showing
      expect(app.toast.show).toBe(true);
      expect(app.toast.msg).toBe('Second');
    });
  });
});

// ── bugReportsPage ───────────────────────────────────────────────────────────

describe('bugReportsPage().statusClass()', () => {
  it.each([
    ['open', 'bg-red-50 text-red-700'],
    ['triaged', 'bg-amber-50 text-amber-700'],
    ['in_progress', 'bg-blue-50 text-blue-700'],
    ['resolved', 'bg-green-50 text-green-700'],
    ['unknown-status', ''],
    [undefined, ''],
  ])('maps %j to %j', (status, expected) => {
    expect(global.bugReportsPage().statusClass(status)).toBe(expected);
  });
});

// ── otpLookupPage ────────────────────────────────────────────────────────────

describe('otpLookupPage()', () => {
  describe('ageLabel()', () => {
    it.each([
      [null, ''],
      [0, '0s ago'],
      [45, '45s ago'],
      [60, '1m 0s ago'],
      [125, '2m 5s ago'],
    ])('formats %j as %j', (seconds, expected) => {
      expect(global.otpLookupPage().ageLabel(seconds)).toBe(expected);
    });
  });

  describe('lookup()', () => {
    it('does nothing for a blank phone', async () => {
      global.fetch = vi.fn();
      const page = global.otpLookupPage();
      page.lookup();
      await flushMicrotasks();
      expect(global.fetch).not.toHaveBeenCalled();
    });

    it('populates result on success', async () => {
      mockFetchOnce({ phone: '+919000000001', otp: '123456', seconds_old: 10 });
      const page = global.otpLookupPage();
      page.phone = '+919000000001';
      page.lookup();
      await flushMicrotasks();
      expect(page.result).toEqual({ phone: '+919000000001', otp: '123456', seconds_old: 10 });
      expect(page.busy).toBe(false);
      expect(page.notFound).toBe(false);
    });

    it('sets notFound on a "not found" error message', async () => {
      mockFetchOnce({ error: { message: 'No recent OTP found for this number' } }, { ok: false, status: 404 });
      const page = global.otpLookupPage();
      page.phone = '+919000000002';
      page.lookup();
      await flushMicrotasks();
      expect(page.notFound).toBe(true);
      expect(page.result).toBeNull();
    });

    it('sets errorMsg on any other failure', async () => {
      mockFetchOnce({ error: { message: 'Bad phone number' } }, { ok: false, status: 400 });
      const page = global.otpLookupPage();
      page.phone = 'garbage';
      page.lookup();
      await flushMicrotasks();
      expect(page.errorMsg).toBe('Bad phone number');
      expect(page.notFound).toBe(false);
    });
  });
});

// ── auditLogPage ─────────────────────────────────────────────────────────────

describe('auditLogPage().prettyJson()', () => {
  it('pretty-prints valid JSON with 2-space indent', () => {
    const out = global.auditLogPage().prettyJson('{"a":1,"b":2}');
    expect(out).toBe('{\n  "a": 1,\n  "b": 2\n}');
  });

  it('returns the raw string unchanged on invalid JSON', () => {
    expect(global.auditLogPage().prettyJson('not json')).toBe('not json');
  });

  it('returns empty string for falsy input', () => {
    expect(global.auditLogPage().prettyJson('')).toBe('');
    expect(global.auditLogPage().prettyJson(null)).toBe('');
  });
});

// ── liveLogsPage ─────────────────────────────────────────────────────────────

function pageWithStubbedAlpineMagics() {
  const page = global.liveLogsPage();
  page.$nextTick = (fn) => fn();
  page.$refs = {};
  return page;
}

describe('liveLogsPage()', () => {
  describe('statusStyle()', () => {
    it.each([
      ['connecting', 'background:var(--line-soft);color:var(--ink-faint)'],
      ['connected', 'background:#dcfce7;color:#166534'],
      ['paused', 'background:#fef3c7;color:#92400e'],
      ['error', 'background:var(--danger-soft);color:var(--danger)'],
    ])('%j maps to its style string', (status, expected) => {
      const page = global.liveLogsPage();
      page._status = status;
      expect(page.statusStyle()).toBe(expected);
    });
  });

  describe('levelClass()', () => {
    it.each([
      ['Traceback (most recent call last):', 'log-level-error'],
      ['something raised an Exception', 'log-level-error'],
      ['ERROR: failed to connect', 'log-level-error'],
      ['WARNING: low disk space', 'log-level-warn'],
      ['INFO: request handled', 'log-level-info'],
      ['otp_issued phone=+91... otp=123456', 'log-level-info'],
      ['GET /health 200', ''],
      [undefined, ''],
    ])('classifies %j as %j', (message, expected) => {
      expect(global.liveLogsPage().levelClass(message)).toBe(expected);
    });
  });

  describe('toggle()', () => {
    it('flips paused and updates status/text', () => {
      const page = global.liveLogsPage();
      page.toggle();
      expect(page.paused).toBe(true);
      expect(page._status).toBe('paused');
      expect(page.statusText).toBe('Paused');
      page.toggle();
      expect(page.paused).toBe(false);
      expect(page._status).toBe('connected');
      expect(page.statusText).toBe('Live');
    });
  });

  describe('clearLines()', () => {
    it('empties the lines array', () => {
      const page = global.liveLogsPage();
      page.lines = [{ ts: 'x', message: 'y', level: '' }];
      page.clearLines();
      expect(page.lines).toEqual([]);
    });
  });

  describe('_poll()', () => {
    it('does nothing while paused', async () => {
      global.fetch = vi.fn();
      const page = pageWithStubbedAlpineMagics();
      page.paused = true;
      page._poll();
      await flushMicrotasks();
      expect(global.fetch).not.toHaveBeenCalled();
    });

    it('appends lines and advances the since-cursor on success', async () => {
      mockFetchOnce({
        ok: true, error: null,
        logs: [
          { timestamp: '2026-01-01T00:00:01Z', message: 'first' },
          { timestamp: '2026-01-01T00:00:02Z', message: 'ERROR second' },
        ],
      });
      const page = pageWithStubbedAlpineMagics();
      page._poll();
      await flushMicrotasks();
      expect(page.lines).toHaveLength(2);
      expect(page.lines[0]).toEqual({ ts: '2026-01-01 00:00:01', message: 'first', level: '' });
      expect(page.lines[1].level).toBe('log-level-error');
      expect(page._since).toBe('2026-01-01T00:00:02Z');
      expect(page._status).toBe('connected');
      expect(page.statusText).toBe('Live');
      expect(page.errorMsg).toBe('');
    });

    it('sends the since cursor on the next poll, url-encoded', async () => {
      const page = pageWithStubbedAlpineMagics();
      page._since = '2026-01-01T00:00:02Z';
      mockFetchOnce({ ok: true, error: null, logs: [] });
      page._poll();
      await flushMicrotasks();
      expect(global.fetch).toHaveBeenCalledWith(
        '/v2/admin/logs?since=2026-01-01T00%3A00%3A02Z',
        expect.anything(),
      );
    });

    it('sets error state without throwing when the backend reports ok:false', async () => {
      mockFetchOnce({ ok: false, error: 'Render API not configured', logs: [] });
      const page = pageWithStubbedAlpineMagics();
      page._poll();
      await flushMicrotasks();
      expect(page._status).toBe('error');
      expect(page.statusText).toBe('Error');
      expect(page.errorMsg).toBe('Render API not configured');
      expect(page.lines).toEqual([]);
    });

    it('sets a connection-failed state when the request itself rejects', async () => {
      global.fetch = vi.fn(async () => ({ ok: false, status: 500, json: async () => ({}) }));
      const page = pageWithStubbedAlpineMagics();
      page._poll();
      await flushMicrotasks();
      expect(page._status).toBe('error');
      expect(page.statusText).toBe('Connection failed');
    });
  });
});

// ── adminsPage ───────────────────────────────────────────────────────────────

describe('adminsPage()', () => {
  it('create() posts newAdmin, reloads the list, and closes the add form on success', async () => {
    let call = 0;
    global.fetch = vi.fn(async (url) => {
      call++;
      if (url === '/v2/admin/admins' && call === 1) {
        return { ok: true, status: 201, json: async () => ({ id: '1' }) };
      }
      return { ok: true, status: 200, json: async () => ({ items: [{ id: '1', email: 'a@b.com' }] }) };
    });
    const page = global.adminsPage();
    page.newAdmin = { name: 'A', email: 'a@b.com', password: 'longenough1' };
    page.showAdd = true;
    page.create();
      await flushMicrotasks();
    expect(page.showAdd).toBe(false);
    expect(page.newAdmin).toEqual({ name: '', email: '', password: '' });
    expect(page.busy).toBe(false);
    expect(page.admins).toEqual([{ id: '1', email: 'a@b.com' }]);
  });

  it('create() surfaces the server error and keeps the add form open on failure', async () => {
    mockFetchOnce({ error: { message: 'An account with this email already exists' } }, { ok: false, status: 409 });
    const page = global.adminsPage();
    page.newAdmin = { name: 'A', email: 'dup@b.com', password: 'longenough1' };
    page.showAdd = true;
    page.create();
      await flushMicrotasks();
    expect(page.showAdd).toBe(true);
    expect(page.error).toBe('An account with this email already exists');
    expect(page.busy).toBe(false);
  });
});
