import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  build: { outDir: "../chordmaker/web", emptyOutDir: true },
  test: { css: true, setupFiles: "src/test.setup.ts" }, // colors.test.ts reads the styles
  server: { fs: { allow: [".."] }, proxy: { "/api": { target: "http://127.0.0.1:8765", changeOrigin: false } } },
});
