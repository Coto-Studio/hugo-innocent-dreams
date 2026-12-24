export const clamp = (v) => Math.min(Math.max(v, 0), 1);
export const ease = (v) => v * v * (3 - 2 * v);
export const progress = ([from, to], v) => clamp((v - from) / (to - from));

// **********************
// Timing: screens scrolled, then seconds
// **********************

export const SCENES = {
  titleLeaves: [0.03, 0.42],
  arrive: { room: [0.25, 0.98], shadow: [0.82, 1.76], ghost: [1.0, 1.72], man: [1.06, 1.72] },
  complete: 2.08,
  swirl: [2.1, 3.06],
  close: [2.16, 3.14],
};
export const ENTRANCE = { title: [0.2, 3.0], subtitle: [1.1, 3.9], arrow: [3.6, 4.5] };
export const TOUR = { picture: 9.2, pause: 0.8, page: 6.5 };

// **********************
// Composition, in scene pixels
// **********************

const SCENE = { width: 2560, height: 1904, top: 64, bottom: 1882, lift: 0.42 };
const TALL = {
  aspect: 0.5,
  span: 1504,
  center: 1552,
  rise: 460,
  ghost: { size: 0.8, x: -669, y: 40 },
  shadow: { size: 0.9, x: -3, y: 189 },
};
const WIDE = {
  aspect: 1.35,
  span: 2496,
  center: 1264,
  rise: 60,
  ghost: { size: 1, x: -1779, y: 67 },
  shadow: { size: 1, x: -54, y: 0 },
};
const UPRIGHT_GHOST = { size: 0.8, x: 402, y: 160 };
const FACE = { x: 1590, y: 850, width: 400, height: 580 };
const MEMORY = { start: 3.5, end: 0.3, onFace: 0.74 };

function blend(from, to, t) {
  if (typeof from === 'number') return from + (to - from) * t;
  return Object.fromEntries(Object.keys(from).map((key) => [key, blend(from[key], to[key], t)]));
}

export function compose(width, height) {
  const t = clamp((width / height - TALL.aspect) / (WIDE.aspect - TALL.aspect));
  const { span, center, rise, ghost, shadow } = blend(TALL, WIDE, t);
  const tall = SCENE.bottom - SCENE.top;
  const scale = Math.min(height / tall, width / span);
  const floor = height - (height - tall * scale) * SCENE.lift;
  return {
    width,
    scale,
    floor,
    rise,
    ghost: height > width ? UPRIGHT_GHOST : ghost,
    shadow,
    left: width / 2 - center * scale,
    top: floor - SCENE.bottom * scale,
  };
}

export function remember({ width, scale, floor, left, top }, closing) {
  const x = left + FACE.x * scale;
  const y = top + FACE.y * scale;
  const right = Math.min(left + SCENE.width * scale, width);
  const bottom = Math.min(top + SCENE.height * scale, floor);
  const narrowing = clamp(closing / MEMORY.onFace);
  const fading = clamp((closing - MEMORY.onFace) / (1 - MEMORY.onFace));
  const radius = (reach, face) =>
    (reach * MEMORY.start) ** (1 - narrowing) * (face * scale) ** narrowing * MEMORY.end ** fading;
  return [
    x,
    y,
    radius(Math.max(x - Math.max(left, 0), right - x), FACE.width),
    radius(Math.max(y - Math.max(top, 0), bottom - y), FACE.height),
  ];
}
