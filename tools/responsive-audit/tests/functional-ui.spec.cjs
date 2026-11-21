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
      .toContainText('204,157');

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

    const plannerBadge = page
      .locator('.conversation-assistant-message')
      .first()
      .locator('.planner-badge');

    await expect(plannerBadge).toHaveText('Rules-based planner');

    await expect(
      page.locator('.conversation-assistant-message').first().locator('.answer-footnote')
    ).toContainText('Question planner: Rules-based planner');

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
    ).toContainText('21,605');

    await expect(
      latestAnswer(page)
    ).toContainText('distinct procurement identities');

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
  // ----------------------------------------------------------
  // TEST 4B: ARABIC OLLAMA PLANNER BADGE
  // ----------------------------------------------------------

  test('04B - Arabic rules-based planner source is displayed in RTL UI', async ({ page }) => {
    await waitForDashboard(page);

    await page.locator('.language-button').click();

    await expect(page.locator('html')).toHaveAttribute('lang', 'ar');
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');

    await submitQuestion(
      page,
      'ما أكثر فئات المشتريات تكرارًا في البيانات؟'
    );

    const assistantMessage = page
      .locator('.conversation-assistant-message')
      .first();

    await expect(assistantMessage.locator('.planner-badge'))
      .toHaveText('تحليل مستند إلى قواعد', { timeout: 90000 });

    await expect(assistantMessage.locator('.answer-footnote'))
      .toContainText('مصدر تحليل السؤال: تحليل مستند إلى قواعد', { timeout: 90000 });
  });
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

    await expect(answer).toContainText('21,605');
    await expect(answer).toContainText('38,469');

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

// ----------------------------------------------------------
// TEST 10: PROCUREMENT INSIGHTS REPORT - ENGLISH AND ARABIC
// ----------------------------------------------------------

