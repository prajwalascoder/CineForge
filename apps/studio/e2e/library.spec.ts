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
