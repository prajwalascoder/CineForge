import { test, expect } from "@playwright/test";
test("editor, audio, frame-range export and playback", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await expect(page.locator(".scene")).toHaveCount(6);
  await expect(page.locator("canvas")).toHaveCount(7);
  await button("Play").click();
  await page.waitForTimeout(450);
  await button("Pause").click();
  await page.locator(".scene").nth(1).click();
  await expect(page.getByLabel("Scene name")).toHaveValue("Departure");
  await page.getByLabel("Scene name").fill("Runway");
  await page.getByLabel("Scene name").press("Enter");
  await expect(page.locator(".chosen")).toContainText("Runway");
  await button("Undo").click();
  await expect(page.locator(".chosen")).toContainText("Departure");
  await button("Duplicate scene").click();
  await expect(page.locator(".scene")).toHaveCount(7);
  await button("Undo").click();
  await button("Mute Music").click();
  await button("Unmute Music").click();
  await button("Export").click();
  await page.getByLabel("Resolution").selectOption("Preview");
  await page.getByLabel("Selection").selectOption("scene");
  await button("Render a frame range").click();
  await page.getByLabel("Last frame").fill("9");
  await page.getByLabel("Last frame").press("Enter");
  await button("Start render").click();
  await expect(page.locator(".job")).toContainText("complete", {
    timeout: 18000,
  });
  await button("Play").click();
  await expect
    .poll(async () =>
      page.locator("video").evaluate((v: HTMLVideoElement) => v.readyState),
    )
    .toBeGreaterThan(1);
  expect(errors).toEqual([]);
});
test("script, scene templates, references and import", async ({ page }) => {
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("Script").click();
  await page
    .locator(".script")
    .fill("# Test\nAn airport appears.\nNext chapter.");
  await page.getByText("Build storyboard").click();
  await button("Replace timeline").click();
  await expect(page.locator(".scene")).toHaveCount(2);
  await button("Add scene").click();
  await button("Map route").click();
  await expect(page.locator(".route")).toBeVisible();
  await button("Inspector options").click();
  await button("Instructions").first().click();
  await button("Validate & apply").click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await button("Assets").click();
  await button("Import").click();
  await page.getByLabel("Choose file").setInputFiles({
    name: "illustration.png",
    mimeType: "image/png",
    buffer: await page.screenshot(),
  });
  await page.getByPlaceholder("Original source").fill("Local test");
  await page
    .getByPlaceholder("Licence or rights owner")
    .fill("Local test only");
  await button("Import asset").click();
  await expect(
    page.locator(".asset").filter({ hasText: "illustration" }),
  ).toBeVisible();
  await button("Editor").click();
  await button("Add scene").click();
  await button("Aircraft").click();
  await expect(page.locator(".stage")).toContainText("Blender output");
  await expect(button("Saved locally")).toBeVisible();
  await page.reload();
  await expect(page.locator(".scene")).toHaveCount(4);
});
test("narrow viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByLabel("Scenes panel").click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.getByLabel("Close", { exact: true }).click();
  await page.getByLabel("Inspector panel").click();
  await expect(page.getByRole("dialog").getByLabel("Scene name")).toBeVisible();
});
test("open, retime, render and scrub a multi-camera study", async ({
  page,
}) => {
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("Add scene").click();
  await button("Fan module").click();
  await expect(page.getByLabel("Duration", { exact: true })).toHaveValue("10");
  await page.getByLabel("Duration", { exact: true }).fill("1");
  await page.getByLabel("Duration", { exact: true }).press("Enter");
  await expect(button("Saved locally")).toBeVisible();
  await button("Render 3D preview").click();
  await expect(
    page.locator(".job").filter({ hasText: "The fan module" }).first(),
  ).toContainText("complete", { timeout: 30000 });
  await button("Editor").click();
  const frame = page.locator(".visual img");
  await expect(frame).toHaveAttribute("src", /\/api\/frames\/.+\/0$/);
  await button("Play").click();
  await expect(frame).toHaveAttribute("src", /\/api\/frames\/.+\/[1-9]/);
  await expect
    .poll(() => frame.evaluate((el: HTMLImageElement) => el.naturalWidth))
    .toBe(640);
});

test("plan a rescue, inspect a shot and save a review decision", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await button("Review").click();
  await button("Open Northwell rescue").click();
  await expect(
    page.getByLabel("Shot storyboard").locator("button"),
  ).toHaveCount(11);
  await page.getByText("Explain the stoppage", { exact: true }).first().click();
  await expect(
    page.getByRole("heading", { name: "Explain the stoppage" }),
  ).toBeVisible();
  await page.getByLabel("Shot decision").selectOption("Approved");
  await page.getByPlaceholder("Review notes").fill("Coupling visible");
  await expect(button("Saved locally")).toBeVisible();
  await page.reload();
  await button("Review").click();
  await page.getByText("Explain the stoppage", { exact: true }).first().click();
  await expect(page.getByLabel("Shot decision")).toHaveValue("Approved");
  await expect(page.getByPlaceholder("Review notes")).toHaveValue(
    "Coupling visible",
  );
});

test("inspect wardrobe versions and open the unvoiced office study", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await button("Review").click();
  await button("Characters").click();
  await expect(
    page.getByLabel("Cast", { exact: true }).locator("img"),
  ).toHaveCount(3);
  await page.getByLabel("Outfit").selectOption("aviation");
  await button("Save revision").click();
  await expect(page.getByText("aviation · v2")).toBeVisible();
  await button("Open The Seventh File · 28 s").click();
  await expect(
    page.getByLabel("Shot storyboard").locator("button"),
  ).toHaveCount(1);
  await expect(page.getByLabel("Shot storyboard")).toContainText(
    "The seventh file",
  );
  await button("Characters").click();
  await page.getByLabel("Movement").selectOption("walk");
  await button("Open as project").click();
  await expect(page.getByLabel("Shot storyboard")).toContainText("Iris Vale");
});
test("director blocks missing assets and renders an edited storyboard", async ({
  page,
}) => {
  test.setTimeout(90000);
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("Script").click();
  await button("Cinematic director").click();
  const prompt = page.getByLabel("Cinematic prompt");
  await prompt.fill("A dolphin swims underwater");
  await button("Plan sequence").click();
  await expect(page.getByText("Resolve before rendering")).toBeVisible();
  await expect(button("Create and preview")).toHaveCount(0);
  await prompt.fill("An electric motor exploded view");
  await page.getByLabel("Total seconds", { exact: true }).fill("1");
  await button("Plan sequence").click();
  await expect(page.getByText("Ready for review")).toBeVisible();
  await button("Edit storyboard JSON").click();
  const board = JSON.parse(await prompt.inputValue());
  board.objective = "Bench proof";
  await prompt.fill(JSON.stringify(board));
  await button("Plan sequence").click();
  await button("Create and preview").click();
  const job = page.locator(".job").filter({ hasText: "Bench proof" }).first();
  await expect(job).toContainText("complete", { timeout: 65000 });
  await expect(job.getByText("Render log")).toBeVisible();
  await job.getByRole("button", { name: "Play", exact: true }).click();
  await expect(page.getByRole("dialog").locator("video")).toBeVisible();
});
