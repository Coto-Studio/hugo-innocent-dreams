import { progress, SCENES } from './story.js';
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
const STRIDE = 16;
const LATEST_TURN = 2;
const GOLDEN = 0.618034;
const PARALLAX = [46, 24];
const DOLLY = { from: 0.2, to: -0.12 };
const AT_REST = { size: 1, x: 0, y: 0 };

const unzigzag = (v) => (v >>> 1) ^ -(v & 1);

function turnOf({ order, from, reach, inward }, x, y, radius, luck) {
  const distance = Math.min(Math.hypot((x - from[0]) / reach[0], (y - from[1]) / reach[1]), 1);
  const spread = inward ? 1 - 0.85 * radius : 1;
  return order[0] * (1 - radius) + spread * (order[1] * (inward ? 1 - distance : distance) + order[2] * luck);
}

function inkOf(ink, red, green, blue) {
  if (ink === 'paint') return [red, green, blue, 255];
  return ink === 'chalk' ? [green, green, green, green] : [0, 0, 0, green];
}

export function unpack(buffer) {
  const counts = new Uint32Array(buffer, 0, LAYERS.length);
  const total = counts.reduce((sum, count) => sum + count, 0);
  const planes = new Uint8Array(buffer, counts.byteLength);
  if (planes.length !== total * PLANES) throw new Error('The strokes file is incomplete');

  const at = (plane, i) => planes[plane * total + i];
  const level = (v) => ((v & 63) * 255) / 63;
  const places = new Uint16Array((total * STRIDE) / 2);
  const bytes = new Uint8Array(places.buffer);
  const layers = [];
  let i = 0;
  let x = 0;
  let y = 0;
  let depth = 0;
  for (const [index, layer] of LAYERS.entries()) {
    layers.push({ ...layer, first: i, count: counts[index] });
    for (const end = i + counts[index]; i < end; i++) {
      x += unzigzag(at(0, i) | (at(1, i) << 8));
      y += unzigzag(at(2, i) | (at(3, i) << 8));
      depth = (depth + at(11, i)) & 31;
      const luck = (i * GOLDEN) % 1;
      const turn = turnOf(layer, x / 2, y / 2, at(7, i) / 63, luck);
      const green = at(9, i);
      places.set([x, y], (i * STRIDE) / 2);
      bytes.set(
        [
          at(4, i) * 2,
          ...[5, 6, 7].map((plane) => level(at(plane, i))),
          ...inkOf(layer.ink, level(green + at(8, i)), level(green), level(green + at(10, i))),
          (depth * 255) / 31,
          Math.min(turn / LATEST_TURN, 1) * 255,
          luck * 255,
        ],
        i * STRIDE + 4,
      );
    }
  }
  return { bytes, layers };
}

export function createPainting(gl, { bytes, layers }) {
  const { program, at } = link(gl, vertex, fragment);
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.STATIC_DRAW);
  gl.useProgram(program);
  gl.uniform4fv(at.whirls, WHIRLS.flat());

  const hangings = layers.map(({ first }) => {
    const hanging = gl.createVertexArray();
    gl.bindVertexArray(hanging);
    const attribute = (name, parts, type, normalized, offset) => {
      const slot = gl.getAttribLocation(program, name);
      gl.enableVertexAttribArray(slot);
      gl.vertexAttribPointer(slot, parts, type, normalized, STRIDE, first * STRIDE + offset);
      gl.vertexAttribDivisor(slot, 1);
    };
    attribute('place', 2, gl.UNSIGNED_SHORT, false, 0);
    attribute('form', 4, gl.UNSIGNED_BYTE, true, 4);
    attribute('ink', 4, gl.UNSIGNED_BYTE, true, 8);
    attribute('traits', 3, gl.UNSIGNED_BYTE, true, 12);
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
