import { test, expect } from "vitest";
import { tc, locate, length, createScene, type Project, short } from "./model";
test("timecode carries on exact frame boundaries", () => {
  expect(tc(59 + 23 / 24)).toEqual("00:00:59:23");
  expect(tc(59.9999)).toEqual("00:01:00:00");
  expect(short(1800)).toEqual("30:00");
});
test("a cut selects the following scene", () => {
  const p = {
    settings: { fps: 24 },
    scenes: [
      createScene("title", null, "One"),
      createScene("title", null, "Two"),
    ],
  } as Project;
  expect(length(p)).toEqual(12);
  expect(locate(p, 5.9)).toBe(0);
  expect(locate(p, 6)).toBe(1);
});
