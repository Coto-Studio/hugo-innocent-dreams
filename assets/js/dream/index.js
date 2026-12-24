import { createPainting, unpack } from './painting.js';
import { createSmoke, createVeil } from './smoke.js';
import { clamp, compose, ease, ENTRANCE, progress, remember, SCENES } from './story.js';
import { createTour } from './tour.js';

const FADE_IN = 1.2;
const SETTLE = { scroll: 0.11, pointer: 0.22 };
const PAGE_RISE = 1.7;
const SHARPEST = 2;
const LOWEST_QUALITY = 0.5;
const MOST_PIXELS = 6e6;
const SLOW_FRAME = 0.045;
const LONGEST_STEP = 0.25;
const SLOW_FRAMES = 8;
const FONT_PATIENCE = 2500;

const dream = document.getElementById('dream');
const site = document.getElementById('wrapper');
const stage = dream.querySelector('.stage');
const canvas = dream.querySelector('canvas');
const words = dream.querySelector('.words');
const arrow = dream.querySelector('.arrow');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const gl = canvas.getContext('webgl2', {
  alpha: false,
  antialias: false,
  powerPreference: 'high-performance',
  failIfMajorPerformanceCaveat: true,
});

const listening = new AbortController();
const camera = { x: 0, y: 0, toX: 0, toY: 0 };
const scroll = { at: 0, to: 0 };
let strokes;
let paint;
let smoke;
let drawVeil;
let opened = 0;
let shown = 0;
let quality = 1;
let slowFrames = 0;
let request = 0;
let last = 0;

// **********************
// Drawing
// **********************

function showWords(leaving, mist, smoky) {
  words.style.opacity = smoky || leaving === 1 ? 0 : 1 - mist[0];
  arrow.style.opacity = progress(ENTRANCE.arrow, opened) * (1 - clamp(leaving * 3));
  arrow.style.visibility = leaving > 0.4 ? 'hidden' : 'visible';
}

function draw() {
  const calm = reducedMotion.matches;
  const density = canvas.width / stage.clientWidth;
  const leaving = progress(SCENES.titleLeaves, scroll.at);
  const closing = progress(SCENES.close, scroll.at);
  const mist = [ENTRANCE.title, ENTRANCE.subtitle].map((span) => Math.max(1 - ease(progress(span, opened)), leaving));
  const smoky = !calm && Math.max(...mist) > 0;
  const scene = compose(stage.clientWidth, stage.clientHeight);
  showWords(leaving, mist, smoky);
  stage.style.setProperty('--floor', `${scene.floor}px`);

  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clear(gl.COLOR_BUFFER_BIT);
  if (paint && closing < 1) {
    const memory = remember(scene, closing).map((v) => v * density);
    const frame = [scene.left, scene.top, scene.scale].map((v) => v * density);
    paint({ scroll: scroll.at, shown, scene, frame, memory, camera, calm });
    drawVeil({ frame, memory, closing, density, calm });
  }
  if (smoky && leaving < 1) smoke.draw({ mist, clock: opened + scroll.at * 6, density });
}

function dropQualityWhenSlow(seconds) {
  slowFrames = seconds > SLOW_FRAME ? slowFrames + 1 : 0;
  if (slowFrames < SLOW_FRAMES || quality <= LOWEST_QUALITY) return;
  quality *= 0.75;
  slowFrames = 0;
  resize();
}

function step(now) {
  const seconds = Math.min((now - last) / 1000, LONGEST_STEP);
  last = now;
  opened = Math.min(opened + seconds, ENTRANCE.arrow[1]);
  if (paint) shown = clamp(shown + seconds / FADE_IN);
  scroll.at += (scroll.to - scroll.at) * (reducedMotion.matches ? 1 : 1 - Math.exp(-seconds / SETTLE.scroll));
  if (Math.abs(scroll.to - scroll.at) < 0.0005) scroll.at = scroll.to;
  const follow = 1 - Math.exp(-seconds / SETTLE.pointer);
  camera.x += (camera.toX - camera.x) * follow;
  camera.y += (camera.toY - camera.y) * follow;
  dropQualityWhenSlow(seconds);
  draw();

  const entering = opened < ENTRANCE.arrow[1] || (paint && shown < 1);
  const looking = Math.abs(camera.toX - camera.x) + Math.abs(camera.toY - camera.y) > 0.002;
  request = entering || looking || scroll.at !== scroll.to ? requestAnimationFrame(step) : 0;
}

