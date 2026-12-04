// Allure 3 report settings, read by `npx allure generate` and `npx allure open`.
// pytest empties allure-results on every run (--clean-alluredir); trends across runs
// come from history.jsonl, which gets one summary line per generated report.
import { defineConfig } from "allure";

export default defineConfig({
  name: "eBay E2E tests",
  output: "./allure-report",
  historyPath: "./history.jsonl",
});
