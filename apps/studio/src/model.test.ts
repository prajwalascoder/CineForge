import { test, expect } from "vitest";
import {
  compatibleProject,
  tc,
  locate,
  length,
  createScene,
  type Project,
  short,
} from "./model";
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
test("mixing a title with a viewport scene switches to the full renderer", () => {
  const p = {
    settings: { fps: 24, viewport: true },
    scenes: [{ ...createScene("office", null, "Records"), film: {} }],
  } as Project;
  expect(compatibleProject(p)).toBe(p);
  const mixed = {
    ...p,
    scenes: [...p.scenes, createScene("title", null, "Act II")],
  };
  expect(compatibleProject(mixed).settings.viewport).toBe(false);
  expect(p.settings.viewport).toBe(true);
});
test("map plates can be mixed with the CPU stage", () => {
  const p = {
    settings: { viewport: true },
    scenes: [
      createScene("route", "land", "Voyage"),
      { ...createScene("vehicle", null, "Vessel"), cinematic: true, film: {} },
    ],
  } as Project;
  expect(compatibleProject(p).settings.viewport).toBe(true);
});
