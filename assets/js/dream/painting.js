import { clamp, progress, SCENES } from './story.js';
import fragment from './shaders/stroke.frag.glsl';
import vertex from './shaders/stroke.vert.glsl';
import { link } from './webgl.js';

const LAYERS = [
  { name: 'room', ink: 'paint', order: [0.5, 0.3, 0.2], from: [1440, 420], reach: [1900, 1700], drift: 170, swirls: true },
  { name: 'shadow', ink: 'shade', order: [1.9, 0.06, 0.1], from: [1900, 1700], reach: [700, 9000], drift: 110, swirls: true },
  { name: 'ghost', ink: 'chalk', order: [0.05, 0.12, 0.4], from: [2100, 1640], reach: [9000, 1150], drift: 300, swirls: true },
  { name: 'man', ink: 'paint', order: [0.74, 0.12, 0.14], from: [1660, 780], reach: [1100, 1100], drift: 80, inward: true },
];
const WHIRLS = [
  [440, 313, 360, -6.5],
  [680, 780, 260, 5.5],
  [330, 1340, 360, -5.5],
  [2500, 580, 330, 6],
  [1368, 148, 300, 5],
  [2040, 390, 330, -5.5],
  [2020, 1200, 400, 5],
  [1250, 1450, 480, -4.5],
  [1180, 660, 320, -5],
  [1600, 850, 1100, 1.5],
];
const PLANES = 12;
const NUMBERS = 13;
const LEVELS = { size: 63, angle: 180, half: 63, bend: 20, tone: 95, tint: 63, depth: 127 };
const LEAN = { red: 1.06, blue: 0.91 };
const SCENE_WIDTH = 2560;
const BAND = 64;
const MAP = { cell: 64, across: 41, down: 30 };
const GOLDEN = 0.618034;
const PARALLAX = [46, 24];
const DOLLY = { from: 0.2, to: -0.12 };
const GRAIN_SIZE = 256;
const GRAIN_UNIT = 1;
const AT_REST = { size: 1, x: 0, y: 0 };

const signed = (byte) => (byte << 24) >> 24;

function stepOf(size) {
  const radius = 0.9 * (80 / 0.9) ** (size / LEVELS.size);
  return 2 ** Math.min(Math.max(Math.round(Math.log2(radius / 16)), -1), 3);
}

function placeOf(spot, size) {
  const step = stepOf(size);
  const columns = SCENE_WIDTH / step + 1;
  const run = Math.floor(spot / BAND);
  return [(run % columns) * step, (Math.floor(run / columns) * BAND + (spot % BAND)) * step];
}

function turnOf({ order, from, reach, inward }, [x, y], radius, luck) {
  const distance = Math.min(Math.hypot((x - from[0]) / reach[0], (y - from[1]) / reach[1]), 1);
  const spread = inward ? 1 - 0.85 * radius : 1;
  return order[0] * (1 - radius) + spread * (order[1] * (inward ? 1 - distance : distance) + order[2] * luck);
}

function inkOf(ink, red, green, blue) {
  if (ink === 'paint') return [red, green, blue, 1];
  return ink === 'chalk' ? [green, green, green, green] : [0, 0, 0, green];
}

