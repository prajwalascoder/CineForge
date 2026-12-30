import { readFileSync } from "node:fs";
import { test, expect } from "@playwright/test";
test("editor, audio, frame-range export and playback", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("Editor").click();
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
  const submitted = page.waitForResponse(
    (r) => r.url().endsWith("/api/jobs") && r.request().method() === "POST",
  );
  await button("Start render").click();
  const { id } = await (await submitted).json();
  // Other workspaces, including chat, share this queue and may have playable jobs.
  const render = page.locator(".job").filter({
    has: page.locator(`a[href="/api/jobs/${id}/log"]`),
  });
  await expect(render).toContainText("complete", { timeout: 18000 });
  await render.getByRole("button", { name: "Play", exact: true }).click();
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
  await button("Photo screenplay").click();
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
  await button("Editor").click();
  await expect(page.locator(".scene")).toHaveCount(4);
});
test("narrow viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Editor", exact: true }).click();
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
  await button("Editor").click();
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
  const prompt = page.getByLabel("Cinematic prompt");
  await prompt.fill("A dolphin swims underwater");
  await button("Generate Storyboard").click();
  await expect(page.getByText("Resolve before rendering")).toBeVisible();
  await expect(button("Generate Preview")).toHaveCount(0);
  await prompt.fill("An electric motor exploded view");
  await page.getByLabel("Total seconds", { exact: true }).fill("1");
  await button("Generate Storyboard").click();
  await expect(page.getByText("Ready for review")).toBeVisible();
  await button("Edit storyboard JSON").click();
  const board = JSON.parse(await prompt.inputValue());
  board.objective = "Bench proof";
  await prompt.fill(JSON.stringify(board));
  await button("Generate Storyboard").click();
  await button("Generate Preview").click();
  const job = page.locator(".job").first();
  await expect(job).toContainText("complete", { timeout: 65000 });
  await expect(job.getByText("Render log")).toBeVisible();
  await expect(job.locator("video")).toBeVisible();
  await button("Renders").click();
  await expect(job).toContainText("Bench proof");
  await job.getByRole("button", { name: "Play", exact: true }).click();
  await expect(page.getByRole("dialog").locator("video")).toBeVisible();
});

test("Generate saves four timed scenes, restores them and invalidates edits", async ({
  page,
}) => {
  await page.goto("/");
  const prompt = page.getByLabel("Cinematic prompt");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const text = readFileSync("e2e/expedition.txt", "utf8").trim();
  await button("New prompt").click();
  await prompt.fill(text);
  await button("Generate Storyboard").click();
  await expect(page.locator("article.beat")).toHaveCount(4);
  await expect(page.getByText(/4 scenes · 20s/)).toContainText(
    "1920 × 1080 · 24 fps · 480 frames",
  );
  await expect(page.locator(".beat").nth(2)).toContainText(
    "submarine + shipwreck",
  );
  await expect(page.locator(".beat").nth(3)).toContainText("Wide");
  await page.reload();
  await expect(prompt).toHaveValue(text);
  await expect(button("Render Final Video")).toBeEnabled();
  await prompt.fill("An aircraft dives underwater");
  await expect(button("Render Final Video")).toHaveCount(0);
  await button("Generate Storyboard").click();
  await expect(page.getByText("Resolve before rendering")).toBeVisible();
  await expect(button("Generate Preview")).toHaveCount(0);
});

test("Preview and export a silent MP4 within Generate", async ({ page }) => {
  test.setTimeout(120000);
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("New prompt").click();
  await page
    .getByLabel("Cinematic prompt")
    .fill("A planet orbits a star for 1 second.");
  await page.getByLabel("Production quality").selectOption("native");
  await page.getByLabel("Resolution").selectOption("720p");
  await page.getByLabel("Frame rate").selectOption("12");
  await button("Generate Storyboard").click();
  for (const [name, width] of [
    ["Generate Preview", 640],
    ["Render Final Video", 1280],
  ] as const) {
    const request = page.waitForResponse(
      (res) =>
        res.url().endsWith("/api/jobs") && res.request().method() === "POST",
    );
    await button(name).click();
    const { id } = await (await request).json();
    const video = page.locator('video[src*="' + id + '"]');
    await expect(video).toBeVisible({ timeout: 60000 });
    await video.evaluate(async (v: HTMLVideoElement) => {
      v.muted = true;
      await v.play();
    });
    await expect
      .poll(() => video.evaluate((v: HTMLVideoElement) => v.currentTime))
      .toBeGreaterThan(0);
    expect(await video.evaluate((v: HTMLVideoElement) => v.videoWidth)).toBe(
      width,
    );
    await expect(page.getByRole("link", { name: "MP4" })).toHaveAttribute(
      "href",
      /download=true/,
    );
  }
});

