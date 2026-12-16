import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In dev, /api is forwarded to the FastAPI server, so there is no CORS to deal with.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:8000" } },
});
