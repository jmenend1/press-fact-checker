import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [vue()],
  test: {
    environment: 'jsdom',
    setupFiles: 'tests/setup.ts',
    restoreMocks: true,
    unstubGlobals: true,
    coverage: { include: ['src/**'], exclude: ['src/main.ts'], thresholds: { lines: 85 } },
  },
})
