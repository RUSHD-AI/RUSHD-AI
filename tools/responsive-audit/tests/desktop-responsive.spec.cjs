const fs = require('node:fs');
const path = require('node:path');

const frontendRoot = path.resolve(__dirname, '../../../frontend');

const { test, expect } = require(
  require.resolve('@playwright/test', {
    paths: [frontendRoot],
  })
);

const profiles = require('../profiles.json');

const auditRoot = path.resolve(__dirname, '..');
const artifactsRoot = path.join(auditRoot, 'artifacts');
const screenshotsRoot = path.join(artifactsRoot, 'screenshots');

const layoutGroups = [
  { container: '.metric-grid', child: '.metric-card' },
  { container: '.spend-kpi-grid', child: '.spend-kpi' },
  { container: '.insight-grid', child: '.insight-card' },
  { container: '.quarter-breakdown-grid', child: '.quarter-detail-card' },
  { container: '.categories-panel .category-list', child: '.category-row' },
  {
    container: '.conversation-thread',
    child: '.conversation-user-message, .conversation-assistant-message',
  },
];

const importantSelectors = [
  '.main-content',
  '.metric-grid',
  '.metric-card',
  '.spend-executive',
  '.spend-kpi-grid',
  '.spend-kpi',
  '.quarter-chart',
  '.quarter-breakdown-grid',
  '.categories-panel',
  '.insight-grid',
  '.explorer-panel',
  '.date-form',
  '.ask-section',
  '.ask-toolbar',
  '.ask-form',
  '.conversation-thread',
];

async function readDirection(page) {
  return page.evaluate(() => {
    const shell = document.querySelector('.app-shell') || document.body;
    const rtlElement = document.querySelector('.is-rtl') || shell;

    return getComputedStyle(rtlElement).direction === 'rtl'
      ? 'RTL'
      : 'LTR';
  });
}

