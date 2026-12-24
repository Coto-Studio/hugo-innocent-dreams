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

const GHOST = { left: 1872, right: 2285 };
const NOSE = 1821;
const BACK_OF_HEAD = 1014;

const ghostOn = (width, height) => {
  const { left, scale, ghost } = compose(width, height);
  const across = (x) => left + x * scale;
  const [from, to] = [GHOST.left, GHOST.right].map((x) => across(x * ghost.size + ghost.x));
  return { from, to, nose: across(NOSE), backOfHead: across(BACK_OF_HEAD) };
};

test.each([
  [320, 568],
  [390, 664],
  [390, 844],
  [768, 1024],
  [1024, 1366],
])("the ghost stands in front of the man on an upright %d by %d screen", (width, height) => {
  const { from, to, nose } = ghostOn(width, height);
  expect(from).toBeGreaterThan(nose);
  expect(to).toBeLessThan(width);
});

test.each([
  [1180, 820],
  [844, 390],
  [1920, 1080],
])("the ghost stands behind the man on a wide %d by %d screen", (width, height) => {
  const { from, to, backOfHead } = ghostOn(width, height);
  expect(from).toBeGreaterThan(0);
  expect(to).toBeLessThan(backOfHead);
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
