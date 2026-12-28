/**
 * Jarvis's holographic look: a wireframe globe over a grid floor, orbit rings,
 * HUD ticks and a scanning beam — drawn on the same 2D canvas as the neural orb.
 * `level` (0..1, the live voice loudness) swells the rings and brightens the glow.
 * ponytail: plain canvas 2D, no WebGL, no new dependency.
 */
export function drawHolo(
  g: CanvasRenderingContext2D,
  t: number,
  level: number,
  col: string,
  size: number,
): void {
  const cx = size / 2;
  const cy = size * 0.46;
  const R = size * 0.22;
  const hy = size * 0.78; // horizon of the grid floor
  g.save();
  g.lineWidth = 1;
  g.shadowColor = col;
  g.shadowBlur = 6 + level * 16;
  g.strokeStyle = col;

  // the grid floor, in perspective
  g.globalAlpha = 0.3;
  for (let i = -5; i <= 5; i++) {
    g.beginPath();
    g.moveTo(cx + i * size * 0.02, hy);
    g.lineTo(cx + i * size * 0.16, size);
    g.stroke();
  }
  for (let k = 0; k < 5; k++) {
    const y = hy + (size - hy) * Math.pow(k / 5, 1.8);
    g.beginPath();
    g.moveTo(0, y);
    g.lineTo(size, y);
    g.stroke();
  }

  // the wireframe globe: latitude rings and spinning meridians
  g.globalAlpha = 0.9;
  for (let i = -3; i <= 3; i++) {
    const lat = (i / 4) * (Math.PI / 2);
    const rr = Math.max(0.5, R * Math.cos(lat));
    const yy = cy + R * Math.sin(lat);
    g.beginPath();
    g.ellipse(cx, yy, rr, Math.max(0.5, rr * 0.28), 0, 0, Math.PI * 2);
    g.stroke();
  }
  const spin = t * 0.6;
  for (let j = 0; j < 8; j++) {
    const lon = spin + (j / 8) * Math.PI;
    const w = Math.max(0.5, Math.abs(Math.cos(lon)) * R);
    g.beginPath();
    g.ellipse(cx, cy, w, R, 0, 0, Math.PI * 2);
    g.stroke();
  }

  // two orbit rings, tilted and slowly breathing with the voice
  g.globalAlpha = 0.55;
  for (let k = 0; k < 2; k++) {
    const tilt = -0.5 + k * 0.9 + Math.sin(t * 0.7 + k) * 0.12;
    g.beginPath();
    g.ellipse(cx, cy, R * (1.35 + k * 0.22 + level * 0.12), R * 0.42, tilt, 0, Math.PI * 2);
    g.stroke();
  }

  // the scanning beam sweeping up and down through the globe
  const sweep = cy + Math.sin(t * 1.6) * R * 0.9;
  const grad = g.createLinearGradient(cx - R * 1.1, 0, cx + R * 1.1, 0);
  grad.addColorStop(0, 'transparent');
  grad.addColorStop(0.5, col);
  grad.addColorStop(1, 'transparent');
  g.globalAlpha = 0.5 + level * 0.4;
  g.strokeStyle = grad;
  g.lineWidth = 1.5;
  g.beginPath();
  g.moveTo(cx - R * 1.1, sweep);
  g.lineTo(cx + R * 1.1, sweep);
  g.stroke();

  // HUD ticks around the edge
  g.strokeStyle = col;
  g.globalAlpha = 0.5;
  g.lineWidth = 1;
  for (let a = 0; a < 48; a++) {
    const ang = (a / 48) * Math.PI * 2 + t * 0.08;
    const r1 = size * 0.4;
    const r2 = r1 + (a % 4 === 0 ? 10 : 5);
    g.beginPath();
    g.moveTo(cx + Math.cos(ang) * r1, cy + Math.sin(ang) * r1);
    g.lineTo(cx + Math.cos(ang) * r2, cy + Math.sin(ang) * r2);
    g.stroke();
  }
  g.restore();
}