function wake() {
  if (request || !smoke) return;
  last = performance.now();
  request = requestAnimationFrame(step);
}

// **********************
// Following the reader
// **********************

function follow() {
  const risen = clamp(1 - site.getBoundingClientRect().top / stage.clientHeight);
  site.style.setProperty('--late', reducedMotion.matches ? 0 : risen - risen ** PAGE_RISE);
  scroll.to = Math.min(-dream.getBoundingClientRect().top / stage.clientHeight, SCENES.close[1]);
  wake();
}

function look(x, y) {
  if (reducedMotion.matches) return;
  camera.toX = x;
  camera.toY = y;
  wake();
}

function resize() {
  const { clientWidth: width, clientHeight: height } = stage;
  const density = Math.min(Math.max(devicePixelRatio, 1.5), SHARPEST, Math.sqrt(MOST_PIXELS / (width * height))) * quality;
  canvas.width = Math.round(width * density);
  canvas.height = Math.round(height * density);
  smoke?.write();
  follow();
}

const startTour = createTour({
  stops: () => ({
    picture: dream.offsetTop + SCENES.complete * stage.clientHeight,
    page: site.getBoundingClientRect().top + scrollY,
  }),
  arrived: () => site.focus({ preventScroll: true }),
});

// **********************
// Starting
// **********************

function prepare() {
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  smoke = createSmoke(gl, words, stage);
  drawVeil = createVeil(gl);
  if (strokes) paint = createPainting(gl, strokes);
  resize();
}

async function loadStrokes() {
  const response = await fetch(canvas.dataset.strokes);
  if (!response.ok) throw new Error(`The strokes file answered ${response.status}`);
  const unzipped = response.body.pipeThrough(new DecompressionStream('gzip'));
  return unpack(await new Response(unzipped).arrayBuffer());
}

function loadFonts() {
  const lines = [...words.children].map((line) => document.fonts.load(getComputedStyle(line).font, line.textContent));
  const patience = new Promise((resolve) => setTimeout(resolve, FONT_PATIENCE));
  return Promise.race([Promise.allSettled(lines), patience]);
}

function listen() {
  const { signal } = listening;
  const observer = new ResizeObserver(resize);
  observer.observe(stage);
  signal.addEventListener('abort', () => observer.disconnect());
  addEventListener('scroll', follow, { passive: true, signal });
  addEventListener(
    'pointermove',
    ({ pointerType, clientX, clientY }) => {
      if (pointerType !== 'touch') look((clientX / innerWidth) * 2 - 1, (clientY / innerHeight) * 2 - 1);
    },
    { signal },
  );
  document.documentElement.addEventListener('pointerleave', () => look(0, 0), { signal });
  document.fonts.addEventListener('loadingdone', resize, { signal });
  canvas.addEventListener('webglcontextlost', (event) => event.preventDefault(), { signal });
  canvas.addEventListener('webglcontextrestored', prepare, { signal });
  arrow.addEventListener(
    'click',
    (event) => {
      if (reducedMotion.matches) return;
      event.preventDefault();
      startTour();
    },
    { signal },
  );
}

async function start() {
  const loading = loadStrokes();
  loading.catch(() => {});
  await loadFonts();
  prepare();
  listen();
  strokes = await loading;
  paint = createPainting(gl, strokes);
  wake();
}

function stayStill() {
  listening.abort();
  cancelAnimationFrame(request);
  dream.classList.remove('is-awake');
  for (const element of [words, arrow]) element.removeAttribute('style');
}

if (gl && 'DecompressionStream' in window) {
  start().catch((error) => {
    console.error(error);
    stayStill();
  });
} else {
  stayStill();
}
