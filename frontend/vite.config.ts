import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Builds to ../api/static_app so FastAPI can serve the SPA in production.
export default defineConfig({
  plugins: [react()],
  build: { outDir: "../api/static_app", emptyOutDir: true },
  server: { port: 5173 },
});
