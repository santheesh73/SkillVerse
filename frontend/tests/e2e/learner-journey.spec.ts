import { expect, test } from "@playwright/test";

test("learner completes an interview, replays evidence, and opens the roadmap", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "தமிழ்", exact: true }).click();
  await expect(page.locator(".preview-prompt p")).toHaveAttribute("lang", "ta");
  await page.getByRole("link", { name: "Enter Interview Arena" }).click();
  await expect(page.getByText(/Simulated responses and assessments/)).toBeVisible();
  await page.getByLabel("Practice language").selectOption("en-IN");
  await page.getByLabel("Coaching language").selectOption("ta-IN");
  await page.getByRole("button", { name: "Open simulation studio" }).click();
  await expect(page.getByRole("log", { name: "Interview transcript" })).toBeVisible();

  const responses = [
    "I coordinated a team project.",
    "Our deadline moved. I split the work into tasks and reviewed the plan with my team.",
    "As a result we delivered two days early and reduced review time by 20%.",
  ];
  for (const text of responses) {
    await page.getByLabel("Your response").fill(text);
    await page.getByRole("button", { name: "Send response" }).click();
    await expect(page.getByText(text, { exact: true })).toBeVisible();
  }
  await page.reload();
  await expect(page.getByText(responses[0], { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Finish and get feedback" }).click();
  await expect(page.getByRole("heading", { name: "Overall assessment" })).toBeVisible();
  await expect(page.getByText("Simulated assessment · Local demo")).toBeVisible();
  await page.getByRole("link", { name: "View in transcript" }).first().click();
  await expect(page.locator(".transcript-turn[data-highlighted]")).toBeFocused();
  await page.getByRole("link", { name: "Open performance report" }).click();
  await page.getByRole("button", { name: "Start targeted replay" }).click();
  await expect(page.getByRole("heading", { name: "Original response" })).toBeVisible();
  await page.getByLabel("Your response").fill("I owned the delivery plan. I coordinated four teammates and shipped two days early.");
  await page.getByRole("button", { name: "Send response" }).click();
  await expect(page.getByRole("heading", { name: "Feedback on your retry" })).toBeVisible();
  await page.getByRole("link", { name: "See your next challenge" }).click();
  await expect(page.getByRole("heading", { name: "Your next step." })).toBeVisible();
  await page.getByRole("link", { name: "History", exact: true }).click();
  await expect(page.getByText(/Report ready/)).toBeVisible();
});

test("mobile navigation and theme stay usable at 375px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await page.getByRole("button", { name: "Use light theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.getByRole("link", { name: "Enter Interview Arena" }).click();
  const nav = page.getByRole("navigation", { name: "Main navigation" });
  await expect(nav.getByRole("link", { name: "Practice" })).toHaveAttribute("aria-current", "page");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
});

test("Atlas and preferences feed the existing simulation setup", async ({ page }) => {
  await page.goto("/settings");
  await page.getByLabel("Practice language").selectOption("ta-IN");
  await page.getByLabel("Motion").selectOption("reduced");
  await expect(page.locator("html")).toHaveAttribute("data-motion", "reduced");
  await page.getByRole("link", { name: "Explore skills" }).click();
  await page.getByRole("link", { name: /Negotiation Lab/ }).click();
  await expect(page.getByRole("heading", { name: "Negotiation Lab" })).toBeVisible();
  await page.getByRole("link", { name: "Set up simulation" }).click();
  await expect(page.getByLabel("Practice language")).toHaveValue("ta-IN");
  await expect(page.getByRole("radio", { checked: true })).toHaveAccessibleName(/Supplier renewal/i);
  await page.getByRole("link", { name: "Skill graph" }).click();
  await expect(page.getByRole("heading", { name: "Competency relationships" })).toBeVisible();
  await page.getByRole("button", { name: "Zoom in" }).click();
  await page.getByText("Competency list", { exact: true }).click();
  await expect(page.locator(".graph-nodes button").first()).toBeVisible();
});
