import { defineConfig } from 'vitest/config';

export default defineConfig({
  base: './',
  build: { target: 'es2022', chunkSizeWarningLimit: 1000 },
  test: {
    include: ['tests/unit/**/*.test.ts'],
    coverage: { include: ['src/core/**', 'src/data/**'], thresholds: { lines: 80, functions: 80, branches: 80 } },
  },
});