async function auditViewport(page, profile, locale) {
  await page.setViewportSize({
    width: profile.width,
    height: profile.height,
  });

  await page.evaluate(() => new Promise(resolve => {
    requestAnimationFrame(() => requestAnimationFrame(resolve));
  }));

  await page.evaluate(() => window.scrollTo(0, 0));

  return page.evaluate(({ profile, locale, groups, selectors }) => {
    const viewportWidth = window.innerWidth;
    const viewportHeight = window.innerHeight;

    const documentWidth = Math.max(
      document.documentElement.scrollWidth,
      document.body.scrollWidth
    );

    const horizontalOverflow = documentWidth > viewportWidth + 1;

    function isVisible(element) {
      const style = getComputedStyle(element);
      const rect = element.getBoundingClientRect();

      return (
        style.display !== 'none' &&
        style.visibility !== 'hidden' &&
        Number(style.opacity) !== 0 &&
        rect.width > 0 &&
        rect.height > 0
      );
    }

    function hasClippingAncestor(element, rect) {
      let ancestor = element.parentElement;

      while (ancestor && ancestor !== document.documentElement) {
        const style = getComputedStyle(ancestor);

        if (['hidden', 'clip', 'auto', 'scroll'].includes(style.overflowX)) {
          const parentRect = ancestor.getBoundingClientRect();

          if (
            rect.left < parentRect.left - 1 ||
            rect.right > parentRect.right + 1
          ) {
            return true;
          }
        }

        ancestor = ancestor.parentElement;
      }

      return false;
    }

    const escapedElements = [];

    for (const element of document.querySelectorAll('body *')) {
      if (!isVisible(element)) continue;

      const rect = element.getBoundingClientRect();

      if (
        rect.left >= -1 &&
        rect.right <= viewportWidth + 1
      ) {
        continue;
      }

      if (hasClippingAncestor(element, rect)) continue;

      escapedElements.push({
        tag: element.tagName.toLowerCase(),
        className: String(element.className || '').slice(0, 100),
        left: Math.round(rect.left),
        right: Math.round(rect.right),
        width: Math.round(rect.width),
      });
    }

    const overlaps = [];

    for (const group of groups) {
      const container = document.querySelector(group.container);

      if (!container) continue;

      const children = Array.from(container.children)
        .filter(child => child.matches(group.child))
        .filter(isVisible);

      for (let i = 0; i < children.length; i++) {
        for (let j = i + 1; j < children.length; j++) {
          const a = children[i].getBoundingClientRect();
          const b = children[j].getBoundingClientRect();

          const overlapX = Math.min(a.right, b.right) - Math.max(a.left, b.left);
          const overlapY = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);

          if (overlapX > 2 && overlapY > 2) {
            overlaps.push({
              group: group.container,
              first: i + 1,
              second: j + 1,
              overlapX: Math.round(overlapX),
              overlapY: Math.round(overlapY),
            });
          }
        }
      }
    }

    const inventory = {};

    for (const selector of selectors) {
      const elements = Array.from(document.querySelectorAll(selector))
        .filter(isVisible);

      inventory[selector] = {
        count: elements.length,
        firstElement: elements.length
          ? (() => {
              const rect = elements[0].getBoundingClientRect();

              return {
                left: Math.round(rect.left),
                top: Math.round(rect.top),
                width: Math.round(rect.width),
                height: Math.round(rect.height),
              };
            })()
          : null,
      };
    }

    const chart = document.querySelector('.quarter-chart');
    const spendingSection = document.querySelector('.spend-executive');

    const chartVisible = chart ? isVisible(chart) : false;

    const spendingSectionVisible = spendingSection
      ? isVisible(spendingSection)
      : false;

    const internalChartScroll = chart
      ? {
          clientWidth: chart.clientWidth,
          scrollWidth: chart.scrollWidth,
          canScrollHorizontally: chart.scrollWidth > chart.clientWidth + 1,
          overflowX: getComputedStyle(chart).overflowX,
        }
      : null;

    const issues = [];

    if (!spendingSectionVisible || !chartVisible) {
      issues.push({
        type: 'REQUIRED_SPENDING_COMPONENT_MISSING',
        spendingSectionVisible,
        chartVisible,
      });
    }

    if (horizontalOverflow) {
      issues.push({
        type: 'PAGE_HORIZONTAL_OVERFLOW',
        documentWidth,
        viewportWidth,
        excess: documentWidth - viewportWidth,
      });
    }

    if (escapedElements.length) {
      issues.push({
        type: 'ELEMENTS_OUTSIDE_VIEWPORT',
        count: escapedElements.length,
        elements: escapedElements.slice(0, 20),
      });
    }

    if (overlaps.length) {
      issues.push({
        type: 'SIBLING_LAYOUT_OVERLAP',
        count: overlaps.length,
        pairs: overlaps,
      });
    }

    return {
      profile,
      locale,

      viewport: {
        width: viewportWidth,
        height: viewportHeight,
      },

      document: {
        width: documentWidth,
        horizontalOverflow,
      },

      spendingSectionVisible,
      chartVisible,
      internalChartScroll,

      escapedElements: escapedElements.slice(0, 20),
      escapedElementCount: escapedElements.length,

      overlaps,
      selectorInventory: inventory,
      issues,

      status: issues.length ? 'FAIL' : 'PASS',
    };
  }, {
    profile,
    locale,
    groups: layoutGroups,
    selectors: importantSelectors,
  });
}

