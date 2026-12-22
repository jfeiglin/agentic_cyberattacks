import { defineConfig } from '@playwright/test'

const baseURL = 'http://127.0.0.1:4192/agentic_cyberattacks/'
export default defineConfig({
  testDir: './tests',
  workers: 2,
  use: {
    baseURL,
    viewport: { width: 1366, height: 800 },
    launchOptions: { executablePath: process.env.CHROMIUM_PATH },
    reducedMotion: 'reduce',
    trace: 'retain-on-failure',
  },
  webServer: {
    command: 'npm run preview -- --host 127.0.0.1 --port 4192 --strictPort --base /agentic_cyberattacks/',
    url: baseURL,
  },
})
