import { defineConfig } from "vite";

// Kuhn at "/", Leduc at "/leduc.html", six-player at "/holdem.html", and the home game advisor at "/advisor.html" (not linked).
export default defineConfig({
  build: { rollupOptions: { input: ["index.html", "leduc.html", "holdem.html", "advisor.html"] } },
});