test('RUSHD AI - 200 desktop profiles in RTL and LTR', async ({ page }) => {
  test.setTimeout(15 * 60 * 1000);

  if (profiles.length !== 200) {
    throw new Error(`Expected 200 profiles, found ${profiles.length}`);
  }

  fs.mkdirSync(screenshotsRoot, { recursive: true });

  const pageErrors = [];

  page.on('pageerror', error => {
    pageErrors.push(error.message);
  });

  await page.goto('/', {
    waitUntil: 'domcontentloaded',
    timeout: 30000,
  });

  await expect(page.locator('.main-content')).toBeVisible({
    timeout: 20000,
  });

  await expect(page.locator('.metric-grid')).toBeVisible({
    timeout: 20000,
  });

  // RUSHD_CHART_READINESS_GUARD_V1
  // Wait for asynchronous spending data before auditing viewports.

  await expect(page.locator('.spend-executive')).toBeVisible({
    timeout: 30000,
  });

  await expect(page.locator('.spend-analysis-body')).toBeVisible({
    timeout: 30000,
  });

  await expect(page.locator('.spend-kpi-grid')).toBeVisible({
    timeout: 30000,
  });

  await expect(page.locator('.quarter-chart')).toBeVisible({
    timeout: 30000,
  });

  await expect.poll(
    async () => page.locator('.quarter-column').count(),
    { timeout: 30000 }
  ).toBeGreaterThan(0);

  console.log('Spending data readiness: PASS');
  console.log('Quarter chart readiness: PASS');

  await page.evaluate(async () => {
    await document.fonts.ready;
  });

  await page.waitForTimeout(400);

  const initialLocale = await readDirection(page);
  const auditResults = [];

  console.log('\n========== RUSHD RESPONSIVE AUDIT ==========');
  console.log(`Viewport profiles: ${profiles.length}`);
  console.log(`Initial direction: ${initialLocale}`);

  async function runAllProfiles(locale) {
    for (const profile of profiles) {
      const result = await auditViewport(page, profile, locale);

      auditResults.push(result);

      const shouldCapture =
        profile.priority === 'P0-MARKET' ||
        (
          result.status === 'FAIL' &&
          profile.width <= 2560 &&
          profile.height <= 1600
        );

      if (shouldCapture) {
        const localeDirectory = path.join(
          screenshotsRoot,
          locale.toLowerCase()
        );

        fs.mkdirSync(localeDirectory, { recursive: true });

        const screenshotPath = path.join(
          localeDirectory,
          `${profile.id}.png`
        );

        await page.screenshot({
          path: screenshotPath,
          fullPage: false,
          animations: 'disabled',
          timeout: 30000,
        });

        result.screenshot = screenshotPath;
      }

      console.log(
        `[${result.status}] ${profile.width}x${profile.height} ` +
        `| ${locale} ` +
        `| overflow=${result.document.horizontalOverflow} ` +
        `| escaped=${result.escapedElementCount} ` +
        `| overlaps=${result.overlaps.length}`
      );
    }
  }

  // First language: 200 viewport profiles.

  await runAllProfiles(initialLocale);

  // Switch using the application's actual language button.

  const languageButton = page.locator('.language-button').first();

  await expect(languageButton).toBeVisible();

  await languageButton.click();

  await expect.poll(
    async () => await readDirection(page),
    { timeout: 8000 }
  ).not.toBe(initialLocale);

  const alternateLocale = await readDirection(page);

  console.log(`\nAlternate direction: ${alternateLocale}`);

  // Second language: 200 viewport profiles.

  await runAllProfiles(alternateLocale);

  // Prepare detailed JSON report.

  const failedAudits = auditResults.filter(
    result => result.status === 'FAIL'
  );

  const issueCounts = {};

  for (const result of auditResults) {
    for (const issue of result.issues) {
      issueCounts[issue.type] = (issueCounts[issue.type] || 0) + 1;
    }
  }

  const report = {
    project: 'RUSHD AI',
    reportVersion: 1,
    generatedAt: new Date().toISOString(),
    baseURL: 'http://127.0.0.1:5173',

    profileCount: profiles.length,

    languageDirections: [
      initialLocale,
      alternateLocale,
    ],

    totalAudits: auditResults.length,
    passedAudits: auditResults.length - failedAudits.length,
    failedAudits: failedAudits.length,

    issueCounts,
    pageErrors,

    results: auditResults,
  };

  const reportPath = path.join(
    artifactsRoot,
    'responsive-audit.json'
  );

  fs.writeFileSync(
    reportPath,
    JSON.stringify(report, null, 2),
    'utf8'
  );

  console.log('\n========== AUDIT SUMMARY ==========');
  console.log(`Profiles: ${profiles.length}`);
  console.log(`Directions: 2`);
  console.log(`Total audits: ${report.totalAudits}`);
  console.log(`Passed: ${report.passedAudits}`);
  console.log(`Failed: ${report.failedAudits}`);
  console.log(`Page errors: ${pageErrors.length}`);
  console.log(`JSON report: ${reportPath}`);

  expect(pageErrors, 'JavaScript page errors detected.').toEqual([]);

  expect(
    failedAudits.map(result => ({
      profile: result.profile.id,
      locale: result.locale,
      issues: result.issues,
    })),
    'Responsive layout issues detected.'
  ).toEqual([]);
});