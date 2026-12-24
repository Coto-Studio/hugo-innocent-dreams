import { clamp, ease, TOUR } from './story.js';

const toPicture = (t) => 0.7 * t + 0.3 * ease(t);
const toPage = (t) => 1 - (1 - t ** 2.2) ** 1.2;

export function createTour({ stops, arrived }) {
  let frame = 0;

  function stop() {
    cancelAnimationFrame(frame);
  }

  function start() {
    stop();
    const from = scrollY;
    const { picture, page } = stops();
    const began = performance.now();
    const move = (now) => {
      const seconds = (now - began) / 1000;
      const first = toPicture(clamp(seconds / TOUR.picture));
      const second = toPage(clamp((seconds - TOUR.picture - TOUR.pause) / TOUR.page));
      scrollTo(0, from + (picture - from) * first + (page - picture) * second);
      if (second < 1) frame = requestAnimationFrame(move);
      else arrived();
    };
    frame = requestAnimationFrame(move);
  }

  for (const type of ['wheel', 'touchstart', 'keydown', 'pointerdown']) addEventListener(type, stop, { passive: true });
  return start;
}
