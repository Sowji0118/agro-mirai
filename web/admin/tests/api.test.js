import { describe, it, expect, beforeAll, beforeEach, vi } from 'vitest';
import { loadAdminJs } from './loadAdminJs.js';

beforeAll(() => { loadAdminJs(); });

function mockFetch(impl) {
  global.fetch = vi.fn(impl);
}

describe('api()', () => {
  beforeEach(() => { vi.restoreAllMocks(); });

  it('resolves with parsed JSON on a 200', async () => {
    mockFetch(async () => ({ ok: true, status: 200, json: async () => ({ items: [1, 2] }) }));
    const body = await global.api('/v2/admin/farmers');
    expect(body).toEqual({ items: [1, 2] });
  });

  it('passes same-origin credentials and no-store cache by default', async () => {
    mockFetch(async (url, opts) => {
      expect(opts.credentials).toBe('same-origin');
      expect(opts.cache).toBe('no-store');
      return { ok: true, status: 200, json: async () => ({}) };
    });
    await global.api('/v2/admin/farmers');
    expect(global.fetch).toHaveBeenCalledOnce();
  });

  it('merges caller-supplied opts over the defaults', async () => {
    mockFetch(async (url, opts) => {
      expect(opts.method).toBe('DELETE');
      return { ok: true, status: 200, json: async () => ({}) };
    });
    await global.api('/v2/admin/farmers/1', { method: 'DELETE' });
  });

  it('resolves null on a 204 without trying to parse a body', async () => {
    mockFetch(async () => ({ ok: true, status: 204, json: async () => { throw new Error('should not be called'); } }));
    const body = await global.api('/v2/admin/farmers/1', { method: 'DELETE' });
    expect(body).toBeNull();
  });

  it('throws a 401-coded error on an unauthorized response, without reading the body', async () => {
    mockFetch(async () => ({ ok: false, status: 401, json: async () => { throw new Error('should not be called'); } }));
    await expect(global.api('/v2/admin/farmers')).rejects.toMatchObject({ code: 401, message: 'unauthorized' });
  });

  it('throws with the server error message on a non-401, non-ok response', async () => {
    mockFetch(async () => ({
      ok: false, status: 404,
      json: async () => ({ error: { message: 'Farmer not found' } }),
    }));
    await expect(global.api('/v2/admin/farmers/x')).rejects.toThrow('Farmer not found');
  });

  it('falls back to "<path> → <status>" when the error body has no message', async () => {
    mockFetch(async () => ({ ok: false, status: 500, json: async () => { throw new Error('bad json'); } }));
    await expect(global.api('/v2/admin/farmers')).rejects.toThrow('/v2/admin/farmers → 500');
  });
});

describe('apiJSON()', () => {
  it('sends the body JSON-encoded with a Content-Type header, via the given method', async () => {
    mockFetch(async (url, opts) => {
      expect(url).toBe('/v2/admin/admins');
      expect(opts.method).toBe('POST');
      expect(opts.headers['Content-Type']).toBe('application/json');
      expect(JSON.parse(opts.body)).toEqual({ email: 'a@b.com' });
      return { ok: true, status: 201, json: async () => ({ id: '1' }) };
    });
    const body = await global.apiJSON('/v2/admin/admins', 'POST', { email: 'a@b.com' });
    expect(body).toEqual({ id: '1' });
  });
});

describe('retryAfterAuth()', () => {
  it('registers a one-shot admin-authed listener and returns true for a 401 error', () => {
    const addSpy = vi.spyOn(window, 'addEventListener');
    const err = Object.assign(new Error('unauthorized'), { code: 401 });
    const loadFn = vi.fn();
    const handled = global.retryAfterAuth(err, loadFn);
    expect(handled).toBe(true);
    expect(addSpy).toHaveBeenCalledWith('admin-authed', loadFn, { once: true });
  });

  it('returns false and registers nothing for a non-401 error', () => {
    const addSpy = vi.spyOn(window, 'addEventListener');
    addSpy.mockClear();
    const err = Object.assign(new Error('server error'), { code: 500 });
    const handled = global.retryAfterAuth(err, vi.fn());
    expect(handled).toBe(false);
    expect(addSpy).not.toHaveBeenCalledWith('admin-authed', expect.anything(), expect.anything());
  });
});
