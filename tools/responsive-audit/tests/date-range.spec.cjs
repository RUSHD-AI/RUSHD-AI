const path = require('node:path');

const frontendRoot = path.resolve(__dirname, '../../../frontend');

const { test, expect } = require(
  require.resolve('@playwright/test', {
    paths: [frontendRoot],
  })
);

const API_BASE = 'http://127.0.0.1:8000';

test.describe('RUSHD AI - Date Range Functional QA', () => {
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
    const trigger = page.locator('.date-range-trigger');

    await trigger.click();

    const popover = page.locator('.date-picker-popover');

    await expect(popover).toBeVisible();

    const preset = popover
      .locator('.date-picker-preset')
      .filter({ hasText: new RegExp(`^${year}$`) });

    await expect(preset).toHaveCount(1);

    await preset.click();

    await expect(popover).toBeHidden();

    await expect(trigger).toContainText(String(year));
  }

  async function waitForFilteredAnalytics(page, startDate, endDate) {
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

    const [orderResponse, quarterResponse, categoryResponse] =
      await Promise.all([
        orderPromise,
        quarterPromise,
        categoryPromise,
      ]);

    return {
      orders: await orderResponse.json(),
      quarterly: await quarterResponse.json(),
      categories: await categoryResponse.json(),
    };
  }

  async function waitForUnfilteredAnalytics(page) {
    const orderPromise = page.waitForResponse(response =>
      unfilteredResponseMatches(
        response,
        '/api/analytics/orders'
      )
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

    const [orderResponse, quarterResponse, categoryResponse] =
      await Promise.all([
        orderPromise,
        quarterPromise,
        categoryPromise,
      ]);

    return {
      orders: await orderResponse.json(),
      quarterly: await quarterResponse.json(),
      categories: await categoryResponse.json(),
    };
  }

  function numericText(value) {
    return String(value || '').replace(/[^\d]/g, '');
  }

  // ----------------------------------------------------------
  // TEST 1: CALENDAR OPEN, PRESETS, KEYBOARD CLOSE
  // ----------------------------------------------------------

  test('01 - Calendar opens, exposes presets, and closes with Escape', async ({ page }) => {
    await waitForDashboard(page);

    const trigger = page.locator('.date-range-trigger');
    const popover = page.locator('.date-picker-popover');

    await expect(trigger).toHaveAttribute('aria-expanded', 'false');

    await trigger.click();

    await expect(trigger).toHaveAttribute('aria-expanded', 'true');
    await expect(popover).toBeVisible();

    await expect(
      popover.locator('.date-picker-preset')
    ).toHaveCount(5);

    await expect(
      popover.locator('.date-picker-preset-all')
    ).toContainText('All available data');

    for (const year of ['2012', '2013', '2014', '2015']) {
      await expect(
        popover.locator('.date-picker-preset').filter({
          hasText: new RegExp(`^${year}$`),
        })
      ).toHaveCount(1);
    }

    await expect(
      popover.locator('.date-picker-action-apply')
    ).toBeDisabled();

    await page.keyboard.press('Escape');

    await expect(popover).toBeHidden();
    await expect(trigger).toHaveAttribute('aria-expanded', 'false');
  });

  // ----------------------------------------------------------
  // TEST 2: APPLY 2015 PERIOD AND VERIFY API CONSISTENCY
  // ----------------------------------------------------------

  test('02 - Applying 2015 updates orders, quarters, and categories consistently with API', async ({ page }) => {
    await waitForDashboard(page);

    await selectYearPreset(page, 2015);

    const expectedResponses = await Promise.all([
      page.request.get(
        `${API_BASE}/api/analytics/orders?start_date=2015-01-01&end_date=2015-12-31`
      ),

      page.request.get(
        `${API_BASE}/api/analytics/spending-by-quarter?start_date=2015-01-01&end_date=2015-12-31`
      ),

      page.request.get(
        `${API_BASE}/api/analytics/top-categories?start_date=2015-01-01&end_date=2015-12-31&limit=8`
      ),
    ]);

    for (const response of expectedResponses) {
      expect(response.status()).toBe(200);
    }

    const expected = {
      orders: await expectedResponses[0].json(),
      quarterly: await expectedResponses[1].json(),
      categories: await expectedResponses[2].json(),
    };

    const actual = await waitForFilteredAnalytics(
      page,
      '2015-01-01',
      '2015-12-31'
    );

    expect(actual.orders.order_count).toBe(expected.orders.order_count);
    expect(actual.orders.line_item_count).toBe(expected.orders.line_item_count);

    expect(actual.quarterly.quarters.length)
      .toBe(expected.quarterly.quarters.length);

    expect(actual.categories.categories.length)
      .toBe(expected.categories.categories.length);

    await expect(
      page.locator('.quarter-column')
    ).toHaveCount(expected.quarterly.quarters.length);

    await expect(
      page.locator('.category-row')
    ).toHaveCount(expected.categories.categories.length);

    const uiOrderCount = numericText(
      await page.locator('.order-result-primary strong').innerText()
    );

    const uiLineItems = numericText(
      await page.locator('.order-result-secondary strong').innerText()
    );

    expect(uiOrderCount).toBe(String(expected.orders.order_count));
    expect(uiLineItems).toBe(String(expected.orders.line_item_count));

    await expect(
      page.locator('.order-result-primary small')
    ).toContainText('2015');
  });

  // ----------------------------------------------------------
  // TEST 3: RESTORE ALL AVAILABLE DATA
  // ----------------------------------------------------------

  test('03 - All available data preset restores the complete analytics period', async ({ page }) => {
    await waitForDashboard(page);

    await selectYearPreset(page, 2015);

    await waitForFilteredAnalytics(
      page,
      '2015-01-01',
      '2015-12-31'
    );

    await expect(page.locator('.quarter-column')).toHaveCount(2);

    await page.locator('.date-range-trigger').click();

    const popover = page.locator('.date-picker-popover');

    await expect(popover).toBeVisible();

    await popover.locator('.date-picker-preset-all').click();

    await expect(popover).toBeHidden();

    await expect(
      page.locator('.date-range-trigger')
    ).toContainText('Choose start date');

    await expect(
      page.locator('.date-range-trigger')
    ).toContainText('Choose end date');

    const restored = await waitForUnfilteredAnalytics(page);

    expect(restored.orders.order_count).toBe(204157);
    expect(restored.orders.line_item_count).toBe(345988);

    expect(restored.quarterly.quarters.length).toBe(12);
    expect(restored.categories.categories.length).toBe(8);

    await expect(page.locator('.quarter-column')).toHaveCount(12);
    await expect(page.locator('.category-row')).toHaveCount(8);

    const uiOrderCount = numericText(
      await page.locator('.order-result-primary strong').innerText()
    );

    const uiLineItems = numericText(
      await page.locator('.order-result-secondary strong').innerText()
    );

    expect(uiOrderCount).toBe('204157');
    expect(uiLineItems).toBe('345988');
  });

  // ----------------------------------------------------------
  // TEST 4: ARABIC CALENDAR
  // ----------------------------------------------------------

  test('04 - Calendar labels and direction switch correctly to Arabic', async ({ page }) => {
    await waitForDashboard(page);

    await page.locator('.language-button').click();

    await expect(page.locator('html')).toHaveAttribute('lang', 'ar');
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');

    const picker = page.locator('.date-range-picker');

    await expect(picker).toHaveAttribute('dir', 'rtl');

    await picker.locator('.date-range-trigger').click();

    const popover = page.locator('.date-picker-popover');

    await expect(popover).toBeVisible();

    await expect(popover).toContainText('اختر فترة التحليل');
    await expect(popover).toContainText('فترات سريعة');

    await expect(
      popover.locator('.date-picker-preset-all')
    ).toContainText('كل الفترة');

    await expect(
      popover.getByRole('button', {
        name: 'تطبيق الفترة',
        exact: true,
      })
    ).toBeDisabled();

    await expect(
      popover.getByRole('button', {
        name: 'إغلاق التقويم',
        exact: true,
      })
    ).toBeVisible();

    await popover.getByRole('button', {
      name: 'إغلاق التقويم',
      exact: true,
    }).click();

    await expect(popover).toBeHidden();
  });

});