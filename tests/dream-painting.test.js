import { expect, test } from "bun:test";
import { unpack } from "../assets/js/dream/painting.js";

const SCENE = { width: 2560, height: 1904 };
const NUMBERS = 13;

const unzipped = async () => Bun.gunzipSync(await Bun.file("assets/dream/strokes.bin").bytes()).buffer;

test("unpacks every layer with its strokes inside the scene", async () => {
  const { strokes, layers } = unpack(await unzipped());
  expect(layers.map(({ name }) => name)).toEqual(["room", "shadow", "ghost", "man"]);
  const { first, count } = layers.at(-1);
  expect(strokes.length).toBe((first + count) * NUMBERS);

  for (let i = 0; i < strokes.length; i += NUMBERS) {
    const [x, y, , ...shares] = strokes.subarray(i, i + 11);
    expect(x >= 0 && x <= SCENE.width && y >= 0 && y <= SCENE.height).toBe(true);
    expect(shares.every((share) => Math.abs(share) <= 1)).toBe(true);
  }
});

test("refuses a strokes file that was cut short", async () => {
  const whole = await unzipped();
  expect(() => unpack(whole.slice(0, whole.byteLength - 100))).toThrow("incomplete");
});
