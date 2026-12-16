import { test, expect } from "@playwright/test";

test("review cuts independently and invalidate an edited take", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await button("Review").click();
  await button("Open Departure study").click();
  await expect(
    page.getByLabel("Shot storyboard").locator("button"),
  ).toHaveCount(6);
  const cuts = page.getByLabel("Camera timeline").locator("button");
  await expect(cuts).toHaveCount(1);
  await button("Split with same camera").click();
  await expect(cuts).toHaveCount(2);
  await cuts.nth(1).click();
  const status = page.getByLabel("Cut decision");
  await status.selectOption("Needs improvement");
  await expect(status).toHaveValue("Needs improvement");
  await cuts.first().click();
  await expect(status).toHaveValue("Draft");
  await cuts.nth(1).click();
  await button("Halve camera travel").click();
  await expect(status).toHaveValue("Draft");
  await expect(button("Regenerate cut")).toBeEnabled();
});
