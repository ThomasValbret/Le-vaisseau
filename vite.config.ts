import { defineConfig } from 'vitest/config';
import { viteSingleFile } from 'vite-plugin-singlefile';

export default defineConfig({
  plugins: [viteSingleFile()],
  // Certains essais jouent des centaines d'heures de bord, parfois sur une machine chargée.
  test: { testTimeout: 60_000 },
  build: { outDir: 'dist', target: 'es2022' },
});
