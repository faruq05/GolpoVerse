import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    // Development only. The built page is served by the Companion itself.
    proxy: { "/api": "http://127.0.0.1:8765" },
  },
});
