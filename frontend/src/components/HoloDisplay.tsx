import { useEffect, useState } from 'react';

/**
 * The floating holographic screen: a tilted, glowing panel that shows any text —
 * Jarvis's reply (when the setting is on) or what you say to show. Scan lines, a
 * light beam, a soft base glow, a slight float and a flicker. Pure CSS, no WebGL.
 */

type Props = { lines: string[]; title?: string; onClose: () => void };

/** Break a reply into display lines: sentences, then wrapped at ~42 characters. */
export function holoLines(text: string, max = 6): string[] {
  const parts = text
    .replace(/\s+/g, ' ')
    .split(/(?<=[.!?])\s+/)
    .flatMap((s) => (s.length > 42 ? s.match(/.{1,42}(\s|$)/g) ?? [s] : [s]))
    .map((s) => s.trim())
    .filter(Boolean);
  return parts.slice(0, max);
}

export function HoloDisplay({ lines, title, onClose }: Props) {
  const [shown, setShown] = useState(0);
  useEffect(() => {
    setShown(0);
    const id = setInterval(() => setShown((n) => (n >= lines.length ? n : n + 1)), 170);
    return () => clearInterval(id);
  }, [lines]);
  return (
    <>
      <style>{CSS}</style>
      <div className="jv-holo-scrim" onClick={onClose} role="dialog" aria-label="Holographic display">
        <div className="jv-holo-stage" onClick={(e) => e.stopPropagation()}>
          <div className="jv-holo-beam" />
          <div className="jv-holo-panel">
            <header className="jv-holo-head">
              <span>{title ?? 'JARVIS // HOLO DISPLAY'}</span>
              <button className="jv-holo-x" onClick={onClose} aria-label="Close">
                ×
              </button>
            </header>
            <div className="jv-holo-lines">
              {lines.slice(0, shown).map((l, i) => (
                <p key={i}>{l}</p>
              ))}
              {shown < lines.length && <span className="jv-holo-caret" />}
            </div>
          </div>
          <div className="jv-holo-base" />
        </div>
      </div>
    </>
  );
}

const CSS = `
.jv-holo-scrim{position:fixed;inset:0;z-index:30;display:flex;align-items:center;justify-content:center;background:radial-gradient(ellipse at 50% 55%, rgba(255,150,70,.14), rgba(0,0,0,.74) 70%);animation:jv-holo-in .25s ease}
.jv-holo-stage{perspective:1100px;display:flex;flex-direction:column;align-items:center;transform-style:preserve-3d}
.jv-holo-panel{width:min(560px,86vw);padding:20px 24px 22px;border:1px solid rgba(255,190,120,.55);border-radius:10px;position:relative;overflow:hidden;
  background:linear-gradient(180deg, rgba(255,170,90,.16), rgba(255,120,40,.05) 60%, rgba(0,0,0,0));
  box-shadow:0 0 42px rgba(255,150,70,.28), inset 0 0 32px rgba(255,170,90,.12);
  transform:rotateX(12deg) rotateY(-4deg);transform-style:preserve-3d;color:#ffe3bd;font-family:"Cascadia Mono",Consolas,monospace;letter-spacing:.05em;
  animation:jv-holo-float 5s ease-in-out infinite, jv-holo-flicker 6s steps(1) infinite}
.jv-holo-panel::after{content:"";position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(0deg, rgba(255,220,180,.07) 0 1px, transparent 1px 3px);animation:jv-holo-scan 2.6s linear infinite}
.jv-holo-head{display:flex;justify-content:space-between;align-items:center;font-size:11px;letter-spacing:.22em;color:rgba(255,200,140,.8);border-bottom:1px solid rgba(255,190,120,.28);padding-bottom:8px;margin-bottom:12px}
.jv-holo-x{background:none;border:none;color:#ffcf9a;font-size:20px;line-height:1;cursor:pointer;padding:0 4px}
.jv-holo-lines{min-height:52px;font-size:15px;line-height:1.55}
.jv-holo-lines p{margin:0 0 4px;text-shadow:0 0 12px rgba(255,170,90,.55)}
.jv-holo-caret{display:inline-block;width:8px;height:15px;background:#ffcf9a;vertical-align:middle;animation:jv-holo-blink .8s steps(1) infinite}
.jv-holo-beam{width:2px;height:38px;background:linear-gradient(rgba(255,190,120,0), rgba(255,190,120,.85));filter:blur(1px);margin-bottom:-2px}
.jv-holo-base{width:190px;height:16px;border-radius:50%;margin-top:10px;background:radial-gradient(ellipse, rgba(255,170,90,.55), transparent 70%);filter:blur(3px)}
@keyframes jv-holo-float{0%,100%{transform:rotateX(12deg) rotateY(-4deg) translateY(0)}50%{transform:rotateX(10deg) rotateY(3deg) translateY(-8px)}}
@keyframes jv-holo-scan{from{background-position:0 0}to{background-position:0 6px}}
@keyframes jv-holo-flicker{0%,90%,100%{opacity:1}92%{opacity:.84}93%{opacity:1}95%{opacity:.9}}
@keyframes jv-holo-blink{0%,50%{opacity:1}51%,100%{opacity:0}}
@keyframes jv-holo-in{from{opacity:0}to{opacity:1}}
`;
