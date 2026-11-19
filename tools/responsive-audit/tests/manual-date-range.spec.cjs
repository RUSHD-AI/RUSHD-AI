const path = require('node:path');

const frontendRoot = path.resolve(__dirname, '../../../frontend');

const { test, expect } = require(
  require.resolve('@playwright/test', {
    paths: [frontendRoot],
  })
);

const API_BASE = 'http://127.0.0.1:8000';

test.describe('RUSHD AI - Manual Date Range QA', () => {
  test.setTimeout(120000);

  async function waitForDashboard(page) {
    const response = await page.goto('/', {
      waitUntil: 'domcontentloaded',
      timeout: 45000,
    });

    expect(response).not.toBeNull();
    expect(response.status()).toBe(200);

    await expect(page.locator('.ask-form')).toBeVisible({
      timeout: 60000,
    });

    await expect(page.locator('.metric-card')).toHaveCount(3, {
      timeout: 90000,
    });

    await expect(page.locator('.quarter-column')).toHaveCount(12, {
      timeout: 90000,
    });

    await expect(page.locator('.category-row')).toHaveCount(8, {
      timeout: 90000,
    });
  }

  function responseMatches(response, endpoint, startDate, endDate) {
    try {
      const url = new URL(response.url());

      return (
        url.pathname === endpoint &&
        url.searchParams.get('start_date') === startDate &&
        url.searchParams.get('end_date') === endDate &&
        response.request().method() === 'GET' &&
        response.status() === 200
      );
    } catch {
      return false;
    }
  }

  function unfilteredResponseMatches(response, endpoint) {
    try {
      const url = new URL(response.url());

      return (
        url.pathname === endpoint &&
        !url.searchParams.has('start_date') &&
        !url.searchParams.has('end_date') &&
        response.request().method() === 'GET' &&
        response.status() === 200
      );
    } catch {
      return false;
    }
  }

  async function selectYearPreset(page, year) {
    await page.locator('.date-range-trigger').click();

    const popover = page.locator('.date-picker-popover');
    await expect(popover).toBeVisible();

    await popover
      .locator('.date-picker-preset')
      .filter({ hasText: new RegExp(`^${year}$`) })
      .click();

    await expect(popover).toBeHidden();
  }

  async function applyFilteredSearch(page, startDate, endDate) {
    const orderPromise = page.waitForResponse(response =>
      responseMatches(
        response,
        '/api/analytics/orders',
        startDate,
        endDate
      )
    );

    const quarterPromise = page.waitForResponse(response =>
      responseMatches(
        response,
        '/api/analytics/spending-by-quarter',
        startDate,
        endDate
      )
    );

    const categoryPromise = page.waitForResponse(response => {
      if (!responseMatches(
        response,
        '/api/analytics/top-categories',
        startDate,
        endDate
      )) {
        return false;
      }

      return new URL(response.url()).searchParams.get('limit') === '8';
    });

    await page.locator('.date-form button[type="submit"]').click();

    const [orders, quarterly, categories] = await Promise.all([
      orderPromise,
      quarterPromise,
      categoryPromise,
    ]);

    return {
      orders: await orders.json(),
      quarterly: await quarterly.json(),
      categories: await categories.json(),
    };
  }

  async function applyUnfilteredSearch(page) {
    const orderPromise = page.waitForResponse(response =>
      unfilteredResponseMatches(response, '/api/analytics/orders')
    );

    const quarterPromise = page.waitForResponse(response =>
      unfilteredResponseMatches(
        response,
        '/api/analytics/spending-by-quarter'
      )
    );

    const categoryPromise = page.waitForResponse(response => {
      if (!unfilteredResponseMatches(
        response,
        '/api/analytics/top-categories'
      )) {
        return false;
      }

      return new URL(response.url()).searchParams.get('limit') === '8';
    });

    await page.locator('.date-form button[type="submit"]').click();

    const [orders, quarterly, categories] = await Promise.all([
      orderPromise,
      quarterPromise,
      categoryPromise,
    ]);

    return {
      orders: await orders.json(),
      quarterly: await quarterly.json(),
      categories: await categories.json(),
    };
  }

  function numericText(value) {
    return String(value || '').replace(/[^\d]/g, '');
  }

  // ----------------------------------------------------------
  // TEST 1: SELECT TWO INDIVIDUAL DAYS
  // ----------------------------------------------------------

  test('01 - Selecting June 1 to June 15 applies the exact manual date range', async ({ page }) => {
    await waitForDashboard(page);

    await page.locator('.date-range-trigger').click();

    const popover = page.locator('.date-picker-popover');

    await expect(popover).toBeVisible();

    const firstDay = popover.locator(
      '.rdp-day_button[aria-label="Monday, 1 June 2015"]'
    );

    const lastDay = popover.locator(
      '.rdp-day_button[aria-label="Monday, 15 June 2015"]'
    );

    await expect(firstDay).toHaveCount(1);
    await expect(lastDay).toHaveCount(1);

    const applyPeriod = popover.locator(
      '.date-picker-action-apply'
    );

    await expect(applyPeriod).toBeDisabled();

    // Choose the beginning of the range.
    await firstDay.click();

    // A single date must not enable the Apply period button.
    await expect(applyPeriod).toBeDisabled();

    // Choose the end of the range.
    await lastDay.click();

    await expect(applyPeriod).toBeEnabled();

    const summary = popover.locator(
      '.date-picker-selection-summary'
    );

    await expect(summary).toContainText('01 Jun 2015');
    await expect(summary).toContainText('15 Jun 2015');

    // Apply the date selection to the picker.
    await applyPeriod.click();

    await expect(popover).toBeHidden();

    const trigger = page.locator('.date-range-trigger');

    await expect(trigger).toContainText('01 Jun 2015');
    await expect(trigger).toContainText('15 Jun 2015');

    // Obtain an independent reference directly from the API.
    const referenceResponses = await Promise.all([
      page.request.get(
        `${API_BASE}/api/analytics/orders?start_date=2015-06-01&end_date=2015-06-15`
      ),

      page.request.get(
        `${API_BASE}/api/analytics/spending-by-quarter?start_date=2015-06-01&end_date=2015-06-15`
      ),

      page.request.get(
        `${API_BASE}/api/analytics/top-categories?start_date=2015-06-01&end_date=2015-06-15&limit=8`
      ),
    ]);

    for (const response of referenceResponses) {
      expect(response.status()).toBe(200);
    }

    const expected = {
      orders: await referenceResponses[0].json(),
      quarterly: await referenceResponses[1].json(),
      categories: await referenceResponses[2].json(),
    };

    // Submit the date range through the actual dashboard form.
    const actual = await applyFilteredSearch(
      page,
      '2015-06-01',
      '2015-06-15'
    );

    expect(actual.orders.order_count)
      .toBe(expected.orders.order_count);

    expect(actual.orders.line_item_count)
      .toBe(expected.orders.line_item_count);

    expect(actual.quarterly.quarters)
      .toEqual(expected.quarterly.quarters);

    expect(actual.categories.categories)
      .toEqual(expected.categories.categories);

    // Verify the visible UI reflects the API response.
    const uiOrders = numericText(
      await page.locator('.order-result-primary strong').innerText()
    );

    const uiItems = numericText(
      await page.locator('.order-result-secondary strong').innerText()
    );

    expect(uiOrders).toBe(String(expected.orders.order_count));
    expect(uiItems).toBe(String(expected.orders.line_item_count));

    await expect(
      page.locator('.order-result-primary small')
    ).toContainText('2015-06-01');

    await expect(
      page.locator('.order-result-primary small')
    ).toContainText('2015-06-15');

    await expect(
      page.locator('.quarter-column')
    ).toHaveCount(expected.quarterly.quarters.length);

    await expect(
      page.locator('.category-row')
    ).toHaveCount(expected.categories.categories.length);
  });

  // ----------------------------------------------------------
  // TEST 2: CLEAR MANUALLY SELECTED RANGE
  // ----------------------------------------------------------

  test('02 - Clear dates resets the picker and restores all-data analytics', async ({ page }) => {
    await waitForDashboard(page);

    // Establish a filtered state first.
    await selectYearPreset(page, 2015);

    await applyFilteredSearch(
      page,
      '2015-01-01',
      '2015-12-31'
    );

    await expect(page.locator('.quarter-column')).toHaveCount(2);

    // Open the date picker and clear the current selection.
    await page.locator('.date-range-trigger').click();

    const popover = page.locator('.date-picker-popover');

    await expect(popover).toBeVisible();

    await popover.locator('.date-picker-action-clear').click();

    await expect(
      popover.locator('.date-picker-action-apply')
    ).toBeDisabled();

    await expect(popover).toContainText('Clear dates');

    await popover.locator('.date-picker-close').click();

    await expect(popover).toBeHidden();

    const trigger = page.locator('.date-range-trigger');

    await expect(trigger).toContainText('Choose start date');
    await expect(trigger).toContainText('Choose end date');

    // Submit the now-unfiltered form.
    const restored = await applyUnfilteredSearch(page);

    expect(restored.orders.order_count).toBe(204157);
    expect(restored.orders.line_item_count).toBe(345988);

    expect(restored.quarterly.quarters.length).toBe(12);
    expect(restored.categories.categories.length).toBe(8);

    await expect(page.locator('.quarter-column')).toHaveCount(12);
    await expect(page.locator('.category-row')).toHaveCount(8);

    expect(
      numericText(
        await page.locator('.order-result-primary strong').innerText()
      )
    ).toBe('204157');

    expect(
      numericText(
        await page.locator('.order-result-secondary strong').innerText()
      )
    ).toBe('345988');

    await expect(
      page.locator('.order-result-primary small')
    ).toContainText('Across all available dates');
  });

});