import { defineConfig } from "vitest/config";

export default defineConfig({
  base: "./", // dziala i lokalnie, i pod adresem /kursy-walut/ na GitHub Pages
  test: { environment: "node" },
});
