const path = require('node:path');

const frontendRoot = path.resolve(__dirname, '../../../frontend');

const { test, expect } = require(
  require.resolve('@playwright/test', {
    paths: [frontendRoot],
  })
);

test.describe('RUSHD AI - Functional UI QA', () => {
  test.setTimeout(120000);

  async function waitForDashboard(page) {
    const response = await page.goto('/', {
      waitUntil: 'domcontentloaded',
      timeout: 45000,
    });

    expect(response, 'Frontend should respond').not.toBeNull();
    expect(response.status()).toBe(200);

    await expect(page.locator('.ask-form')).toBeVisible({
      timeout: 60000,
    });

    // Wait for actual API-backed dashboard content, not a fixed delay.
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

  async function submitQuestion(page, question, expectedAnswerCount = 1) {
    const input = page.locator('.ask-form input');
    const submit = page.locator('.ask-form button[type="submit"]');

    await input.fill(question);

    await expect(submit).toBeEnabled();

    await submit.click();

    await expect(
      page.locator('.conversation-assistant-message')
    ).toHaveCount(expectedAnswerCount, {
      timeout: 90000,
    });

    await expect(
      page.locator('.conversation-user-message')
    ).toHaveCount(expectedAnswerCount, {
      timeout: 30000,
    });
  }

  function latestAnswer(page) {
    return page
      .locator('.conversation-assistant-message')
      .first()
      .locator('.answer-text');
  }

  // ----------------------------------------------------------
  // TEST 1: DASHBOARD DATA
  // ----------------------------------------------------------

  test('01 - Dashboard renders all API-backed analytics', async ({ page }) => {
    const pageErrors = [];
    const failedApiResponses = [];

    page.on('pageerror', error => {
      pageErrors.push(error.message);
    });

    page.on('response', response => {
      if (
        response.url().includes('/api/') &&
        !response.ok()
      ) {
        failedApiResponses.push({
          url: response.url(),
          status: response.status(),
        });
      }
    });

    await waitForDashboard(page);

    await expect(page.locator('.metric-card').nth(0))
      .toContainText('346,018');

    await expect(page.locator('.metric-card').nth(1))
      .toContainText('200,533');

    await expect(page.locator('.metric-card').nth(2))
      .toContainText('151.2B');

    await expect(page.locator('.quarter-chart')).toBeVisible();
    await expect(page.locator('.categories-panel')).toBeVisible();
    await expect(page.locator('.insight-grid')).toBeVisible();
    await expect(page.locator('.explorer-panel')).toBeVisible();

    expect(failedApiResponses).toEqual([]);
    expect(pageErrors).toEqual([]);
  });

  // ----------------------------------------------------------
  // TEST 2: ENGLISH AI QUESTION
  // ----------------------------------------------------------

  test('02 - English highest-spending question returns the correct answer', async ({ page }) => {
    await waitForDashboard(page);

    await submitQuestion(
      page,
      'What is the highest spending quarter?'
    );

    const answer = latestAnswer(page);

    await expect(answer).toContainText('highest-spending quarter');
    await expect(answer).toContainText('Q2 2015');

    await expect(
      page.locator('.conversation-thread')
    ).toContainText('What is the highest spending quarter?');

    const storedId = await page.evaluate(() => (
      sessionStorage.getItem('rushd_ai_conversation_id')
    ));

    expect(storedId).toMatch(
      /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
    );
  });

  // ----------------------------------------------------------
  // TEST 3: FOLLOW-UP CONTEXT
  // ----------------------------------------------------------

  test('03 - Follow-up question retains the previous quarter context', async ({ page }) => {
    await waitForDashboard(page);

    await submitQuestion(
      page,
      'What is the highest spending quarter?'
    );

    await submitQuestion(
      page,
      'How many orders were there?',
      2
    );

    await expect(
      latestAnswer(page)
    ).toContainText('21,510');

    await expect(
      latestAnswer(page)
    ).toContainText('purchase orders');

    await expect(
      page.locator('.conversation-assistant-message')
    ).toHaveCount(2);

    await expect(
      page.locator('.conversation-user-message')
    ).toHaveCount(2);
  });

  // ----------------------------------------------------------
  // TEST 4: ARABIC TRANSLATION
  // ----------------------------------------------------------

  test('04 - Arabic question receives Arabic UI-rendered answer', async ({ page }) => {
    await waitForDashboard(page);

    await page.locator('.language-button').click();

    await expect(page.locator('html')).toHaveAttribute('lang', 'ar');
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');

    await submitQuestion(
      page,
      'ما هو أعلى ربع من حيث الإنفاق؟'
    );

    const answer = latestAnswer(page);

    await expect(answer).toContainText('أعلى ربع من حيث الإنفاق');
    await expect(answer).toContainText('Q2');

    // Known source-level spacing issue under verification.
    const answerText = await answer.innerText();

    expect(answerText).not.toContain('إنفاقمسجل');
  });

  // ----------------------------------------------------------
  // TEST 5: SELECTED QUARTER CONTEXT
  // ----------------------------------------------------------

  test('05 - Selecting a quarter passes its context to RUSHD AI', async ({ page }) => {
    await waitForDashboard(page);

    const quarter = page.locator(
      '.quarter-column[aria-label^="Q2 2015:"]'
    );

    await expect(quarter).toHaveCount(1);

    await quarter.click();

    await expect(page.locator('.ask-context')).toBeVisible();
    await expect(page.locator('.ask-context')).toContainText('Q2 2015');

    await submitQuestion(
      page,
      'How many orders were there?'
    );

    const answer = latestAnswer(page);

    await expect(answer).toContainText('21,510');
    await expect(answer).toContainText('38,477');

    const answerText = await answer.innerText();

    expect(answerText).not.toMatch(/ordersand/i);
    expect(answerText).not.toMatch(/recordedspending/i);
    expect(answerText).not.toMatch(/of(?:\$|[0-9])/i);

    await expect(page.locator('.ask-context')).toHaveCount(0);
  });

  // ----------------------------------------------------------
  // TEST 6: SELECTED CATEGORY CONTEXT
  // ----------------------------------------------------------

  test('06 - Selecting a category passes its context to RUSHD AI', async ({ page }) => {
    await waitForDashboard(page);

    const firstCategory = page.locator('.category-row').first();

    const categoryName = (
      await firstCategory.locator('.category-name').innerText()
    ).trim();

    expect(categoryName.length).toBeGreaterThan(0);

    await firstCategory.click();

    await expect(page.locator('.ask-context')).toBeVisible();
    await expect(page.locator('.ask-context')).toContainText(categoryName);

    await submitQuestion(
      page,
      `Show details for category ${categoryName}`
    );

    const answer = latestAnswer(page);

    await expect(answer).toContainText(categoryName);
    await expect(answer).toContainText('12,776');

    const answerText = await answer.innerText();

    expect(answerText).not.toMatch(/recordedspending/i);
  });

  // ----------------------------------------------------------
  // TEST 7: NEW CONVERSATION RESET
  // ----------------------------------------------------------

  test('07 - New conversation clears messages and browser session state', async ({ page }) => {
    await waitForDashboard(page);

    await submitQuestion(
      page,
      'Show procurement overview'
    );

    await expect(
      page.locator('.ask-new-conversation')
    ).toBeEnabled();

    await expect.poll(
      () => page.evaluate(() => (
        sessionStorage.getItem('rushd_ai_conversation_id')
      )),
      { timeout: 15000 }
    ).not.toBeNull();

    await page.locator('.ask-new-conversation').click();

    await expect(
      page.locator('.conversation-user-message')
    ).toHaveCount(0);

    await expect(
      page.locator('.conversation-assistant-message')
    ).toHaveCount(0);

    await expect(
      page.locator('.ask-form input')
    ).toHaveValue('');

    await expect(
      page.locator('.ask-new-conversation')
    ).toBeDisabled();

    await expect.poll(
      () => page.evaluate(() => ({
        id: sessionStorage.getItem('rushd_ai_conversation_id'),
        messages: sessionStorage.getItem('rushd_ai_conversation_messages'),
      })),
      { timeout: 15000 }
    ).toEqual({
      id: null,
      messages: null,
    });
  });

  // ----------------------------------------------------------
  // TEST 8: RESTORE CONVERSATION AFTER RELOAD
  // ----------------------------------------------------------

  test('08 - Existing conversation is restored after page reload', async ({ page }) => {
    await waitForDashboard(page);

    await submitQuestion(
      page,
      'What is the highest spending quarter?'
    );

    const originalId = await page.evaluate(() => (
      sessionStorage.getItem('rushd_ai_conversation_id')
    ));

    expect(originalId).toBeTruthy();

    await page.reload({
      waitUntil: 'domcontentloaded',
      timeout: 45000,
    });

    await expect(page.locator('.metric-card')).toHaveCount(3, {
      timeout: 90000,
    });

    await expect(
      page.locator('.conversation-user-message')
    ).toHaveCount(1, {
      timeout: 90000,
    });

    await expect(
      page.locator('.conversation-assistant-message')
    ).toHaveCount(1, {
      timeout: 90000,
    });

    await expect(latestAnswer(page)).toContainText('Q2 2015');

    const restoredId = await page.evaluate(() => (
      sessionStorage.getItem('rushd_ai_conversation_id')
    ));

    expect(restoredId).toBe(originalId);
  });

  // ----------------------------------------------------------
  // TEST 9: QUICK QUESTION PROMPT
  // ----------------------------------------------------------

  test('09 - Quick question prompt fills the input without submitting', async ({ page }) => {
    await waitForDashboard(page);

    const prompt = 'Which quarter had the highest spending?';

    await page.getByRole('button', {
      name: prompt,
      exact: true,
    }).click();

    await expect(
      page.locator('.ask-form input')
    ).toHaveValue(prompt);

    await expect(
      page.locator('.conversation-user-message')
    ).toHaveCount(0);

    await expect(
      page.locator('.conversation-assistant-message')
    ).toHaveCount(0);
  });

});