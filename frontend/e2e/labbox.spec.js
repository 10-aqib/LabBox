import { expect, test } from "@playwright/test";

test.describe("LabBox End-to-End Student & Instructor Journeys", () => {
  test("Landing page -> Student registration -> Dashboard -> Honest Docker check -> Logout", async ({
    page,
  }) => {
    const uniqueEmail = `e2e_${Date.now()}@labbox.edu`;

    await page.goto("/");
    await expect(
      page.getByRole("heading", {
        name: /Your Programming Lab\. Anywhere\. Anytime\./i,
      })
    ).toBeVisible();

    await page.getByRole("link", { name: /Get Started/i }).first().click();
    await expect(page).toHaveURL(/\/login/);

    await page.getByLabel(/Full Name/i).fill("E2E Student");
    await page.getByLabel(/Email Address/i).fill(uniqueEmail);
    await page.getByLabel(/^Password$/i).fill("StrongPass123");
    await page.getByRole("button", { name: /Create Student Account/i }).click();

    await expect(page).toHaveURL(/\/student/);
    await expect(
      page.getByRole("heading", { name: /Welcome back, E2E Student!/i })
    ).toBeVisible();

    // Verify all 3 environment cards are rendered
    await expect(page.getByRole("heading", { name: "Python 3.12" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "C++" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "MySQL 8" })).toBeVisible();

    // Verify Settings profile update works end-to-end against real Flask API
    await page.getByRole("button", { name: /Settings/i }).click();
    await page.getByLabel(/Full Name/i).fill("E2E Student Updated");
    await page.getByRole("button", { name: /Save Profile/i }).click();
    await expect(page.getByText(/Profile updated successfully/i)).toBeVisible();

    if (process.env.E2E_DOCKER_LIVE === "true") {
      await page.getByRole("button", { name: /Dashboard/i }).click();
      await expect(page.getByText(/Runtime Online/i)).toBeVisible();
      await page.getByRole("button", { name: /Start Lab/i }).first().click();
      await expect(page).toHaveURL(/\/labs\/\d+/);
      await expect(page.getByText(/Running/i)).toBeVisible({ timeout: 15000 });
      await expect(
        page.locator('iframe[title*="code-server IDE"]')
      ).toBeVisible();
      await page.getByRole("button", { name: /Stop Lab/i }).click();
      await page
        .getByRole("dialog")
        .getByRole("button", { name: /Stop Lab/i })
        .click();
      await expect(
        page.getByRole("heading", { name: /Container is currently stopped/i })
      ).toBeVisible({ timeout: 15000 });
      await page.getByRole("link", { name: /Dashboard/i }).click();
    }

    // Sign out
    await page.getByRole("button", { name: /Sign Out/i }).click();
    await expect(page).toHaveURL(/\/login/);
  });

  test("Instructor login -> Overview -> Templates -> Monitoring -> Backup", async ({
    page,
  }) => {
    await page.goto("/login");
    await page.getByRole("tab", { name: /instructor/i }).click();
    await page
      .getByLabel(/Email Address/i)
      .fill(process.env.E2E_INSTRUCTOR_EMAIL || "dr.ahmed@labbox.edu");
    await page
      .getByLabel(/^Password$/i)
      .fill(process.env.E2E_INSTRUCTOR_PASSWORD || "InstructorPass123!");
    await page.getByRole("button", { name: /Sign In/i }).click();

    await expect(page).toHaveURL(/\/instructor/);
    await expect(
      page.getByRole("heading", { name: /Dashboard Overview/i })
    ).toBeVisible();

    await page.getByRole("button", { name: /Lab Templates/i }).click();
    await expect(page.getByText(/Python 3\.12/i)).toBeVisible();

    await page.getByRole("button", { name: /Resource Monitoring/i }).click();
    await expect(page.getByText(/Infrastructure Overview/i)).toBeVisible();

    await page.getByRole("button", { name: /Backup & Recovery/i }).click();
    await expect(page.getByText(/Available Backup Snapshots/i)).toBeVisible();
  });

  test("Responsive mobile layout renders drawer toggle on small viewport", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/");
    await expect(
      page.getByRole("button", { name: /Toggle menu/i })
    ).toBeVisible();
  });
});