export function unpack(buffer) {
  const counts = new Uint32Array(buffer, 0, LAYERS.length);
  const total = counts.reduce((sum, count) => sum + count, 0);
  const mapSize = MAP.across * MAP.down;
  const maps = new Uint8Array(buffer, counts.byteLength, mapSize * LAYERS.length);
  const planes = new Uint8Array(buffer, counts.byteLength + maps.length);
  if (planes.length !== total * PLANES) throw new Error('The strokes file is incomplete');

  const strokes = new Float32Array(total * NUMBERS);
  const layers = [];
  let i = 0;
  for (const [index, layer] of LAYERS.entries()) {
    layers.push({ ...layer, first: i, count: counts[index] });
    let last = -1;
    let spot = 0;
    for (const end = i + counts[index]; i < end; i++) {
      const [size, near, far, farther, farthest, angle, half, bend, tone, red, blue, nearer] = Array.from(
        { length: PLANES },
        (_, plane) => planes[plane * total + i],
      );
      spot = (size === last ? spot : 0) + (near | (far << 8) | (farther << 16) | (farthest << 24));
      last = size;
      const place = placeOf(spot, size);
      const [column, row] = place.map((v) => Math.floor(v / MAP.cell));
      const depth = (maps[index * mapSize + row * MAP.across + column] + nearer) & 255;
      const radius = size / LEVELS.size;
      const luck = (i * GOLDEN) % 1;
      const green = tone / LEVELS.tone;
      const warm = clamp(green * LEAN.red + signed(red) / LEVELS.tint);
      const cool = clamp(green * LEAN.blue + signed(blue) / LEVELS.tint);
      strokes.set(
        [
          ...place,
          (angle * Math.PI) / LEVELS.angle,
          half / LEVELS.half,
          signed(bend) / LEVELS.bend,
          radius,
          ...inkOf(layer.ink, warm, green, cool),
          depth / LEVELS.depth,
          turnOf(layer, place, radius, luck),
          luck,
        ],
        i * NUMBERS,
      );
    }
  }
  return { strokes, layers };
}

function weaveGrain(gl) {
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  const specks = crypto.getRandomValues(new Uint8Array(GRAIN_SIZE ** 2));
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, GRAIN_SIZE, GRAIN_SIZE, 0, gl.RED, gl.UNSIGNED_BYTE, specks);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
}

export function createPainting(gl, { strokes, layers }) {
  const { program, at } = link(gl, vertex, fragment);
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, strokes, gl.STATIC_DRAW);
  gl.useProgram(program);
  gl.uniform4fv(at.whirls, WHIRLS.flat());
  gl.uniform1i(at.grain, GRAIN_UNIT);
  gl.activeTexture(gl.TEXTURE0 + GRAIN_UNIT);
  weaveGrain(gl);
  gl.activeTexture(gl.TEXTURE0);

  const size = strokes.BYTES_PER_ELEMENT;
  const hangings = layers.map(({ first }) => {
    const hanging = gl.createVertexArray();
    gl.bindVertexArray(hanging);
    const attribute = (name, parts, offset) => {
      const slot = gl.getAttribLocation(program, name);
      gl.enableVertexAttribArray(slot);
      gl.vertexAttribPointer(slot, parts, gl.FLOAT, false, NUMBERS * size, (first * NUMBERS + offset) * size);
      gl.vertexAttribDivisor(slot, 1);
    };
    attribute('place', 2, 0);
    attribute('form', 4, 2);
    attribute('ink', 4, 6);
    attribute('traits', 3, 10);
    return hanging;
  });

  return function paint({ scroll, shown, scene, frame, memory, camera, calm }) {
    gl.useProgram(program);
    gl.uniform2f(at.viewport, gl.drawingBufferWidth, gl.drawingBufferHeight);
    gl.uniform3fv(at.frame, frame);
    gl.uniform2f(at.camera, camera.x * PARALLAX[0], camera.y * PARALLAX[1]);
    gl.uniform1f(at.dolly, calm ? 0 : DOLLY.from + (DOLLY.to - DOLLY.from) * progress([0, SCENES.close[1]], scroll));
    gl.uniform4fv(at.memory, memory);
    for (const [index, { name, count, drift, swirls }] of layers.entries()) {
      const arrived = progress(SCENES.arrive[name], scroll) * shown;
      if (arrived === 0) continue;
      const { size, x, y } = scene[name] ?? AT_REST;
      gl.uniform1f(at.arrived, arrived);
      gl.uniform1f(at.drift, calm ? 0 : drift);
      gl.uniform1f(at.wind, calm || !swirls ? 0 : progress(SCENES.swirl, scroll) ** 1.3);
      gl.uniform1f(at.frayed, name === 'room' ? scene.rise : 0);
      gl.uniform3f(at.spot, x, y, size);
      gl.bindVertexArray(hangings[index]);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count);
    }
  };
}
