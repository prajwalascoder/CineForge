import { test, expect } from "@playwright/test";

test("an illustrated world retains explicit delivery intent and fails the production check", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await button("New prompt").click();
  await page.getByLabel("Cinematic prompt").fill("A historical stone arcade.");
  await button("Generate Storyboard").click();
  const check = page.locator(".productionCheck");
  await expect(check).toContainText("Illustrative export");
  await button("Check production eligibility").click();
  await expect(check).toContainText("Production blocked");
  await expect(check).toContainText("Human visual approval pending");
  await check.locator("summary").click();
  await expect(check).toContainText("Preview quality");
  await button("Editor").click();
  await button("Export").click();
  const dialog = page.getByRole("dialog");
  const intent = dialog.getByLabel("Delivery intent");
  await expect(intent).toHaveValue("study");
  await intent.selectOption("production");
  await expect(dialog.getByLabel("Geometry detail")).toHaveValue("full");
  await dialog
    .getByRole("button", { name: "Check production eligibility" })
    .click();
  await expect(dialog).toContainText("Production blocked");
  await intent.selectOption("preview");
  await expect(dialog).not.toContainText("Production blocked");
  await expect(dialog.getByLabel("Resolution")).toHaveValue("Preview");
});
