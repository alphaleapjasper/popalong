import { defineConfig } from 'vitest/config';

export default defineConfig({
  base: './',
  build: { target: 'es2022', chunkSizeWarningLimit: 1000 },
  // Some pages load these later. Without this list, the development server would start all over again when the first of them does.
  optimizeDeps: { include: ['libs/meshopt_decoder.module', 'loaders/GLTFLoader', 'loaders/HDRLoader', 'utils/BufferGeometryUtils', 'utils/SkeletonUtils'].map((part) => `three/addons/${part}.js`) },
  test: {
    include: ['tests/unit/**/*.test.ts'],
    coverage: { include: ['src/core/**', 'src/data/**'], thresholds: { lines: 80, functions: 80, branches: 80 } },
  },
});
