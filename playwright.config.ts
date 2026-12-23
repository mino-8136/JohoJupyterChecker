import { existsSync } from 'node:fs'
import { defineConfig, devices } from '@playwright/test'

const isCI = !!process.env.CI
const venvPython = '.venv\\Scripts\\python.exe'
const python = process.env.E2E_PYTHON ?? (existsSync(venvPython) ? venvPython : 'python')

// 配布するアプリと同じビルド結果 (dist) を検査するため、事前に `npm run build` が必要
export default defineConfig({
  testDir: './e2e',
  workers: 1,
  forbidOnly: isCI,
  retries: isCI ? 1 : 0,
  reporter: isCI ? [['github'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: 'http://localhost:5055',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure'
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 600, height: 800 } } }],
  webServer: [
    { mode: 'online', port: 5055 },
    { mode: 'offline', port: 5056 }
  ].map(({ mode, port }) => ({
    command: `"${python}" e2e/server.py ${mode} ${port}`,
    env: { PYTHONUTF8: '1' },
    port,
    reuseExistingServer: false
  }))
})
