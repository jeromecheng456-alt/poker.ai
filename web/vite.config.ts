import { defineConfig } from "vite";

// Two pages: Kuhn at "/" and Leduc at "/leduc.html".
export default defineConfig({
  build: { rollupOptions: { input: ["index.html", "leduc.html"] } },
});
