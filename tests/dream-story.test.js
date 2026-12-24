import { expect, test } from "bun:test";
import { compose, progress, remember, SCENES } from "../assets/js/dream/story.js";

test("measures progress through a scene, and stops at both ends", () => {
  expect([0, 2, 3, 4, 9].map((at) => progress([2, 4], at))).toEqual([0, 0, 0.5, 1, 1]);
});

test("the room stands empty before anyone arrives, and everyone is there before it swirls", () => {
  const { room, ...figures } = SCENES.arrive;
  for (const [starts, ends] of Object.values(figures)) {
    expect(starts).toBeGreaterThan(0.8);
    expect(ends).toBeLessThan(SCENES.complete);
  }
  expect(room[0]).toBeLessThan(SCENES.titleLeaves[1]);
  expect(SCENES.complete).toBeLessThan(SCENES.swirl[0]);
});

test.each([
  [1920, 1080],
  [1180, 820],
  [820, 1180],
  [844, 390],
  [390, 844],
  [320, 568],
])("the memory closes in on a face that is on a %d by %d screen", (width, height) => {
  const scene = compose(width, height);
  const [x, y, reachX, reachY] = remember(scene, 1);
  expect(x - reachX).toBeGreaterThan(0);
  expect(x + reachX).toBeLessThan(width);
  expect(y - reachY).toBeGreaterThan(0);
  expect(y + reachY).toBeLessThan(height);
  expect(remember(scene, 0)[2]).toBeGreaterThan(width / 2);
});
