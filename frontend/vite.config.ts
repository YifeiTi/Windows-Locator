import { fileURLToPath } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

const repoRoot = fileURLToPath(new URL("..", import.meta.url));

export default defineConfig(({ mode }) => {
  // Ports come from the repo-root .env, shared with the API and docker compose.
  const env = loadEnv(mode, repoRoot, ["API_PORT", "WEB_PORT"]);
  return {
    plugins: [react(), tailwindcss()],
    server: {
      port: Number(env.WEB_PORT || 5173),
      // Fail if the port is taken, so a second clone never ends up on a surprise port.
      strictPort: true,
      proxy: { "/api": `http://127.0.0.1:${env.API_PORT || 8000}` },
    },
    test: { include: ["src/**/*.test.ts"] },
  };
});
