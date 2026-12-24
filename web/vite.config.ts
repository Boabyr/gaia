import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Lokal: `npm run dev` leitet /api an den Bot weiter (Standard-Port 8083).
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:8083" } },
});
