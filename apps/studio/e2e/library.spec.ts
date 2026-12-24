import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

test("register a real packed world, direct, split, undo and save", async ({
  page,
}) => {
  const blender = process.env.BLENDER_BIN;
  test.skip(!blender, "Set BLENDER_BIN for the headless import test");
  test.setTimeout(90000);
  const dir = mkdtempSync(join(tmpdir(), "world-e2e-"));
  try {
    const file = join(dir, "Studio.blend");
    execFileSync(blender!, [
      "-b",
      "--factory-startup",
      "--disable-autoexec",
      "--python-exit-code",
      "1",
      "--python-expr",
      "import bpy, sys; bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])",
      "--",
      file,
    ]);
    await page.goto("/");
    const btn = (name: string) =>
      page.getByRole("button", { name, exact: true });
    await btn("Worlds").click();
    await page.locator(".libraryStudio input[type=file]").setInputFiles(file);
    await expect(page.getByText("0 / 239", { exact: true })).toBeVisible({
      timeout: 30000,
    });
    await page
      .getByLabel("Direct a world")
      .fill("Create a 60-second aerial shot");
    await btn("Direct shot").click();
    await expect(page.getByText("0 / 1439", { exact: true })).toBeVisible();
    await btn("Cloud GPU").click();
    await page.route("**/api/worlds/gpu/offers", (route) =>
      route.fulfill({
        json: {
          checked: new Date().toISOString(),
          unavailable: [],
          offers: [1, 2].map((n) => ({
            provider: "Vast.ai",
            model: "Card" + n,
            vendor: "Vendor",
            vram: 24,
            region: "US",
            hourly: n,
            link: "https://cloud.vast.ai/create/",
          })),
        },
      }),
    );
    await btn("Check prices").click();
    await page.getByLabel("Seconds per frame Vendor Card1").fill("10");
    await page.getByLabel("Seconds per frame Vendor Card2").fill("2");
    await page.getByLabel("Sort by").selectOption("Estimated total");
    await expect(page.locator(".gpuRow").first()).toContainText("Card2");
    await expect(page.locator(".gpuRow").first()).toContainText("$1.600 total");
    await page.route("**/api/worlds/gpu/check", (route) =>
      route.fulfill({ json: { host: "cineforge-gpu", device: "Fixture" } }),
    );
    await page.locator(".gpuRow").first().getByText("Use rate").click();
    await btn("Test connection").click();
    await expect(page.getByText("cineforge-gpu · Fixture")).toBeVisible();
    const upload = btn("Upload & render 1 frame");
    await expect(upload).toBeDisabled();
    await page.getByLabel(/I authorize sending/).check();
    await expect(upload).toBeEnabled();
    await page.getByLabel("Timeout (min)").fill("15");
    await expect(upload).toBeDisabled();
    await page.keyboard.press("Escape");
    await page.getByLabel("World playhead").press("ArrowRight");
    await btn("Split").click();
    await expect(page.locator(".wStrip button")).toHaveCount(2);
    await page.getByTitle("Undo world change").click();
    await expect(page.locator(".wStrip button")).toHaveCount(1);
    await btn("Save").click();
    await expect(page.getByText(/Saved · v/).first()).toBeVisible();
    await page.reload();
    await btn("Worlds").click();
    await page
      .getByRole("button", { name: /New world sequence/ })
      .first()
      .click();
    await expect(page.getByText("0 / 1439", { exact: true })).toBeVisible();
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("compare GPU offers without automatic checkout or scene uploads", async ({
  page,
}) => {
  let requests = 0;
  await page.route("**/api/worlds/gpu/offers", (route) => {
    requests++;
    return route.fulfill({
      json: {
        checked: "2026-01-01T12:00:00Z",
        unavailable: [],
        offers: [
          {
            provider: "Vast.ai",
            model: "Test 16",
            vendor: "Offer 42",
            vram: 16,
            region: "US",
            hourly: 0.12,
            link: "https://cloud.vast.ai/create/",
          },
          {
            provider: "Shadeform",
            model: "Test 24",
            vendor: "Lab",
            vram: 24,
            region: "NO",
            hourly: 0.5,
            link: "https://platform.shadeform.ai/",
          },
        ],
      },
    });
  });
  const btn = (name: string) => page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await btn("Worlds").click();
  await btn("Cloud GPU").click();
  await expect(page.getByRole("dialog", { name: "Cloud GPU" })).toBeVisible();
  expect(requests).toBe(0);
  await btn("Check prices").click();
  await expect(page.locator(".gpuRow")).toHaveCount(2);
  await page.getByLabel("Min VRAM (GB)").fill("20");
  await expect(page.locator(".gpuRow")).toHaveCount(1);
  await btn("Use rate").click();
  await expect(page.getByLabel("Actual USD/hour")).toHaveValue("0.5");
  await expect(
    page.getByRole("button", { name: /Upload & render/ }),
  ).toBeDisabled();
  await expect(
    page.getByRole("link", { name: "Open SheepIt" }),
  ).toHaveAttribute("href", "https://www.sheepit-renderfarm.com/");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog", { name: "Cloud GPU" })).toHaveCount(0);
  expect(requests).toBe(1);
});
