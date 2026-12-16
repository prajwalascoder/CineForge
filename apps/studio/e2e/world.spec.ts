import { test, expect, type Page } from "@playwright/test";

const button = (p: Page, name: string) =>
  p.getByRole("button", { name, exact: true });

async function start(page: Page, text: string) {
  await page.goto("/");
  await button(page, "New prompt").click();
  await page.getByLabel("Cinematic prompt").fill(text);
  await button(page, "Generate Storyboard").click();
  await expect(page.getByRole("region", { name: "World plan" })).toBeVisible();
}
async function inspect(page: Page, name: string) {
  const folder = process.env.CINEFORGE_UI_REVIEW;
  if (folder) await page.screenshot({ path: folder + "/" + name + ".png" });
  expect(
    await page
      .locator(".workspace")
      .evaluate((e) => e.scrollWidth - e.clientWidth),
  ).toBeLessThanOrEqual(1);
}

test("measure a reference and regenerate a single object without changing the saved project", async ({
  page,
}) => {
  await start(page, "A historical stone arcade.");
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const object = page.locator(".objectControls").first();
  await object.locator("summary").click();
  await inspect(page, "arcade");
  await object.getByRole("button", { name: "Model references" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByText("Upload reference images").click();
  await dialog.getByLabel("Reference images").setInputFiles({
    name: "survey.png",
    mimeType: "image/png",
    buffer: await page.screenshot(),
  });
  await dialog
    .getByLabel("Reference source")
    .fill("Synthetic calibration test");
  await dialog.getByLabel("Reference licence").fill("Local fixture");
  await dialog.getByRole("button", { name: "Import views" }).click();
  await dialog.getByLabel("Reference type").selectOption("diagram");
  await dialog.getByLabel("Orientation").selectOption("front");
  const image = dialog.getByAltText("Measure reference");
  await image.click({ position: { x: 10, y: 10 } });
  await image.click({ position: { x: 90, y: 10 } });
  await expect(dialog.getByLabel("Pixel span")).not.toHaveValue("");
  await dialog.getByLabel("Known length (m)").fill("1");
  await dialog.getByLabel("Subject").fill("Arcade");
  await dialog.getByLabel("Width (m)").fill("14");
  await dialog.getByLabel("Depth (m)").fill("5");
  await dialog.getByLabel("Height (m)").fill("6");
  await inspect(page, "calibration");
  await dialog.getByRole("button", { name: "Analyse and save" }).click();
  await expect(dialog.getByLabel("Reference results")).toContainText(
    "14 × 5 × 6 m",
  );
  await button(page, "Done").click();
  await object.getByLabel("Link reference").selectOption({ index: 1 });
  await object.getByLabel("Position X (m)").fill("-2");
  await object.getByLabel("Surface").selectOption("concrete");
  await expect(button(page, "Generate Preview")).toBeDisabled();
  await expect(button(page, "Build reusable model")).toBeDisabled();
  await button(page, "Regenerate world").click();
  await expect(button(page, "Generate Preview")).toBeEnabled();
  await page.reload();
  await object.locator("summary").click();
  await expect(object.getByLabel("Size X (m)")).toHaveValue("14");
  await expect(object.getByLabel("Position X (m)")).toHaveValue("-2");
  await expect(object.getByLabel("Surface")).toHaveValue("concrete");
  await expect(object).toContainText("Arcade");
  expect(errors).toEqual([]);
});

test("a narrow connected cave plan exposes route limits and Cycles", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await start(page, "A diver swims through a flooded cave.");
  await page.getByText("Region connections").click();
  await expect(page.getByRole("region", { name: "World plan" })).toContainText(
    "sump",
  );
  await expect(
    page.getByLabel("Preview quality").locator("option:checked"),
  ).toContainText("Cycles");
  await inspect(page, "cave-narrow");
  await page.getByLabel("Cave water (m)").fill("1.42");
  await expect(button(page, "Generate Preview")).toBeDisabled();
  await button(page, "Regenerate world").click();
  await expect(button(page, "Generate Preview")).toBeEnabled();
  await page.reload();
  await expect(page.getByLabel("Cave water (m)")).toHaveValue("1.42");
});

test("a footprint conflict keeps pending edits for correction", async ({
  page,
}) => {
  await start(page, "A modern tower beside a bridge.");
  const plan = page.getByRole("img", {
    name: "Proposed footprints from above",
  });
  await expect(plan.locator("rect")).toHaveCount(2);
  await plan.scrollIntoViewIfNeeded();
  await inspect(page, "district");
  const bridge = page.locator(".objectControls").nth(1);
  await bridge.locator("summary").click();
  await bridge.getByLabel("Position X (m)").fill("0");
  await button(page, "Regenerate world").click();
  await expect(page.getByRole("alert")).toContainText(/collision/i);
  await expect(button(page, "Generate Preview")).toBeDisabled();
  await bridge.getByLabel("Position X (m)").fill("30");
  await button(page, "Regenerate world").click();
  await expect(button(page, "Generate Preview")).toBeEnabled();
  await expect(page.getByRole("alert")).toHaveCount(0);
});

test("the model queue publishes an unapproved preview without video controls", async ({
  page,
}) => {
  test.setTimeout(120000);
  await start(page, "A timber bench.");
  const object = page.locator(".objectControls").first();
  await object.locator("summary").click();
  await button(page, "Build reusable model").click();
  const job = page.locator(".job").first();
  await expect(job).toContainText("complete", { timeout: 90000 });
  await expect(job.getByAltText(/Model preview/)).toBeVisible();
  await expect(job.getByRole("link", { name: "MP4" })).toHaveCount(0);
  await job.getByText(/Inspect model/).click();
  await expect(
    job.getByLabel("Approve at the selected detail tier"),
  ).not.toBeChecked();
  await job.getByText(/Generation record/).click();
  await expect(job).toContainText("open edges");
  await expect(job).toContainText("Awaiting review");
  await job.getByText(/Inspect model/).scrollIntoViewIfNeeded();
  await inspect(page, "model");
  await button(page, "Build again").click();
  await expect(job).toContainText("Reused", { timeout: 15000 });
  await button(page, "Assets").click();
  await button(page, "Generated models").click();
  const entry = page
    .locator(".assetgrid .asset")
    .filter({ hasText: "Awaiting review" });
  await expect(entry).toHaveCount(1);
  await entry.click();
  await expect(page.locator(".detail")).toContainText("Dimensions");
});