test("Cancel an active Blender render and resume completed frames", async ({
  page,
}) => {
  // CPU workers can spend over a minute finishing and encoding all 60
  // frames. Keep the cancellation, resumption and reuse assertions intact.
  const renderBudget = process.env.CINEFORGE_SLOW_CPU === "1" ? 180000 : 65000;
  test.setTimeout(75000 + renderBudget);
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("New prompt").click();
  await page
    .getByLabel("Cinematic prompt")
    .fill("A submarine descends underwater for 5 seconds.");
  await button("Generate Storyboard").click();
  await button("Generate Preview").click({ timeout: 12000 });
  await expect(page.getByAltText("Latest rendered frame")).toBeVisible({
    timeout: 45000,
  });
  await button("Cancel").click();
  await expect(page.locator(".job")).toContainText("cancelled", {
    timeout: 25000,
  });
  await button("Resume").click();
  await expect(page.getByLabel("Generated video")).toBeVisible({
    timeout: renderBudget,
  });
  await expect(page.locator(".job")).toContainText(/[1-9]\d* reused/);
});

test("Asset plan, offline discovery and a selective scene render", async ({
  page,
}) => {
  test.setTimeout(150000);
  const acquisitions: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/acquisition/"))
      acquisitions.push(request.url());
  });
  await page.goto("/");
  const btn = (name: string) => page.getByRole("button", { name, exact: true });
  await btn("New prompt").click();
  const prompt = page.getByLabel("Cinematic prompt");
  await prompt.fill("A desk lamp rotates for 1 second.");
  await btn("Generate Storyboard").click();
  await expect(page.locator(".manifest")).toContainText("CC0-1.0");
  await expect(page.locator(".manifest")).toContainText("Downloads disabled");
  expect(acquisitions).toHaveLength(0);
  await expect(btn("Generate Preview")).toHaveCount(0);
  await btn("Open asset library").click();
  await btn("Generate").click();
  await expect(prompt).toHaveValue("A desk lamp rotates for 1 second.");
  await prompt.fill(
    "Scene 1: 0–1s A train with 2 cars travels in a valley. Scene 2: 1–2s A rocky planet rotates.",
  );
  await btn("Generate Storyboard").click();
  await expect(page.locator("article.beat")).toHaveCount(2);
  await page.locator(".manifest summary").first().click();
  await expect(page.locator(".manifest")).toContainText("cars 2");
  await expect(page.locator(".beat").first()).toContainText("triangles");
  await page.getByLabel("Preview quality").selectOption("director");
  const request = page.waitForRequest(
    (r) => r.url().endsWith("/api/jobs") && r.method() === "POST",
  );
  await btn("Regenerate scene 2 preview").click();
  const payload = (await request).postDataJSON();
  expect(payload.scene_id).toBe("scene2");
  expect(payload.refresh).toBe(true);
  const video = page.getByLabel("Generated video");
  await expect(video).toBeVisible({ timeout: 110000 });
  await expect
    .poll(() =>
      video.evaluate((v: HTMLVideoElement) => [
        v.videoWidth,
        v.videoHeight,
        v.duration,
      ]),
    )
    .toEqual([1280, 720, 1]);
  await btn("Assets").click();
  await page.getByText("Library usage", { exact: true }).click();
  await page.getByLabel("Search assets").fill("train");
  await expect(page.locator(".libraryUsage")).toContainText("cars 2");
  await expect(page.locator(".libraryUsage")).toContainText("Current project");
});

test("inspect physical assumptions before submitting the crossing", async ({
  page,
}) => {
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("New prompt").click();
  await page
    .getByLabel("Cinematic prompt")
    .fill(
      "A research ship travels through rough ocean conditions for 3 seconds.",
    );
  await button("Generate Storyboard").click();
  const panel = page.locator(".beat .simulation");
  await expect(panel.locator("summary")).toContainText("swell + flotation");
  await panel.locator("summary").click();
  await expect(panel).toContainText("1.36 m wave height");
  await expect(panel).toContainText(
    "No pressure, drag or stability calculation.",
  );
  await expect(button("Generate Preview")).toBeEnabled();
});

test("C15 Generate selects native stills before a movie and requires explicit acquisition", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByLabel("Cinematic prompt")
    .fill("A plane parked at Gate C15 at DXB");
  await page.getByRole("button", { name: "Generate Storyboard" }).click();
  const profile = page.getByLabel("Mapped render profile");
  await expect(profile).toHaveValue("production");
  await expect(
    page.getByLabel(/Download missing OpenStreetMap/),
  ).not.toBeChecked();
  await page.getByLabel(/Force regeneration/).check();
  const sent = page.waitForRequest((req) =>
    req.url().endsWith("/api/locations/omdb"),
  );
  await page.getByRole("button", { name: "Generate three stills" }).click();
  expect((await sent).postDataJSON()).toMatchObject({
    profile: "production",
    force: true,
    fetch: false,
  });
  const job = page.locator(".job").first();
  await expect(job).toContainText("Offline cache missing", { timeout: 15000 });
  await expect(job.locator("video")).toHaveCount(0);
  await expect(job.locator('a[href*=".mp4"]')).toHaveCount(0);
});
