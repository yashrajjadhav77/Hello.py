/**
 * Jarvis's holographic look: a dense amber particle globe — wavy latitude and
 * longitude strands, a bright breathing core, two crossing orbit rings and a
 * halo. Everything moves: the globe turns, the strands ripple, the rings orbit.
 * `level` (0..1, the live voice loudness) swells it.
 * Drawn on the same 2D canvas as the neural orb; no WebGL, no dependency.
 */

const frac = (x: number): number => x - Math.floor(x);
/** A stable pseudo-random 0..1 from an index (same dot positions every frame). */
const rnd = (i: number): number => frac(Math.sin(i * 12.9898 + 78.233) * 43758.5453);

export function drawHolo(
  g: CanvasRenderingContext2D,
  t: number,
  level: number,
  _col: string,
  size: number,
): void {
  const cx = size / 2;
  const cy = size / 2;
  const R = size * 0.3;
  const swell = 1 + level * 0.06;
  const rr = R * swell;
  const u = size / 600; // dot size follows the canvas

  g.save();
  g.globalCompositeOperation = 'lighter';

  // halo behind everything
  const halo = g.createRadialGradient(cx, cy, rr * 0.1, cx, cy, rr * 1.6);
  halo.addColorStop(0, 'rgba(255,190,110,0.20)');
  halo.addColorStop(0.5, 'rgba(255,150,70,0.07)');
  halo.addColorStop(1, 'rgba(255,140,60,0)');
  g.fillStyle = halo;
  g.beginPath();
  g.arc(cx, cy, rr * 1.6, 0, Math.PI * 2);
  g.fill();

  const yaw = t * 0.28; // the globe turns
  const wob = t * 2.2; // the strands ripple
  const front = (z: number): number => 0.25 + 0.75 * (0.5 + 0.5 * (z / rr)); // depth fade
  const dot = (x: number, y: number, a: number, s: number, col: string): void => {
    g.globalAlpha = a;
    g.fillStyle = col;
    const w = s * u;
    g.fillRect(x - w / 2, y - w / 2, w, w);
  };
  const project = (x: number, y: number, z: number): [number, number, number] => {
    const p = 1 / (1 + (z / rr) * 0.28); // perspective: the back is smaller
    return [cx + x * p, cy + y * p, z];
  };

  // ---- latitude strands (rippling rings) ----
  const LAT = 22;
  const SEG = 90;
  for (let i = 1; i < LAT; i++) {
    const lat = (i / LAT) * Math.PI - Math.PI / 2;
    for (let j = 0; j < SEG; j++) {
      const lon = (j / SEG) * Math.PI * 2 + yaw;
      const rip = 1 + 0.055 * Math.sin(lon * 6 + wob + i * 1.7) + 0.025 * Math.sin(lon * 13 - wob * 0.7 + i);
      const x = rr * Math.cos(lat) * Math.sin(lon) * rip;
      const y = rr * Math.sin(lat) * rip;
      const z = rr * Math.cos(lat) * Math.cos(lon) * rip;
      const [px, py, pz] = project(x, y, z);
      dot(px, py, 0.8 * front(pz), 2.0, '#ffbe78');
    }
  }

  // ---- longitude strands (meridians) ----
  const LON = 26;
  const SEG2 = 44;
  for (let i = 0; i < LON; i++) {
    const lon0 = (i / LON) * Math.PI * 2 + yaw;
    for (let j = 1; j < SEG2; j++) {
      const lat = (j / SEG2) * Math.PI - Math.PI / 2;
      const rip = 1 + 0.05 * Math.sin(lat * 9 + wob * 1.3 + i * 2.3) + 0.02 * Math.sin(lat * 19 + wob);
      const x = rr * Math.cos(lat) * Math.sin(lon0) * rip;
      const y = rr * Math.sin(lat) * rip;
      const z = rr * Math.cos(lat) * Math.cos(lon0) * rip;
      const [px, py, pz] = project(x, y, z);
      dot(px, py, 0.75 * front(pz), 1.9, '#ffb46c');
    }
  }

  // ---- the bright core: a dense cloud that breathes ----
  const CORE = 1100;
  const pulse = 0.86 + 0.1 * Math.sin(t * 2.4) + level * 0.12;
  for (let i = 0; i < CORE; i++) {
    const a = rnd(i) * Math.PI * 2 + t * 0.25;
    const rad = Math.pow(rnd(i + 7), 0.55) * rr * 0.52 * pulse;
    const elev = Math.acos(2 * rnd(i + 13) - 1);
    const x = rad * Math.sin(elev) * Math.cos(a);
    const y = rad * Math.cos(elev) * 0.9;
    const z = rad * Math.sin(elev) * Math.sin(a);
    const [px, py, pz] = project(x, y, z);
    const hot = 1 - rad / (rr * 0.52 * pulse);
    dot(px, py, (0.4 + 0.6 * hot) * front(pz), 1.6 + hot * 2.2, hot > 0.55 ? '#ffe9c0' : '#ffc684');
  }

  // ---- two crossing orbit rings of particles ----
  const rings: [number, number, number][] = [
    [0.62, 1.35, 0.55],
    [-0.5, 0.38, 0.42],
  ];
  for (let k = 0; k < rings.length; k++) {
    const [tilt, ratio, speed] = rings[k];
    const a0 = t * speed;
    const N = 260;
    for (let i = 0; i < N; i++) {
      const a = (i / N) * Math.PI * 2 + a0;
      const ex = Math.cos(a) * rr * 1.12;
      const ey = Math.sin(a) * rr * ratio;
      const x = ex * Math.cos(tilt) - ey * Math.sin(tilt);
      const y = ex * Math.sin(tilt) + ey * Math.cos(tilt);
      const z = Math.sin(a) * rr * 0.25;
      const [px, py, pz] = project(x, y, z);
      dot(px, py, 0.8 * front(pz), 2.3, '#ffd79a');
    }
  }

  // a slow scanning arc across the globe
  const sweep = (t * 0.9) % (Math.PI * 2);
  g.globalAlpha = 0.5 + level * 0.3;
  g.strokeStyle = 'rgba(255,210,150,0.75)';
  g.lineWidth = 1.2;
  g.beginPath();
  g.ellipse(cx, cy, rr * 1.02, rr * 0.3, sweep, 0, Math.PI * 2);
  g.stroke();

  g.globalAlpha = 1;
  g.restore();
}