test('10 - Procurement insights report renders in English and Arabic', async ({ page }) => {
  await waitForDashboard(page);

  const report = {
    summary: {
      total_records: 346018,
      total_orders: 204157,
      total_line_items: 345988,
      positive_spending: 151415356529.76,
      negative_amounts_total: -171776031.56,
      net_recorded_amount: 151243580498.20,
      earliest_creation_date: '2012-07-02T00:00:00',
      latest_creation_date: '2015-06-30T00:00:00',
    },
    supplier_analysis: {
      supplier_count: 25239,
      valid_supplier_records: 345982,
      records_excluded_from_supplier_analysis: 36,
      positive_spending: 151412037536.85,
      negative_amounts_total: -171000000,
      net_recorded_amount: 151241037536.85,
      top_10_positive_spending_share_pct: 41.35,
      top_suppliers: [
        {
          supplier_code: 1029823,
          supplier_name: 'Health Net Community Solutions, Inc.',
          record_count: 61,
          order_count: 7,
          line_items: 61,
          positive_spending: 13587059000.06,
          negative_amounts_total: 0,
          net_recorded_amount: 13587059000.06,
        },
        {
          supplier_code: 1087520,
          supplier_name: 'L.A. Care Health Plan',
          record_count: 22,
          order_count: 2,
          line_items: 22,
          positive_spending: 11160129000.04,
          negative_amounts_total: 0,
          net_recorded_amount: 11160129000.04,
        },
      ],
    },
    top_departments: [
      {
        department: 'Health Care Services, Department of',
        record_count: 2862,
        order_count: 1636,
        line_items: 2862,
        positive_spending: 99786585929.03,
        negative_amounts_total: -27235192.61,
        net_recorded_amount: 99759350736.42,
      },
    ],
    top_categories: [
      {
        category: 'Public health administration',
        line_items: 4204,
        order_count: 2486,
        total_spending: 105943673912.85,
      },
    ],
    quarterly_trend: [
      {
        year: 2015,
        quarter: 1,
        total_spending: 8289285224.84,
        order_count: 14732,
        line_items: 24650,
        change_amount: null,
        change_pct: null,
      },
      {
        year: 2015,
        quarter: 2,
        total_spending: 28804820727.65,
        order_count: 21605,
        line_items: 38469,
        change_amount: 20515535502.81,
        change_pct: 247.49,
      },
    ],
    highlights: {
      highest_net_recorded_quarter: {
        year: 2015,
        quarter: 2,
        total_spending: 28804820727.65,
        change_pct: 247.49,
      },
      largest_quarterly_increase: {
        year: 2013,
        quarter: 1,
        total_spending: 25788088561.68,
        change_pct: 467.43,
      },
      largest_quarterly_decrease: {
        year: 2014,
        quarter: 3,
        total_spending: 5937650423.76,
        change_pct: -61.98,
      },
    },
    data_quality: {
      priced_records: 345988,
      missing_amount_records: 30,
      positive_records: 337031,
      negative_records: 1438,
      zero_records: 7519,
    },
    methodology: {
      date_field: 'Creation_Date_BSON',
      order_identity_fields: [
        'Purchase Order Number',
        'Supplier Code',
        'Department Name',
      ],
      supplier_identity_field: 'Supplier Code',
      supplier_ranking_metric: 'positive_recorded_amount',
      department_ranking_metric: 'positive_recorded_amount',
      category_ranking_metric: 'net_recorded_amount',
      quarterly_metric: 'net_recorded_amount',
    },
  };

  const serverMessages = [];
  const answer = 'A deterministic procurement insights report was calculated.';

  await page.route('**/api/ask', async (route) => {
    if (route.request().method() !== 'POST') {
      await route.continue();
      return;
    }

    const requestBody = route.request().postDataJSON();
    serverMessages.push({ role: 'user', content: requestBody.question });
    serverMessages.push({ role: 'assistant', content: answer });

    const origin = route.request().headers().origin || 'http://127.0.0.1:5173';

    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      headers: {
        'access-control-allow-origin': origin,
        'access-control-allow-credentials': 'true',
      },
      body: JSON.stringify({
        answer,
        intent: 'procurement_insights',
        planner: 'rules',
        data: report,
        conversation_id: 'b34d971f-0baf-4f6f-8d50-3a8e4a3e50f1',
        turn_count: 1,
        messages: serverMessages,
      }),
    });
  });

  await page.route('**/api/conversations/**', async (route) => {
    if (route.request().method() !== 'GET') {
      await route.continue();
      return;
    }

    const origin = route.request().headers().origin || 'http://127.0.0.1:5173';

    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      headers: {
        'access-control-allow-origin': origin,
        'access-control-allow-credentials': 'true',
      },
      body: JSON.stringify({
        conversation_id: 'b34d971f-0baf-4f6f-8d50-3a8e4a3e50f1',
        messages: serverMessages,
      }),
    });
  });

  await submitQuestion(
    page,
    'What patterns stand out in procurement data?'
  );

  const assistant = page.locator('.conversation-assistant-message').first();
  const answerText = assistant.locator('p.answer-text');
  const insightReport = assistant.locator('.answer-insights');

  await expect(answerText).toContainText('California public procurement data');
  await expect(answerText).toContainText('not Saudi government procurement data');
  await expect(insightReport).toBeVisible();
  await expect(insightReport).toContainText('346,018');
  await expect(insightReport).toContainText('204,157');
  await expect(insightReport).toContainText('41.35%');
  await expect(insightReport).toContainText('Health Net Community Solutions, Inc.');
  await expect(insightReport).toContainText('Health Care Services, Department of');
  await expect(insightReport).toContainText('Public health administration');
  await expect(insightReport).toContainText('Q2 2015');
  await expect(insightReport).toContainText('Financial data quality');

  await page.locator('.language-button').click();

  await expect(page.locator('html')).toHaveAttribute('lang', 'ar');
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect(answerText).toContainText('كاليفورنيا');
  await expect(answerText).toContainText('ليست بيانات المشتريات الحكومية السعودية');
  await expect(insightReport).toContainText('تحليل الموردين');
  await expect(insightReport).toContainText('حصة أكبر 10 موردين');
  await expect(insightReport).toContainText('Health Care Services, Department of');
  await expect(insightReport).toContainText('جودة البيانات المالية');
});



  test('11 - Explainability panel renders bilingually and restores from server history', async ({ page }) => {
    await waitForDashboard(page)

    const explanation = {
      version: '1.0',
      question_interpretation: {
        question: 'Show procurement overview',
        effective_intent: 'overview',
        context_applied: false,
        context_source: 'none',
      },
      analysis_plan: {
        effective_intent: 'overview',
        planner_source: 'rules',
        plan_origin: 'planner',
        date_range: null,
        applied_filters: {},
      },
      data_provenance: {
        source_type: 'mongodb_collection',
        database: 'procurement_ai',
        collection: 'procurements',
        date_field: null,
        amount_field: 'Total_Price_Cleaned_BSON',
        order_identity_fields: [
          'Purchase Order Number',
          'Supplier Code',
          'Department Name',
        ],
        category_field_priority: [],
        item_name_field: null,
      },
      evidence: [
        { metric: 'procurement_records', value: 346018, unit: 'records', source_path: 'total_records' },
        { metric: 'line_items', value: 345988, unit: 'line_items', source_path: 'total_line_items' },
        { metric: 'distinct_procurement_identities', value: 204157, unit: 'identities', source_path: 'total_orders' },
        { metric: 'total_recorded_spending', value: 151243580498.2, unit: 'currency_amount', source_path: 'total_spending' },
      ],
      result_explanation: {
        method_code: 'dataset_overview',
        primary_metric: 'total_recorded_spending_and_dataset_counts',
        order_identity_fields: [
          'Purchase Order Number',
          'Supplier Code',
          'Department Name',
        ],
      },
      recommendations: [],
      limitations: ['recorded_spending_is_not_a_savings_estimate'],
    }

    const conversationId = 'b34d971f-0baf-4f6f-8d50-3a8e4a3e50f1'
    const answer = 'Procurement overview returned.'
    const data = {
      total_records: 346018,
      total_line_items: 345988,
      total_orders: 204157,
      total_spending: 151243580498.2,
    }
    const serverMessages = []

    await page.route('**/api/ask', async (route) => {
      if (route.request().method() !== 'POST') {
        await route.continue()
        return
      }

      const requestBody = route.request().postDataJSON()
      serverMessages.push(
        { role: 'user', content: requestBody.question },
        {
          role: 'assistant',
          content: answer,
          intent: 'overview',
          explainability: explanation,
        },
      )

      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          question: requestBody.question,
          intent: 'overview',
          planner: 'rules',
          answer,
          data,
          explainability: explanation,
          conversation_id: conversationId,
          turn_count: 1,
          messages: serverMessages,
        }),
      })
    })

    await page.route('**/api/conversations/**', async (route) => {
      if (route.request().method() !== 'GET') {
        await route.continue()
        return
      }

      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          conversation_id: conversationId,
          messages: serverMessages,
        }),
      })
    })

    await submitQuestion(page, 'Show procurement overview')

    const assistant = page.locator('.conversation-assistant-message').first()
    const panel = assistant.locator('.explainability-panel')

    await expect(panel).toBeVisible()
    await expect(panel.locator(':scope > summary')).toContainText('How RUSHD reached this result')
    await panel.locator(':scope > summary').click()
    await expect(panel).toContainText('Procurement records')
    await expect(panel).toContainText('346,018')
    await expect(panel).toContainText('Data source and fields')
    await expect(panel).toContainText('procurements')

    const missionStages = panel.locator('.xai-mission-stage')
    await expect(missionStages).toHaveCount(6)
    await expect(missionStages.nth(0)).toContainText('USER QUESTION')
    await expect(missionStages.nth(5)).toContainText('FINAL RESULT')
    await expect(missionStages.nth(0).locator('.xai-stage-details')).toBeVisible()

    await page.locator('.language-button').click()
    await expect(page.locator('html')).toHaveAttribute('lang', 'ar')
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
    await expect(panel.locator(':scope > summary')).toContainText('\u0643\u064a\u0641 \u062a\u0648\u0635\u0644 RUSHD')
    await expect(panel).toContainText('\u0633\u062c\u0644\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a')
    await expect(panel).toContainText('\u0645\u0635\u062f\u0631 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u0648\u0627\u0644\u062d\u0642\u0648\u0644')
    await expect(missionStages.nth(0)).toContainText('\u0633\u0624\u0627\u0644 \u0627\u0644\u0645\u0633\u062a\u062e\u062f\u0645')

    // Remove the local rich-result cache to verify server-history restoration.
    await page.evaluate(() => {
      sessionStorage.removeItem('rushd_ai_conversation_messages')
    })

    await page.reload({ waitUntil: 'domcontentloaded', timeout: 45000 })

    const restoredAssistant = page.locator('.conversation-assistant-message').first()
    const restoredPanel = restoredAssistant.locator('.explainability-panel')

    await expect(restoredAssistant).toBeVisible({ timeout: 90000 })
    await expect(restoredPanel).toBeVisible({ timeout: 30000 })
    await expect(restoredPanel.locator(':scope > summary')).toContainText('How RUSHD reached this result')
    await restoredPanel.locator(':scope > summary').click()
    await expect(restoredPanel).toContainText('346,018')
    await expect(restoredPanel).toContainText('procurements')
  })


  test('12 - Explainability translates spending ranking labels in English and Arabic', async ({ page }) => {
    await waitForDashboard(page)

    const conversationId = 'f47d8e31-22ae-4e59-9d1a-87d0e5b4c612'
    const answer = 'Categories ranked by recorded spending.'
    const explanation = {
      version: '1.0',
      question_interpretation: {
        question: 'Show categories ranked by total spending',
        effective_intent: 'top_categories',
        context_applied: false,
        context_source: 'none',
      },
      analysis_plan: {
        effective_intent: 'top_categories',
        planner_source: 'rules',
        plan_origin: 'planner',
        date_range: null,
        date_scope: null,
        applied_filters: { sort_by: 'total_spending' },
        sort_by: 'total_spending',
        limit: 10,
      },
      data_provenance: {
        source_type: 'mongodb_collection',
        database: 'procurement_ai',
        collection: 'procurements',
        date_field: null,
        amount_field: 'Total_Price_Cleaned_BSON',
        order_identity_fields: [
          'Purchase Order Number',
          'Supplier Code',
          'Department Name',
        ],
        category_field_priority: ['Commodity Title', 'Family Title'],
        item_name_field: null,
      },
      evidence: [
        {
          metric: 'ranked_category',
          value: 'Gasoline or Petrol',
          unit: 'category',
          source_path: 'top_categories[0]',
          details: {
            rank: 1,
            line_items: 12,
            order_count: 8,
            total_spending: 1250,
          },
        },
      ],
      result_explanation: {
        method_code: 'category_grouping_and_ranking',
        primary_metric: 'total_spending',
        order_identity_fields: [],
      },
      recommendations: [],
      limitations: [],
    }

    const data = {
      top_categories: [
        {
          category: 'Gasoline or Petrol',
          line_items: 12,
          order_count: 8,
          total_spending: 1250,
        },
      ],
      sort_by: 'total_spending',
    }

    const messages = []

    await page.route('**/api/ask', async (route) => {
      if (route.request().method() !== 'POST') {
        await route.continue()
        return
      }

      const requestBody = route.request().postDataJSON()
      messages.push(
        { role: 'user', content: requestBody.question },
        {
          role: 'assistant',
          content: answer,
          intent: 'top_categories',
          explainability: explanation,
        },
      )

      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          question: requestBody.question,
          intent: 'top_categories',
          planner: 'rules',
          answer,
          data,
          explainability: explanation,
          conversation_id: conversationId,
          turn_count: 1,
          conversation_reset: false,
          messages,
        }),
      })
    })

    await page.route('**/api/conversations/**', async (route) => {
      if (route.request().method() !== 'GET') {
        await route.continue()
        return
      }

      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          conversation_id: conversationId,
          messages,
        }),
      })
    })

    await submitQuestion(page, 'Show categories ranked by total spending')

    const panel = page
      .locator('.conversation-assistant-message')
      .first()
      .locator('.explainability-panel')

    await panel.locator(':scope > summary').click()

    await expect(panel).toContainText('Ranking')
    await expect(panel).toContainText('Recorded amount')
    await expect(panel).not.toContainText('total_spending')
    await expect(panel).toContainText('Gasoline or Petrol')

    const evidenceLab = panel.locator('.xai-evidence-lab')
    await expect(evidenceLab).toBeVisible()
    await expect(evidenceLab).toContainText('Recorded amount')

    const rankedEvidenceRow = evidenceLab.locator('.xai-evidence-row').first()
    await expect(rankedEvidenceRow).toContainText('Gasoline or Petrol')
    await expect(rankedEvidenceRow).toContainText('1,250')

    await rankedEvidenceRow.locator(':scope > summary').click()
    await expect(rankedEvidenceRow).toContainText('top_categories[0]')

    const missionStages = panel.locator('.xai-mission-stage')
    await expect(missionStages).toHaveCount(6)
    await expect(missionStages.nth(2)).toContainText('AI PLANNER')

    const evidenceResponsiveProfiles = [
      { width: 560, height: 900 },
      { width: 561, height: 900 },
      { width: 768, height: 900 },
      { width: 800, height: 900 },
      { width: 1024, height: 900 },
      { width: 1280, height: 900 },
      { width: 1366, height: 900 },
      { width: 1920, height: 900 },
      { width: 2560, height: 900 },
    ]

    const evidenceResponsiveResults = []

    const auditEvidenceLabResponsive = async (direction) => {
      for (const profile of evidenceResponsiveProfiles) {
        await page.setViewportSize(profile)

        await page.evaluate(() => new Promise((resolve) => {
          requestAnimationFrame(() => requestAnimationFrame(resolve))
        }))

        const result = await evidenceLab.evaluate((lab, directionName) => {
          const viewportWidth = document.documentElement.clientWidth
          const labRect = lab.getBoundingClientRect()

          const isVisible = (element) => {
            const style = getComputedStyle(element)
            const rect = element.getBoundingClientRect()

            return (
              style.display !== 'none' &&
              style.visibility !== 'hidden' &&
              Number(style.opacity) !== 0 &&
              rect.width > 0 &&
              rect.height > 0
            )
          }

          const escapedElements = []

          for (const element of lab.querySelectorAll('*')) {
            if (!isVisible(element)) continue

            const rect = element.getBoundingClientRect()

            if (
              rect.left < labRect.left - 1 ||
              rect.right > labRect.right + 1
            ) {
              escapedElements.push({
                tag: element.tagName.toLowerCase(),
                className: String(element.className || '').slice(0, 80),
                left: Math.round(rect.left),
                right: Math.round(rect.right),
              })
            }
          }

          const overlaps = []

          for (const heading of lab.querySelectorAll('.xai-evidence-row-heading')) {
            const elements = [
              '.xai-evidence-row-rank',
              '.xai-evidence-row-name',
              '.xai-evidence-row-value',
            ]
              .map((selector) => heading.querySelector(selector))
              .filter(Boolean)
              .filter(isVisible)

            for (let i = 0; i < elements.length; i++) {
              for (let j = i + 1; j < elements.length; j++) {
                const a = elements[i].getBoundingClientRect()
                const b = elements[j].getBoundingClientRect()

                const overlapX = Math.min(a.right, b.right) - Math.max(a.left, b.left)
                const overlapY = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top)

                if (overlapX > 2 && overlapY > 2) {
                  overlaps.push({
                    first: elements[i].className,
                    second: elements[j].className,
                  })
                }
              }
            }
          }

          const headingContainer = lab.querySelector('.xai-evidence-lab-heading')
          const headingText = headingContainer?.querySelector(':scope > div')
          const metricLabel = headingContainer?.querySelector('.xai-evidence-lab-metric')

          let headingOverlap = false

          if (
            headingText &&
            metricLabel &&
            isVisible(headingText) &&
            isVisible(metricLabel)
          ) {
            const a = headingText.getBoundingClientRect()
            const b = metricLabel.getBoundingClientRect()

            headingOverlap = (
              Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 &&
              Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2
            )
          }

          return {
            direction: directionName,
            viewportWidth,
            labLeft: Math.round(labRect.left),
            labRight: Math.round(labRect.right),
            labWidth: Math.round(labRect.width),
            labInsideViewport: (
              labRect.left >= -1 &&
              labRect.right <= viewportWidth + 1
            ),
            internalOverflow: lab.scrollWidth > lab.clientWidth + 1,
            escapedElements,
            overlaps,
            headingOverlap,
          }
        }, direction)

        evidenceResponsiveResults.push({
          ...result,
          viewport: profile,
        })

        console.log(
          `[EVIDENCE LAB ${direction}] ${profile.width}x${profile.height}` +
          ` | inside=${result.labInsideViewport}` +
          ` | overflow=${result.internalOverflow}` +
          ` | escaped=${result.escapedElements.length}` +
          ` | overlaps=${result.overlaps.length}` +
          ` | headingOverlap=${result.headingOverlap}`
        )

        expect(
          result.labInsideViewport,
          `${direction} ${profile.width}px: Evidence Lab outside viewport`
        ).toBe(true)

        expect(
          result.internalOverflow,
          `${direction} ${profile.width}px: Evidence Lab horizontal overflow`
        ).toBe(false)

        expect(
          result.escapedElements,
          `${direction} ${profile.width}px: Evidence Lab escaped elements`
        ).toEqual([])

        expect(
          result.overlaps,
          `${direction} ${profile.width}px: Evidence rows overlap`
        ).toEqual([])

        expect(
          result.headingOverlap,
          `${direction} ${profile.width}px: Evidence heading overlap`
        ).toBe(false)
      }
    }

    console.log('\n========== EVIDENCE LAB RESPONSIVE LTR ==========')

    await auditEvidenceLabResponsive('LTR')

    await page.locator('.language-button').click()

    await expect(page.locator('html')).toHaveAttribute('lang', 'ar')
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
    await expect(panel).toContainText('\u0627\u0644\u0645\u0628\u0644\u063a \u0627\u0644\u0645\u0633\u062c\u0644')
    await expect(panel).toContainText('\u0627\u0644\u0628\u0646\u0632\u064a\u0646 (\u0648\u0642\u0648\u062f \u0627\u0644\u0633\u064a\u0627\u0631\u0627\u062a)')
    await expect(panel).not.toContainText('Gasoline or Petrol')
    await expect(panel).not.toContainText('total_spending')
    await expect(evidenceLab).toContainText('\u0627\u0644\u0645\u0628\u0644\u063a \u0627\u0644\u0645\u0633\u062c\u0644')
    await expect(evidenceLab).toContainText('\u0645\u0633\u0627\u0631 \u0627\u0644\u0645\u0635\u062f\u0631')
    await expect(missionStages.nth(2)).toContainText('\u0645\u062e\u0637\u0637 \u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a')

    console.log('\n========== EVIDENCE LAB RESPONSIVE RTL ==========')

    await auditEvidenceLabResponsive('RTL')

    expect(evidenceResponsiveResults).toHaveLength(
      evidenceResponsiveProfiles.length * 2
    )

    console.log(
      `Evidence Lab responsive audits completed: ${evidenceResponsiveResults.length}`
    )

    await page.setViewportSize({ width: 1366, height: 768 })
  })

});