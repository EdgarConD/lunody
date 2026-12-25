import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  build: { outDir: "../chordmaker/web", emptyOutDir: true },
  server: { proxy: { "/api": { target: "http://127.0.0.1:8765", changeOrigin: false } } },
});
