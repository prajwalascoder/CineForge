import { expect, test } from "vitest";
import {
  applyDelivery,
  deliveryFor,
  previewDefaults,
  type Project,
  type Settings,
} from "./model";
import { rigReady } from "./Production";

test("production uses full detail and independent review previews", () => {
  const s = {
    profile: "Preview",
    backend: "EEVEE",
    samples: 3,
    viewport: true,
    lod: "proxy",
    fps: 12,
  } as Settings;
  const p = {
    scenes: [{ environment: { preset: "cave" } }],
    settings: s,
  } as Project;
  expect(deliveryFor(s)).toBe("preview");
  const strict = applyDelivery(p, s, "production");
  expect(strict).toMatchObject({
    delivery: "production",
    profile: "1080p",
    fps: 24,
    samples: 32,
    lod: "full",
    viewport: false,
    backend: "CPU",
    fidelity: "photorealistic",
  });
  expect(deliveryFor({ ...strict, delivery: "study" })).toBe("production");
  expect(previewDefaults({ ...p, settings: strict })).toMatchObject({
    samples: 3,
    fidelity: "illustrative",
    delivery: "preview",
  });
  expect(applyDelivery(p, strict, "study").fidelity).toBe("illustrative");
  expect(s.lod).toBe("proxy");
});

test("retargeting is unavailable on incompatible source and target rigs", () => {
  const rig = {
    bones: ["root"],
    skeleton: "humanoid",
    skin_audit: { status: "review" },
  };
  expect(rigReady(rig)).toBe(true);
  expect(rigReady({ ...rig, skin_audit: { status: "failed" } })).toBe(false);
  expect(rigReady({ ...rig, production_class: "rejected" })).toBe(false);
  expect(rigReady({ ...rig, skeleton: "bird" })).toBe(false);
  expect(rigReady({ ...rig, rig_issues: ["unweighted"] })).toBe(false);
});

test("motion sequence changes retire only unused sources", async () => {
  const { motionRequirements } = await import("./Production");
  const actor = {
    asset_id: "operator",
    id: "a",
    clip_id: "base",
    position: [0, 0, 0],
    animation: "static",
  };
  const action = {
    ...actor,
    motion: {
      category: "locomotion",
      layers: [
        {
          body: "upper" as const,
          clip_id: "hand",
          at: 0.5,
          duration: 0.8,
          fade: 0.1,
        },
      ],
    },
  };
  const keep = ["hdr", "operator", "base"];
  const withHand = motionRequirements(keep, [actor], [action]);
  expect(withHand).toEqual([...keep, "hand"]);
  expect(motionRequirements(withHand, [action], [actor])).toEqual(keep);
  expect(
    motionRequirements(withHand, [action, action], [actor, action]),
  ).toEqual(withHand);
});
