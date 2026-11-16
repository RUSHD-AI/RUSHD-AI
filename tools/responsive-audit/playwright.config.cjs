const path = require('node:path');

const frontendRoot = path.resolve(__dirname, '../../frontend');

const { defineConfig } = require(
  require.resolve('@playwright/test', {
    paths: [frontendRoot],
  })
);

const artifacts = path.join(__dirname, 'artifacts');

module.exports = defineConfig({
  testDir: path.join(__dirname, 'tests'),
  testMatch: '**/*.spec.cjs',

  fullyParallel: false,
  workers: 1,
  retries: 0,

  timeout: 15 * 60 * 1000,
  globalTimeout: 20 * 60 * 1000,

  reporter: [
    ['list'],
    ['html', {
      outputFolder: path.join(artifacts, 'html-report'),
      open: 'never',
    }],
    ['json', {
      outputFile: path.join(artifacts, 'playwright-results.json'),
    }],
  ],

  outputDir: path.join(artifacts, 'test-results'),

  use: {
    baseURL: 'http://127.0.0.1:5173',
    browserName: 'chromium',
    channel: 'chrome',
    headless: true,

    viewport: {
      width: 1366,
      height: 768,
    },

    deviceScaleFactor: 1,
    screenshot: 'off',
    trace: 'off',
    video: 'off',
  },
});