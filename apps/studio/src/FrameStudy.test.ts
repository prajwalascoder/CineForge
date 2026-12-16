import { expect, test } from "vitest";
import { frameStats } from "./FrameStudy";
test("locates bright halves of a local reference without inferring scene geometry", () => {
  const pixels = new Uint8ClampedArray([
    255, 255, 255, 255, 0, 0, 0, 255, 255, 255, 255, 255, 0, 0, 0, 255,
  ]);
  expect(frameStats(pixels, 2)).toEqual({
    palette: ["#f0f0f0", "#101010"],
    light: [255, 0, 128, 128],
  });
});
