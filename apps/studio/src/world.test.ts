import { test, expect } from "vitest";
import { revise, type WorldRequest } from "./World";
import { distance } from "./ModelReferences";

test("pixel calibration uses the original image aspect ratio", () => {
  expect(distance([0, 0], [0.5, 0.5], 800, 600)).toBe(500);
  expect(distance([0.75, 0.25], [0.5, 0.25], 800, 600)).toBe(200);
});
test("a library replacement keeps the transform and drops procedural overrides", () => {
  const input: WorldRequest = {
    seed: 3,
    edits: {
      bench1: {
        position: [1, 2, 0],
        material: "stone",
        dimensions: [1, 2, 3],
        color: "#ffffff",
        references: ["survey"],
      },
      tower2: { yaw: 20 },
    },
  };
  const replacement = revise(input, "bench1", { asset_id: "model" });
  expect(replacement.edits.bench1).toEqual({
    asset_id: "model",
    position: [1, 2, 0],
    references: ["survey"],
  });
  expect(input.edits?.bench1.material).toBe("stone");
  expect(revise(replacement, "bench1")).toEqual({
    seed: 3,
    edits: { tower2: { yaw: 20 } },
  });
});
