import { expect, test } from "bun:test";
import { unpack } from "../assets/js/dream/painting.js";

const SCENE = { width: 2560, height: 1904 };
const SOFT_EDGE = 20;

const unzipped = async () => Bun.gunzipSync(await Bun.file("assets/dream/strokes.bin").bytes()).buffer;

test("unpacks every layer with its strokes inside the scene", async () => {
  const { bytes, layers } = unpack(await unzipped());
  expect(layers.map(({ name }) => name)).toEqual(["room", "shadow", "ghost", "man"]);
  const { first, count } = layers.at(-1);
  expect(bytes.length).toBe((first + count) * 16);

  const places = new Uint16Array(bytes.buffer);
  for (let i = 0; i < first + count; i++) {
    expect(places[i * 8] / 2).toBeLessThanOrEqual(SCENE.width);
    expect(places[i * 8 + 1] / 2).toBeLessThanOrEqual(SCENE.height + SOFT_EDGE);
  }
});

test("refuses a strokes file that was cut short", async () => {
  const whole = await unzipped();
  expect(() => unpack(whole.slice(0, whole.byteLength - 100))).toThrow("incomplete");
});
