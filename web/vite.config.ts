import { defineConfig } from "vite";

// Kuhn at "/", Leduc at "/leduc.html", and the home game advisor at "/advisor.html" (not linked).
export default defineConfig({
  build: { rollupOptions: { input: ["index.html", "leduc.html", "advisor.html"] } },
});
