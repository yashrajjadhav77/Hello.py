/**
 * ORION's app lock: a PIN (4-6 digits) kept only as a salted SHA-256 hash on this device,
 * plus two privacy switches — hide ORION in the app switcher and block screenshots
 * (Android FLAG_SECURE), and lock again when you leave the app.
 */
import { invoke } from '@tauri-apps/api/core';

const KEY = 'orion.lock';

export type LockState = { salt: string; hash: string; hide: boolean; leave: boolean };

export function loadLock(): LockState | null {
  try {
    const s = JSON.parse(localStorage.getItem(KEY) || 'null') as LockState | null;
    if (s && typeof s.hash === 'string' && s.hash.length === 64 && typeof s.salt === 'string') {
      return { salt: s.salt, hash: s.hash, hide: !!s.hide, leave: !!s.leave };
    }
  } catch {
    /* private mode or bad JSON: no lock */
  }
  return null;
}

export const lockOn = (): boolean => !!loadLock();

export function saveLock(s: LockState | null): void {
  try {
    if (s) localStorage.setItem(KEY, JSON.stringify(s));
    else localStorage.removeItem(KEY);
  } catch {
    /* settings just don't persist */
  }
}

const hex = (buf: ArrayBuffer): string =>
  [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');

export async function hashPin(pin: string, salt: string): Promise<string> {
  const data = new TextEncoder().encode(`${salt}:${pin}`);
  return hex(await crypto.subtle.digest('SHA-256', data));
}

export async function setPin(pin: string): Promise<void> {
  const salt = hex(crypto.getRandomValues(new Uint8Array(8)).buffer as ArrayBuffer);
  const old = loadLock();
  saveLock({ salt, hash: await hashPin(pin, salt), hide: old?.hide ?? true, leave: old?.leave ?? true });
}

export async function checkPin(pin: string): Promise<boolean> {
  const s = loadLock();
  if (!s) return true;
  return (await hashPin(pin, s.salt)) === s.hash;
}

export function setLockOption(kind: 'hide' | 'leave', on: boolean): void {
  const s = loadLock();
  if (!s) return;
  saveLock({ ...s, [kind]: on });
  if (kind === 'hide') setScreenHide(on);
}

/** Android: FLAG_SECURE — no screenshots, and ORION is hidden in the app switcher. */
export function setScreenHide(on: boolean): void {
  void invoke('plugin:orionbrain|secure', { on }).catch(() => undefined);
}

/** Apply the saved "hide" choice (call on start). */
export function applyLockOnStart(): void {
  const s = loadLock();
  if (s?.hide) setScreenHide(true);
}
