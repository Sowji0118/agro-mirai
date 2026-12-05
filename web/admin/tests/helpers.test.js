import { describe, it, expect, beforeAll } from 'vitest';
import { loadAdminJs } from './loadAdminJs.js';

beforeAll(() => { loadAdminJs(); });

describe('esc()', () => {
  it('escapes all five HTML-significant characters', () => {
    expect(global.esc('<script>&"\'')).toBe('&lt;script&gt;&amp;&quot;&#39;');
  });
  it('passes plain text through unchanged', () => {
    expect(global.esc('hello world')).toBe('hello world');
  });
  it('treats null as empty string', () => {
    expect(global.esc(null)).toBe('');
  });
  it('treats undefined as empty string', () => {
    expect(global.esc(undefined)).toBe('');
  });
  it('stringifies non-string input', () => {
    expect(global.esc(42)).toBe('42');
  });
});

describe('fmtDt()', () => {
  it('converts ISO timestamp to "YYYY-MM-DD HH:MM"', () => {
    expect(global.fmtDt('2026-03-05T14:30:00Z')).toBe('2026-03-05 14:30');
  });
  it('returns an em dash for falsy input', () => {
    expect(global.fmtDt('')).toBe('—');
    expect(global.fmtDt(null)).toBe('—');
    expect(global.fmtDt(undefined)).toBe('—');
  });
});

describe('langName()', () => {
  it('maps known language codes', () => {
    expect(global.langName('en')).toBe('English');
    expect(global.langName('kn')).toBe('Kannada');
    expect(global.langName('te')).toBe('Telugu');
    expect(global.langName('hi')).toBe('Hindi');
  });
  it('falls back to the raw code for unknown languages', () => {
    expect(global.langName('fr')).toBe('fr');
  });
  it('falls back to "unknown" for falsy input', () => {
    expect(global.langName('')).toBe('unknown');
    expect(global.langName(null)).toBe('unknown');
  });
});
