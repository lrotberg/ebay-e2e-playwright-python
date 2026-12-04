// Allure 3 settings for the sample report committed to docs/report/ (`npm run report:docs`).
// One self-contained HTML file, so a reader can download it and open it without a server.
// No history: the sample shows one run, not the trends of a developer's machine.
import { defineConfig } from "allure";

export default defineConfig({
  name: "eBay E2E tests",
  output: "./docs/report",
  plugins: {
    awesome: {
      options: { singleFile: true, reportName: "eBay E2E tests", groupBy: ["feature"] },
    },
  },
});
