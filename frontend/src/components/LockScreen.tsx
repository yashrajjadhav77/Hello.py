import { useState, type FormEvent } from 'react';
import { checkPin } from '../lib/lock';

/** The PIN screen shown over ORION when the app lock is on. */
export function LockScreen({ onUnlock }: { onUnlock: () => void }) {
  const [pin, setPin] = useState('');
  const [bad, setBad] = useState(false);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (pin.length < 4 || busy) return;
    setBusy(true);
    const ok = await checkPin(pin);
    setBusy(false);
    if (ok) {
      setPin('');
      onUnlock();
    } else {
      setBad(true);
      setPin('');
    }
  };

  return (
    <div className="jv-lock" role="dialog" aria-label="ORION is locked">
      <style>{CSS}</style>
      <form className="jv-lock-box" onSubmit={submit}>
        <div className="jv-lock-mark">ORION</div>
        <p className="jv-lock-title">Enter your PIN</p>
        <input
          className="jv-lock-input"
          type="password"
          inputMode="numeric"
          autoFocus
          autoComplete="off"
          value={pin}
          onChange={(e) => {
            setPin(e.target.value.replace(/\D/g, '').slice(0, 6));
            setBad(false);
          }}
          placeholder="• • • •"
          aria-label="PIN"
        />
        {bad && <p className="jv-lock-bad">Wrong PIN. Try again.</p>}
        <button className="jv-lock-btn" type="submit" disabled={pin.length < 4 || busy}>
          Unlock
        </button>
      </form>
    </div>
  );
}

const CSS = `
.jv-lock{position:fixed;inset:0;z-index:60;display:flex;align-items:center;justify-content:center;background:radial-gradient(ellipse at 50% 40%, #1a0b07 0%, #070203 70%)}
.jv-lock-box{display:flex;flex-direction:column;align-items:center;gap:14px;width:min(340px,84vw);padding:28px 22px;border:1px solid var(--edge,#3a2318);border-radius:22px;background:#160a07}
.jv-lock-mark{font:700 26px/1 "Geist Variable",system-ui,sans-serif;letter-spacing:.22em;color:var(--acc,#ffb46a)}
.jv-lock-title{margin:0;font-size:15px;color:#e8d6c8}
.jv-lock-input{width:100%;box-sizing:border-box;padding:14px 16px;border-radius:14px;border:1px solid #3a2318;background:#0d0503;color:#ffe3bd;font-size:22px;letter-spacing:.4em;text-align:center;outline:none}
.jv-lock-input:focus{border-color:#ffb46a}
.jv-lock-bad{margin:0;font-size:13px;color:#ff7b6b}
.jv-lock-btn{width:100%;padding:14px;border:none;border-radius:14px;background:#ffb46a;color:#1a0b07;font-size:16px;font-weight:600;cursor:pointer}
.jv-lock-btn:disabled{opacity:.45;cursor:default}
`;
