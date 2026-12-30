import { test, expect } from "@playwright/test";

test("Lensborne renders in chat, switches models and reopens a conversation", async ({
  page,
}) => {
  test.skip(!process.env.BLENDER_BIN, "requires headless Blender");
  const budget = process.env.CINEFORGE_SLOW_CPU === "1" ? 300000 : 110000;
  test.setTimeout(2 * budget + 30000);
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("Chat").click();
  await page.emulateMedia({ colorScheme: "light" });
  await expect(page.locator("html")).toHaveAttribute("data-lb-theme", "light");
  await page.getByLabel("Chat theme").selectOption("dark");
  await expect(page.locator("html")).toHaveAttribute("data-lb-theme", "dark");
  const text = page.getByLabel("Message Lensborne Director");
  const send = button("Send and render");
  await text.fill("x".repeat(100001));
  await expect(send).toBeDisabled();
  await text.fill("A planet orbits a star for 1 second.");
  await expect(send).toBeEnabled();
  await send.click();
  const player = page.getByLabel("Video preview 1");
  await expect(player).toBeVisible({ timeout: budget });
  await player.evaluate(async (el: HTMLVideoElement) => {
    el.muted = true;
    await el.play();
  });
  await expect
    .poll(() => player.evaluate((v: HTMLVideoElement) => v.currentTime))
    .toBeGreaterThan(0);
  await page.reload();
  await button("Chat").click();
  await expect(player).toBeVisible({ timeout: 20000 });
  await expect(page.getByLabel("Chat theme")).toHaveValue("dark");
  await page.getByLabel("Director model").selectOption("rules");
  await text.fill("Change the lens to 39mm");
  const sent = page.waitForResponse(
    (r) => r.url().endsWith("/api/chat") && r.request().method() === "POST",
  );
  await send.click();
  const response = await sent;
  expect((await response.json()).response.model).toBe("rules");
  await expect(page.getByLabel("Video preview 2")).toBeVisible({
    timeout: budget,
  });
  await expect(page.locator(".lbTake")).toHaveCount(2);
});
