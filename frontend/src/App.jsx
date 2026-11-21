import { useCallback, useEffect, useState } from 'react'
import './App.css'
import DateRangePicker from './DateRangePicker.jsx'

const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

const copy = {
  en: {
    eyebrow: 'PROCUREMENT INTELLIGENCE',
    title: 'Government procurement, at a glance.',
    subtitle: 'Explore procurement activity, spending patterns, and purchasing categories across the available dataset.',
    live: 'Connected data',
    refresh: 'Refresh data',
    refreshing: 'Refreshing...',
    overview: 'Performance overview',
    overviewDesc: 'A snapshot of the procurement dataset.',
    records: 'Procurement line items',
    orders: 'Distinct procurement identities',
    spending: 'Total recorded spending',
    quarterly: 'Quarterly spending',
    quarterlyDesc: 'Recorded spending by creation quarter.',
    highest: 'Highest-spending quarter',
    categories: 'Top procurement categories',
    categoriesDesc: 'Ranked by number of procurement line items.',
    category: 'Category',
    lineItems: 'Line items',
    orderCount: 'Identities',
    amount: 'Recorded spending',
    orderAnalysis: 'Order analysis',
    orderAnalysisDesc: 'Count distinct procurement identities using purchase order number, supplier code, and department within a date range.',
    from: 'From',
    to: 'To',
    apply: 'Apply dates',
    allDates: 'All available dates',
    askTitle: 'Ask RUSHD AI',
    askDesc: 'Ask a procurement question in natural language.',
    askPlaceholder: 'e.g. Which quarter had the highest spending?',
    askButton: 'Ask RUSHD',
    asking: 'Analyzing...',
    answer: 'Answer',
    tryAsking: 'Try asking',
    prompt1: 'Show me a procurement overview',
    prompt2: 'Which quarter had the highest spending?',
    prompt3: 'What are the top procurement categories?',
    planner: 'Question planner',
    recordsShort: 'Source records',
    ordersShort: 'Identities',
    noCategories: 'No category data available.',
    noQuarterly: 'No quarterly data available.',
    loading: 'Loading procurement data...',
    retry: 'Try again',
    apiError: 'Unable to load dashboard data. Check that the FastAPI backend is running.',
    askError: 'The question could not be processed. Please check the API connection and try again.',
    dateError: 'Unable to retrieve order statistics for this date range.',
    dateNote: 'Time-based analytics use the creation date. Purchase dates in the source data contain known quality issues.',
    footer: 'RUSHD AI ? Government Procurement Assistant',
    powered: 'Powered by FastAPI, MongoDB and LangGraph',
    language: 'العربية',
    rules: 'Rules-based planner',
    model: 'Ollama Local AI',
    noAnswer: 'No answer available.',
    highestLabel: 'Highest quarter',
    lineItemsLabel: 'Line items',
    spendingLabel: 'Spending',
    quarterLabel: 'Quarter',
    ordersFound: 'Distinct procurement identities',
    itemsFound: 'Procurement line items',
    allTime: 'Across all available dates',
    executiveEyebrow: '04 / EXECUTIVE INSIGHTS',
    executiveTitle: 'Executive insights',
    executiveDesc: 'Key findings calculated from the available procurement records.',
    insightQuarter: 'Highest spending quarter',
    insightCategoryItems: 'Most active category by line items',
    insightCategorySpending: 'Highest spending among shown categories',
    exploreData: 'Explore details',
    explorerTitle: 'Data explorer',
    explorerPromptTitle: 'Select an insight or chart item',
    explorerPrompt: 'Choose a quarter or procurement category to inspect its available metrics.',
    quarterDetails: 'Quarter details',
    categoryDetails: 'Category details',
    clearSelection: 'Clear selection',
    selectionSource: 'Based on dashboard data',
    source: 'Data source',
    askContext: 'Question context',
    askContextHint: 'RUSHD will use this selection when your question refers to it.',

    explainabilityTitle: 'How RUSHD reached this result',
    explainabilityHint: 'Interpretation, method, evidence and limitations',
    explainabilityInterpretation: 'Question interpretation',
    explainabilityPlan: 'Executed analysis plan',
    explainabilityEvidence: 'Evidence from the returned data',
    explainabilityProvenance: 'Data source and fields',
    explainabilityMethod: 'Calculation method',
    explainabilityRecommendations: 'Evidence-based follow-up',
    explainabilityLimitations: 'Limitations and cautions',
    explainabilityNoEvidence: 'No evidence rows were returned.',
    explainabilityContextApplied: 'Context applied',
    explainabilityNoContext: 'No additional dashboard or conversation context',
    explainabilityPlanner: 'Planner source',
    explainabilityPlanOrigin: 'Plan origin',
    explainabilityRange: 'Creation date range',
    explainabilityAllDates: 'All available dates',
    explainabilityContextSource: 'Context source',
    explainabilityDashboardContext: 'Dashboard selection',
    explainabilityConversationContext: 'Conversation memory',
    explainabilityContextNone: 'None',
    explainabilityScope: 'Date scope',
    explainabilityScopeFilteredRange: 'Applied creation-date range',
    explainabilityScopeQuarter: 'Selected calendar quarter',
    explainabilityScopeAllQuarters: 'All available calendar quarters',
    explainabilityScopeAllCreationDates: 'All available creation dates',
    explainabilityQuartersCompared: 'quarters compared',
    explainabilityUnbounded: 'Not specified',
    explainabilityStart: 'Start',
    explainabilityEnd: 'End',
    explainabilityDatabase: 'Database',
    explainabilityCollection: 'Collection',
    explainabilityDateField: 'Date field',
    explainabilityAmountField: 'Amount field',
    explainabilityIdentityFields: 'Procurement identity fields',
    explainabilityCategoryFields: 'Category field priority',
    explainabilityItemNameField: 'Item name field',
    explainabilityOverview: 'Procurement overview',
    explainabilityInsights: 'Procurement insights',
    explainabilityOrdersByDate: 'Orders by creation date',
    explainabilityHighestQuarter: 'Highest-spending quarter',
    explainabilityQuarterDetails: 'Selected quarter details',
    explainabilityTopCategories: 'Top procurement categories',
    explainabilityTopItems: 'Top line items',
    explainabilityCategoryDetails: 'Selected category details',
    explainabilityRank: 'Rank',
    explainabilityLineItems: 'Line items',
    explainabilityOrders: 'Distinct identities',
    explainabilitySpending: 'Recorded amount',
  },
  ar: {
    eyebrow: '\u0630\u0643\u0627\u0621 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a',
    title: '\u0644\u0645\u062d\u0629 \u0639\u0627\u0645\u0629 \u0639\u0646 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0627\u0644\u062d\u0643\u0648\u0645\u064a\u0629.',
    subtitle: '\u0627\u0633\u062a\u0643\u0634\u0641 \u0646\u0634\u0627\u0637 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0648\u0623\u0646\u0645\u0627\u0637 \u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0648\u0641\u0626\u0627\u062a \u0627\u0644\u0634\u0631\u0627\u0621 \u0641\u064a \u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a.',
    live: '\u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u0645\u062a\u0635\u0644\u0629',
    refresh: '\u062a\u062d\u062f\u064a\u062b \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a',
    refreshing: '\u062c\u0627\u0631\u064d \u0627\u0644\u062a\u062d\u062f\u064a\u062b...',
    overview: '\u0646\u0638\u0631\u0629 \u0639\u0627\u0645\u0629 \u0639\u0644\u0649 \u0627\u0644\u0623\u062f\u0627\u0621',
    overviewDesc: '\u0645\u0644\u062e\u0635 \u0644\u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a.',
    records: '\u0628\u0646\u0648\u062f \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a',
    orders: '\u0627\u0644\u0647\u0648\u064a\u0627\u062a \u0627\u0644\u0645\u0631\u0643\u0628\u0629 \u0644\u0623\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621',
    spending: '\u0625\u062c\u0645\u0627\u0644\u064a \u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0627\u0644\u0645\u0633\u062c\u0644',
    quarterly: '\u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0627\u0644\u0631\u0628\u0639 \u0633\u0646\u0648\u064a',
    quarterlyDesc: '\u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0627\u0644\u0645\u0633\u062c\u0644 \u062d\u0633\u0628 \u0631\u0628\u0639 \u0633\u0646\u0629 \u0627\u0644\u0625\u0646\u0634\u0627\u0621.',
    highest: '\u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0623\u0639\u0644\u0649 \u0625\u0646\u0641\u0627\u0642\u0627\u064b',
    categories: '\u0623\u0647\u0645 \u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a',
    categoriesDesc: '\u062a\u0631\u062a\u064a\u0628 \u062d\u0633\u0628 \u0639\u062f\u062f \u0628\u0646\u0648\u062f \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a.',
    category: '\u0627\u0644\u0641\u0626\u0629',
    lineItems: '\u0627\u0644\u0628\u0646\u0648\u062f',
    orderCount: '\u0627\u0644\u0647\u0648\u064a\u0627\u062a',
    amount: '\u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0627\u0644\u0645\u0633\u062c\u0644',
    orderAnalysis: '\u062a\u062d\u0644\u064a\u0644 \u0623\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621',
    orderAnalysisDesc: '\u0627\u062d\u0633\u0628 \u0627\u0644\u0647\u0648\u064a\u0627\u062a \u0627\u0644\u0645\u0631\u0643\u0628\u0629 \u0644\u0623\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621 \u0628\u0627\u0633\u062a\u062e\u062f\u0627\u0645 \u0631\u0642\u0645 \u0627\u0644\u0623\u0645\u0631 \u0648\u0631\u0645\u0632 \u0627\u0644\u0645\u0648\u0631\u062f \u0648\u0627\u0644\u0625\u062f\u0627\u0631\u0629 \u062e\u0644\u0627\u0644 \u0641\u062a\u0631\u0629 \u0645\u062d\u062f\u062f\u0629.',
    from: '\u0645\u0646',
    to: '\u0625\u0644\u0649',
    apply: '\u062a\u0637\u0628\u064a\u0642',
    allDates: '\u0643\u0627\u0641\u0629 \u0627\u0644\u062a\u0648\u0627\u0631\u064a\u062e',
    askTitle: '\u0627\u0633\u0623\u0644 RUSHD AI',
    askDesc: '\u0627\u0637\u0631\u062d \u0633\u0624\u0627\u0644\u0627\u064b \u0628\u0644\u063a\u0629 \u0637\u0628\u064a\u0639\u064a\u0629 \u0639\u0646 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a.',
    askPlaceholder: '\u0645\u062b\u0627\u0644: \u0645\u0627 \u0647\u0648 \u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0623\u0639\u0644\u0649 \u0625\u0646\u0641\u0627\u0642\u0627\u064b\u061f',
    askButton: '\u0627\u0633\u0623\u0644 RUSHD',
    asking: '\u062c\u0627\u0631\u064d \u0627\u0644\u062a\u062d\u0644\u064a\u0644...',
    answer: '\u0627\u0644\u0625\u062c\u0627\u0628\u0629',
    tryAsking: '\u062c\u0631\u0651\u0628 \u0623\u0646 \u062a\u0633\u0623\u0644',
    prompt1: '\u0627\u0639\u0631\u0636 \u0645\u0644\u062e\u0635 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a',
    prompt2: '\u0645\u0627 \u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0623\u0639\u0644\u0649 \u0625\u0646\u0641\u0627\u0642\u0627\u064b\u061f',
    prompt3: '\u0645\u0627 \u0623\u0647\u0645 \u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a\u061f',
    planner: '\u0645\u0635\u062f\u0631 \u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0633\u0624\u0627\u0644',
    recordsShort: '\u0633\u062c\u0644\u0627\u062a \u0627\u0644\u0645\u0635\u062f\u0631',
    ordersShort: '\u0627\u0644\u0647\u0648\u064a\u0627\u062a',
    noCategories: '\u0644\u0627 \u062a\u062a\u0648\u0641\u0631 \u0628\u064a\u0627\u0646\u0627\u062a \u0644\u0644\u0641\u0626\u0627\u062a.',
    noQuarterly: '\u0644\u0627 \u062a\u062a\u0648\u0641\u0631 \u0628\u064a\u0627\u0646\u0627\u062a \u0631\u0628\u0639 \u0633\u0646\u0648\u064a\u0629.',
    loading: '\u062c\u0627\u0631\u064d \u062a\u062d\u0645\u064a\u0644 \u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a...',
    retry: '\u0623\u0639\u062f \u0627\u0644\u0645\u062d\u0627\u0648\u0644\u0629',
    apiError: '\u062a\u0639\u0630\u0631 \u062a\u062d\u0645\u064a\u0644 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a. \u062a\u0623\u0643\u062f \u0645\u0646 \u062a\u0634\u063a\u064a\u0644 \u062e\u0627\u062f\u0645 FastAPI.',
    askError: '\u062a\u0639\u0630\u0631 \u0645\u0639\u0627\u0644\u062c\u0629 \u0627\u0644\u0633\u0624\u0627\u0644. \u062a\u062d\u0642\u0642 \u0645\u0646 \u0627\u0644\u0627\u062a\u0635\u0627\u0644 \u0648\u062d\u0627\u0648\u0644 \u0645\u062c\u062f\u062f\u0627\u064b.',
    dateError: '\u062a\u0639\u0630\u0631 \u0627\u0633\u062a\u0631\u062c\u0627\u0639 \u0625\u062d\u0635\u0627\u0621\u0627\u062a \u0627\u0644\u0623\u0648\u0627\u0645\u0631 \u0644\u0647\u0630\u0647 \u0627\u0644\u0641\u062a\u0631\u0629.',
    dateNote: '\u062a\u0639\u062a\u0645\u062f \u0627\u0644\u062a\u062d\u0644\u064a\u0644\u0627\u062a \u0627\u0644\u0632\u0645\u0646\u064a\u0629 \u0639\u0644\u0649 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0625\u0646\u0634\u0627\u0621 \u0628\u0633\u0628\u0628 \u0645\u0634\u0643\u0644\u0627\u062a \u062c\u0648\u062f\u0629 \u0645\u0639\u0631\u0648\u0641\u0629 \u0641\u064a \u062a\u0648\u0627\u0631\u064a\u062e \u0627\u0644\u0634\u0631\u0627\u0621.',
    footer: 'RUSHD AI ? \u0627\u0644\u0645\u0633\u0627\u0639\u062f \u0627\u0644\u0630\u0643\u064a \u0644\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0627\u0644\u062d\u0643\u0648\u0645\u064a\u0629',
    powered: '\u0628\u062f\u0639\u0645 FastAPI \u0648 MongoDB \u0648 LangGraph',
    language: 'English',
    rules: '\u062a\u062d\u0644\u064a\u0644 \u0645\u0633\u062a\u0646\u062f \u0625\u0644\u0649 \u0642\u0648\u0627\u0639\u062f',
    model: '\u0646\u0645\u0648\u0630\u062c Ollama \u0627\u0644\u0645\u062d\u0644\u064a',
    noAnswer: '\u0644\u0627 \u062a\u062a\u0648\u0641\u0631 \u0625\u062c\u0627\u0628\u0629.',
    highestLabel: '\u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0623\u0639\u0644\u0649',
    lineItemsLabel: '\u0628\u0646\u0648\u062f \u0627\u0644\u0634\u0631\u0627\u0621',
    spendingLabel: '\u0627\u0644\u0625\u0646\u0641\u0627\u0642',
    quarterLabel: '\u0627\u0644\u0631\u0628\u0639',
    ordersFound: '\u0627\u0644\u0647\u0648\u064a\u0627\u062a \u0627\u0644\u0645\u0631\u0643\u0628\u0629 \u0644\u0623\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621',
    itemsFound: '\u0628\u0646\u0648\u062f \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a',
    allTime: '\u062c\u0645\u064a\u0639 \u0627\u0644\u062a\u0648\u0627\u0631\u064a\u062e \u0627\u0644\u0645\u062a\u0627\u062d\u0629',
    executiveEyebrow: '04 / \u0627\u0644\u0631\u0624\u0649 \u0627\u0644\u062a\u0646\u0641\u064a\u0630\u064a\u0629',
    executiveTitle: '\u0627\u0644\u0631\u0624\u0649 \u0627\u0644\u062a\u0646\u0641\u064a\u0630\u064a\u0629',
    executiveDesc: '\u0623\u0628\u0631\u0632 \u0627\u0644\u0646\u062a\u0627\u0626\u062c \u0627\u0644\u0645\u062d\u0633\u0648\u0628\u0629 \u0645\u0646 \u0633\u062c\u0644\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0627\u0644\u0645\u062a\u0627\u062d\u0629.',
    insightQuarter: '\u0623\u0639\u0644\u0649 \u0631\u0628\u0639 \u0645\u0646 \u062d\u064a\u062b \u0627\u0644\u0625\u0646\u0641\u0627\u0642',
    insightCategoryItems: '\u0627\u0644\u0641\u0626\u0629 \u0627\u0644\u0623\u0643\u062b\u0631 \u0645\u0646 \u062d\u064a\u062b \u0639\u062f\u062f \u0627\u0644\u0628\u0646\u0648\u062f',
    insightCategorySpending: '\u0627\u0644\u0641\u0626\u0629 \u0627\u0644\u0623\u0639\u0644\u0649 \u0625\u0646\u0641\u0627\u0642\u0627\u064b \u0636\u0645\u0646 \u0627\u0644\u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0639\u0631\u0648\u0636\u0629',
    exploreData: '\u0627\u0633\u062a\u0643\u0634\u0627\u0641 \u0627\u0644\u062a\u0641\u0627\u0635\u064a\u0644',
    explorerTitle: '\u0645\u0633\u062a\u0643\u0634\u0641 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a',
    explorerPromptTitle: '\u0627\u062e\u062a\u0631 \u0645\u0624\u0634\u0631\u0627\u064b \u0623\u0648 \u0639\u0646\u0635\u0631\u0627\u064b \u0645\u0646 \u0627\u0644\u0645\u062e\u0637\u0637',
    explorerPrompt: '\u0627\u062e\u062a\u0631 \u0631\u0628\u0639\u0627\u064b \u0633\u0646\u0648\u064a\u0627\u064b \u0623\u0648 \u0641\u0626\u0629 \u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0644\u0639\u0631\u0636 \u0627\u0644\u0645\u0642\u0627\u064a\u064a\u0633 \u0627\u0644\u0645\u062a\u0627\u062d\u0629.',
    quarterDetails: '\u062a\u0641\u0627\u0635\u064a\u0644 \u0627\u0644\u0631\u0628\u0639',
    categoryDetails: '\u062a\u0641\u0627\u0635\u064a\u0644 \u0627\u0644\u0641\u0626\u0629',
    clearSelection: '\u0645\u0633\u062d \u0627\u0644\u062a\u062d\u062f\u064a\u062f',
    selectionSource: '\u0645\u0633\u062a\u0646\u062f \u0625\u0644\u0649 \u0628\u064a\u0627\u0646\u0627\u062a \u0644\u0648\u062d\u0629 \u0627\u0644\u0645\u0639\u0644\u0648\u0645\u0627\u062a',
    source: '\u0645\u0635\u062f\u0631 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a',
    askContext: '\u0633\u064a\u0627\u0642 \u0627\u0644\u0633\u0624\u0627\u0644',
    askContextHint: '\u0633\u064a\u0633\u062a\u062e\u062f\u0645 RUSHD \u0647\u0630\u0627 \u0627\u0644\u0627\u062e\u062a\u064a\u0627\u0631 \u0639\u0646\u062f\u0645\u0627 \u064a\u0634\u064a\u0631 \u0633\u0624\u0627\u0644\u0643 \u0625\u0644\u064a\u0647.',

    explainabilityTitle: '\u0643\u064a\u0641 \u062a\u0648\u0635\u0644 RUSHD \u0625\u0644\u0649 \u0647\u0630\u0647 \u0627\u0644\u0646\u062a\u064a\u062c\u0629\u061f',
    explainabilityHint: '\u062a\u0641\u0633\u064a\u0631 \u0627\u0644\u0633\u0624\u0627\u0644 \u0648\u0627\u0644\u0645\u0646\u0647\u062c\u064a\u0629 \u0648\u0627\u0644\u0623\u062f\u0644\u0629 \u0648\u0627\u0644\u0642\u064a\u0648\u062f',
    explainabilityInterpretation: '\u0643\u064a\u0641 \u0641\u0647\u0645 \u0627\u0644\u0648\u0643\u064a\u0644 \u0627\u0644\u0633\u0624\u0627\u0644',
    explainabilityPlan: '\u062e\u0637\u0629 \u0627\u0644\u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0645\u0646\u0641\u0630\u0629',
    explainabilityEvidence: '\u0627\u0644\u0623\u062f\u0644\u0629 \u0645\u0646 \u0646\u062a\u0627\u0626\u062c \u0627\u0644\u062a\u062d\u0644\u064a\u0644',
    explainabilityProvenance: '\u0645\u0635\u062f\u0631 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u0648\u0627\u0644\u062d\u0642\u0648\u0644',
    explainabilityMethod: '\u0645\u0646\u0647\u062c\u064a\u0629 \u0627\u0644\u062d\u0633\u0627\u0628',
    explainabilityRecommendations: '\u062e\u0637\u0648\u0627\u062a \u0644\u0644\u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u0633\u062a\u0646\u062f\u0629 \u0625\u0644\u0649 \u0627\u0644\u0623\u062f\u0644\u0629',
    explainabilityLimitations: '\u0627\u0644\u0642\u064a\u0648\u062f \u0648\u0627\u0644\u062a\u0646\u0628\u064a\u0647\u0627\u062a',
    explainabilityNoEvidence: '\u0644\u0645 \u062a\u064f\u0639\u062f \u0623\u062f\u0644\u0629 \u0644\u0647\u0630\u0647 \u0627\u0644\u0646\u062a\u064a\u062c\u0629.',
    explainabilityContextApplied: '\u062a\u0645 \u062a\u0637\u0628\u064a\u0642 \u0627\u0644\u0633\u064a\u0627\u0642',
    explainabilityNoContext: '\u0644\u0645 \u064a\u064f\u0637\u0628\u0642 \u0633\u064a\u0627\u0642 \u0625\u0636\u0627\u0641\u064a \u0645\u0646 \u0644\u0648\u062d\u0629 \u0627\u0644\u0645\u0639\u0644\u0648\u0645\u0627\u062a \u0623\u0648 \u0627\u0644\u0645\u062d\u0627\u062f\u062b\u0629',
    explainabilityPlanner: '\u0645\u0635\u062f\u0631 \u062a\u062e\u0637\u064a\u0637 \u0627\u0644\u0633\u0624\u0627\u0644',
    explainabilityPlanOrigin: '\u0645\u0635\u062f\u0631 \u062e\u0637\u0629 \u0627\u0644\u062a\u062d\u0644\u064a\u0644',
    explainabilityRange: '\u0641\u062a\u0631\u0629 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0625\u0646\u0634\u0627\u0621',
    explainabilityAllDates: '\u0643\u0627\u0641\u0629 \u0627\u0644\u062a\u0648\u0627\u0631\u064a\u062e \u0627\u0644\u0645\u062a\u0627\u062d\u0629',
    explainabilityContextSource: '\u0645\u0635\u062f\u0631 \u0627\u0644\u0633\u064a\u0627\u0642',
    explainabilityDashboardContext: '\u062a\u062d\u062f\u064a\u062f \u0644\u0648\u062d\u0629 \u0627\u0644\u0645\u0639\u0644\u0648\u0645\u0627\u062a',
    explainabilityConversationContext: '\u0630\u0627\u0643\u0631\u0629 \u0627\u0644\u0645\u062d\u0627\u062f\u062b\u0629',
    explainabilityContextNone: '\u0644\u0627 \u064a\u0648\u062c\u062f',
    explainabilityScope: '\u0646\u0637\u0627\u0642 \u0627\u0644\u062a\u0627\u0631\u064a\u062e',
    explainabilityScopeFilteredRange: '\u0646\u0637\u0627\u0642 \u062a\u0648\u0627\u0631\u064a\u062e \u0627\u0644\u0625\u0646\u0634\u0627\u0621 \u0627\u0644\u0645\u0637\u0628\u0642',
    explainabilityScopeQuarter: '\u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u062a\u0642\u0648\u064a\u0645\u064a \u0627\u0644\u0645\u062d\u062f\u062f',
    explainabilityScopeAllQuarters: '\u062c\u0645\u064a\u0639 \u0627\u0644\u0623\u0631\u0628\u0627\u0639 \u0627\u0644\u062a\u0642\u0648\u064a\u0645\u064a\u0629 \u0627\u0644\u0645\u062a\u0627\u062d\u0629',
    explainabilityScopeAllCreationDates: '\u062c\u0645\u064a\u0639 \u062a\u0648\u0627\u0631\u064a\u062e \u0627\u0644\u0625\u0646\u0634\u0627\u0621 \u0627\u0644\u0645\u062a\u0627\u062d\u0629',
    explainabilityQuartersCompared: '\u0623\u0631\u0628\u0627\u0639 \u062a\u0645\u062a \u0645\u0642\u0627\u0631\u0646\u062a\u0647\u0627',
    explainabilityUnbounded: '\u063a\u064a\u0631 \u0645\u062d\u062f\u062f',
    explainabilityStart: '\u0627\u0644\u0628\u062f\u0627\u064a\u0629',
    explainabilityEnd: '\u0627\u0644\u0646\u0647\u0627\u064a\u0629',
    explainabilityDatabase: '\u0642\u0627\u0639\u062f\u0629 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a',
    explainabilityCollection: '\u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a',
    explainabilityDateField: '\u062d\u0642\u0644 \u0627\u0644\u062a\u0627\u0631\u064a\u062e',
    explainabilityAmountField: '\u062d\u0642\u0644 \u0627\u0644\u0645\u0628\u0644\u063a',
    explainabilityIdentityFields: '\u062d\u0642\u0648\u0644 \u0647\u0648\u064a\u0629 \u0623\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621',
    explainabilityCategoryFields: '\u0623\u0648\u0644\u0648\u064a\u0629 \u062d\u0642\u0648\u0644 \u0627\u0644\u0641\u0626\u0627\u062a',
    explainabilityItemNameField: '\u062d\u0642\u0644 \u0627\u0633\u0645 \u0627\u0644\u0635\u0646\u0641',
    explainabilityOverview: '\u0646\u0638\u0631\u0629 \u0639\u0627\u0645\u0629 \u0639\u0644\u0649 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a',
    explainabilityInsights: '\u0631\u0624\u0649 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a',
    explainabilityOrdersByDate: '\u0627\u0644\u0623\u0648\u0627\u0645\u0631 \u062d\u0633\u0628 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0625\u0646\u0634\u0627\u0621',
    explainabilityHighestQuarter: '\u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0623\u0639\u0644\u0649 \u0625\u0646\u0641\u0627\u0642\u0627\u064b',
    explainabilityQuarterDetails: '\u062a\u0641\u0627\u0635\u064a\u0644 \u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0645\u062d\u062f\u062f',
    explainabilityTopCategories: '\u0623\u0639\u0644\u0649 \u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a',
    explainabilityTopItems: '\u0623\u0639\u0644\u0649 \u0628\u0646\u0648\u062f \u0627\u0644\u0634\u0631\u0627\u0621',
    explainabilityCategoryDetails: '\u062a\u0641\u0627\u0635\u064a\u0644 \u0627\u0644\u0641\u0626\u0629 \u0627\u0644\u0645\u062d\u062f\u062f\u0629',
    explainabilityRank: '\u0627\u0644\u062a\u0631\u062a\u064a\u0628',
    explainabilityLineItems: '\u0628\u0646\u0648\u062f \u0627\u0644\u0634\u0631\u0627\u0621',
    explainabilityOrders: '\u0647\u0648\u064a\u0627\u062a \u0645\u0631\u0643\u0628\u0629',
    explainabilitySpending: '\u0627\u0644\u0645\u0628\u0644\u063a \u0627\u0644\u0645\u0633\u062c\u0644',
  },
}


// RUSHD AI ? Arabic procurement category translations.
const arabicCategoryNames = {
  "gasoline or petrol": "\u0627\u0644\u0628\u0646\u0632\u064a\u0646 (\u0648\u0642\u0648\u062f \u0627\u0644\u0633\u064a\u0627\u0631\u0627\u062a)",
  "printer or facsimile toner": "\u0645\u0633\u062d\u0648\u0642 \u062d\u0628\u0631 \u0627\u0644\u0637\u0627\u0628\u0639\u0627\u062a \u0648\u0623\u062c\u0647\u0632\u0629 \u0627\u0644\u0641\u0627\u0643\u0633",
  "medical vocational training services": "\u062e\u062f\u0645\u0627\u062a \u0627\u0644\u062a\u062f\u0631\u064a\u0628 \u0627\u0644\u0645\u0647\u0646\u064a \u0627\u0644\u0637\u0628\u064a",
  "public health administration": "\u0625\u062f\u0627\u0631\u0629 \u0627\u0644\u0635\u062d\u0629 \u0627\u0644\u0639\u0627\u0645\u0629",
  "maintenance or support fees": "\u0631\u0633\u0648\u0645 \u0627\u0644\u0635\u064a\u0627\u0646\u0629 \u0648\u0627\u0644\u062f\u0639\u0645",
  "expert witness service": "\u062e\u062f\u0645\u0627\u062a \u0627\u0644\u0634\u0647\u0648\u062f \u0627\u0644\u062e\u0628\u0631\u0627\u0621",
  "notebook computers": "\u0623\u062c\u0647\u0632\u0629 \u0627\u0644\u062d\u0627\u0633\u0628 \u0627\u0644\u0645\u062d\u0645\u0648\u0644\u0629",
  "photocopiers": "\u0622\u0644\u0627\u062a \u062a\u0635\u0648\u064a\u0631 \u0627\u0644\u0645\u0633\u062a\u0646\u062f\u0627\u062a",
  "architectural engineering": "\u062e\u062f\u0645\u0627\u062a \u0627\u0644\u0647\u0646\u062f\u0633\u0629 \u0627\u0644\u0645\u0639\u0645\u0627\u0631\u064a\u0629",
  "individual health assessment": "\u062a\u0642\u064a\u064a\u0645 \u0627\u0644\u062d\u0627\u0644\u0629 \u0627\u0644\u0635\u062d\u064a\u0629 \u0644\u0644\u0623\u0641\u0631\u0627\u062f",
  "environmental technology advisory services": "\u0627\u0644\u062e\u062f\u0645\u0627\u062a \u0627\u0644\u0627\u0633\u062a\u0634\u0627\u0631\u064a\u0629 \u0641\u064a \u0645\u062c\u0627\u0644 \u0627\u0644\u062a\u0642\u0646\u064a\u0627\u062a \u0627\u0644\u0628\u064a\u0626\u064a\u0629",
  "re training or refreshing training services": "\u062e\u062f\u0645\u0627\u062a \u0625\u0639\u0627\u062f\u0629 \u0627\u0644\u062a\u062f\u0631\u064a\u0628 \u0623\u0648 \u0627\u0644\u062a\u062f\u0631\u064a\u0628 \u0627\u0644\u062a\u0646\u0634\u064a\u0637\u064a",
  "temporary medical staffing needs": "\u0627\u062d\u062a\u064a\u0627\u062c\u0627\u062a \u0627\u0644\u062a\u0648\u0638\u064a\u0641 \u0627\u0644\u0637\u0628\u064a \u0627\u0644\u0645\u0624\u0642\u062a",
  "financial assistance": "\u0627\u0644\u0645\u0633\u0627\u0639\u062f\u0627\u062a \u0627\u0644\u0645\u0627\u0644\u064a\u0629",
  "urban project or program administration or management services": "\u062e\u062f\u0645\u0627\u062a \u0625\u062f\u0627\u0631\u0629 \u0627\u0644\u0645\u0634\u0631\u0648\u0639\u0627\u062a \u0623\u0648 \u0627\u0644\u0628\u0631\u0627\u0645\u062c \u0627\u0644\u062d\u0636\u0631\u064a\u0629",
  "administrative agencies services": "\u062e\u062f\u0645\u0627\u062a \u0627\u0644\u062c\u0647\u0627\u062a \u0627\u0644\u0625\u062f\u0627\u0631\u064a\u0629",
  "information technology consultation services": "\u062e\u062f\u0645\u0627\u062a \u0627\u0644\u0627\u0633\u062a\u0634\u0627\u0631\u0627\u062a \u0641\u064a \u062a\u0642\u0646\u064a\u0629 \u0627\u0644\u0645\u0639\u0644\u0648\u0645\u0627\u062a",
  "printer or copier paper": "\u0648\u0631\u0642 \u0627\u0644\u0637\u0627\u0628\u0639\u0627\u062a \u0648\u0622\u0644\u0627\u062a \u0627\u0644\u062a\u0635\u0648\u064a\u0631",
  "chairs": "\u0627\u0644\u0643\u0631\u0627\u0633\u064a",
}

function displayCategoryName(name, locale) {
  const original = String(name ?? '')
  if (locale !== 'ar') return original
  return arabicCategoryNames[original.trim().toLowerCase()] || original
}

function formatNumber(value) {
  const number = Number(value ?? 0)
  return Number.isFinite(number)
    ? new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 }).format(number)
    : '—'
}

function formatCompact(value) {
  const number = Number(value ?? 0)
  return Number.isFinite(number)
    ? new Intl.NumberFormat('en-US', {
        notation: 'compact',
        maximumFractionDigits: 1,
      }).format(number)
    : '—'
}

function formatAmount(value) {
  const number = Number(value ?? 0)
  return Number.isFinite(number)
    ? new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 }).format(number)
    : '—'
}

/* RUSHD AI ? COUNT-UP METRIC ANIMATION */
const metricIntegerFormatter = new Intl.NumberFormat('en-US', {
  maximumFractionDigits: 0,
})

const metricCompactFormatter = new Intl.NumberFormat('en-US', {
  notation: 'compact',
  maximumFractionDigits: 1,
})

function AnimatedMetricValue({ value, compact = false }) {
  const hasValue = value !== null
    && value !== undefined
    && Number.isFinite(Number(value))

  const target = hasValue ? Number(value) : 0
  const [displayValue, setDisplayValue] = useState(0)

  useEffect(() => {
    if (!hasValue) return undefined

    const duration = 1400
    let startTime = 0
    let frameId = 0

    const animate = (timestamp) => {
      if (startTime === 0) startTime = timestamp

      const progress = Math.min((timestamp - startTime) / duration, 1)
      const easedProgress = 1 - Math.pow(1 - progress, 3)

      setDisplayValue(target * easedProgress)

      if (progress < 1) {
        frameId = window.requestAnimationFrame(animate)
      }
    }

    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      frameId = window.requestAnimationFrame(() => setDisplayValue(target))
    } else {
      frameId = window.requestAnimationFrame(animate)
    }

    return () => window.cancelAnimationFrame(frameId)
  }, [compact, hasValue, target])

  if (!hasValue) return '?'

  const formatter = compact
    ? metricCompactFormatter
    : metricIntegerFormatter

  return formatter.format(displayValue)
}

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })

  const body = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(body.detail || `Request failed (${response.status})`)
  }

  return body
}


// ============================================================
// RUSHD_MODERN_ICON_SYSTEM_V1
// Consistent lightweight inline SVG icon library.
// ============================================================

const rushdIconShapes = {
  sparkles: (
    <>
      <path d="M12 3.5 13.8 9l5.7 1.8-5.7 1.8L12 18.3l-1.8-5.7L4.5 11l5.7-1.8L12 3.5Z" />
      <path d="m19 14.5.8 2.7 2.7.8-2.7.8-.8 2.7-.8-2.7-2.7-.8 2.7-.8.8-2.7Z" />
    </>
  ),

  fileText: (
    <>
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" />
      <path d="M14 2v6h6M8 13h8M8 17h8M8 9h1" />
    </>
  ),

  clipboardList: (
    <>
      <rect x="5" y="4" width="14" height="18" rx="2" />
      <path d="M9 4.5V3h6v1.5M9 10h6M9 14h6M9 18h4" />
    </>
  ),

  wallet: (
    <>
      <rect x="3" y="6" width="18" height="15" rx="2.5" />
      <path d="M3 9h18M16 15h2M6 6V4a1 1 0 0 1 1-1h11" />
      <circle cx="16" cy="14.5" r=".8" fill="currentColor" stroke="none" />
    </>
  ),

  globe: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18" />
    </>
  ),

  refresh: (
    <>
      <path d="M20 7v5h-5M4 17v-5h5" />
      <path d="M5.6 9a7 7 0 0 1 11.8-2L20 12M4 12l2.6 5a7 7 0 0 0 11.8-2" />
    </>
  ),

  plus: (
    <>
      <path d="M12 5v14M5 12h14" />
    </>
  ),

  arrowUpRight: (
    <>
      <path d="M7 17 17 7M7 7h10v10" />
    </>
  ),

  arrowRight: (
    <>
      <path d="M5 12h14M13 6l6 6-6 6" />
    </>
  ),

  arrowLeft: (
    <>
      <path d="M19 12H5M11 6l-6 6 6 6" />
    </>
  ),

  chart: (
    <>
      <path d="M4 19V5M4 19h17" />
      <rect x="7" y="11" width="3.5" height="6" rx="1" />
      <rect x="13" y="7" width="3.5" height="10" rx="1" />
      <rect x="19" y="3" width="2" height="14" rx="1" />
    </>
  ),

  info: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v5M12 8h.01" />
    </>
  ),

  trendingUp: (
    <>
      <path d="m3 17 6-6 4 4 8-9M15 6h6v6" />
    </>
  ),

  trendingDown: (
    <>
      <path d="m3 7 6 6 4-4 8 9M15 18h6v-6" />
    </>
  ),

  scale: (
    <>
      <path d="M12 3v18M5 7h14M7 21h10" />
      <path d="m5 7-3 7h6L5 7ZM19 7l-3 7h6l-3-7Z" />
    </>
  ),
}

function UiIcon({ name, size = 20, className = '' }) {
  return (
    <svg
      className={`ui-icon ${className}`.trim()}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {rushdIconShapes[name] || rushdIconShapes.sparkles}
    </svg>
  )
}
function MetricCard({ label, value, detail, icon, accent, compact = false }) {
  const hasValue = value !== null && value !== undefined

  return (
    <article className={`metric-card ${accent || ''}`}>
      <div className="metric-top">
        <span className="metric-label">{label}</span>
        <span className="metric-icon" aria-hidden="true"><UiIcon name={icon} size={20} /></span>
      </div>
      <div className={`metric-value${hasValue ? ' metric-value-animated' : ''}`}>
        <AnimatedMetricValue key={`${compact}-${value}`} value={value} compact={compact} />
      </div>
      <div className="metric-detail">{detail}</div>
    </article>
  )
}

function SectionHeading({ eyebrow, title, description, extra }) {
  return (
    <div className="section-heading">
      <div>
        {eyebrow && <div className="section-eyebrow">{eyebrow}</div>}
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      {extra}
    </div>
  )
}

function App() {
  const [locale, setLocale] = useState('en')
  const [dashboard, setDashboard] = useState(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [orderStats, setOrderStats] = useState(null)
  const [dateLoading, setDateLoading] = useState(false)
  const [dateError, setDateError] = useState('')
  const [question, setQuestion] = useState('')
  const [conversationId, setConversationId] = useState(() => {
    try {
      return window.sessionStorage.getItem('rushd_ai_conversation_id') || ''
    } catch {
      return ''
    }
  })

  const [conversationMessages, setConversationMessages] = useState(() => {
    try {
      const stored = window.sessionStorage.getItem('rushd_ai_conversation_messages')
      const parsed = stored ? JSON.parse(stored) : []
      return Array.isArray(parsed) ? parsed : []
    } catch {
      return []
    }
  })
  const [asking, setAsking] = useState(false)
  const [askError, setAskError] = useState('')
  const [selectedExplorer, setSelectedExplorer] = useState(null)
  const [explainabilityTabs, setExplainabilityTabs] = useState({})

  const t = copy[locale]
  const isArabic = locale === 'ar'

  useEffect(() => {
    document.title = isArabic
      ? 'RUSHD AI | \u0627\u0644\u0645\u0633\u0627\u0639\u062f \u0627\u0644\u0630\u0643\u064a \u0644\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0627\u0644\u062d\u0643\u0648\u0645\u064a\u0629'
      : 'RUSHD AI | Government Procurement Assistant'
    document.documentElement.lang = locale
    document.documentElement.dir = isArabic ? 'rtl' : 'ltr'
  }, [locale, isArabic])

  // Persist the active conversation identifier for this browser tab.
  useEffect(() => {
    try {
      if (conversationId) {
        window.sessionStorage.setItem(
          'rushd_ai_conversation_id',
          conversationId,
        )
      } else {
        window.sessionStorage.removeItem('rushd_ai_conversation_id')
      }
    } catch {
      // The conversation remains usable if browser storage is unavailable.
    }
  }, [conversationId])

  // Keep rich answer cards available after a page refresh.
  useEffect(() => {
    try {
      if (conversationMessages.length) {
        window.sessionStorage.setItem(
          'rushd_ai_conversation_messages',
          JSON.stringify(conversationMessages),
        )
      } else {
        window.sessionStorage.removeItem('rushd_ai_conversation_messages')
      }
    } catch {
      // The server-side conversation remains the source of chat history.
    }
  }, [conversationMessages])

  // Restore server-side messages when an existing conversation is reopened.
  useEffect(() => {
    if (!conversationId) return undefined

    let active = true

    apiRequest(
      `/api/conversations/${encodeURIComponent(conversationId)}`,
    )
      .then((payload) => {
        if (!active || !Array.isArray(payload.messages)) return

        setConversationMessages((cachedMessages) => {
          const cachedQueues = new Map()

          for (const cached of cachedMessages) {
            const key = JSON.stringify([cached.role, cached.content])
            const queue = cachedQueues.get(key) || []
            queue.push(cached)
            cachedQueues.set(key, queue)
          }

          return payload.messages.map((message) => {
            const key = JSON.stringify([message.role, message.content])
            const cached = cachedQueues.get(key)?.shift()

            return cached?.result
              ? { ...message, result: cached.result }
              : message
          })
        })
      })
      .catch(() => {
        // A temporary API failure must not erase the locally cached transcript.
      })

    return () => {
      active = false
    }
  }, [conversationId])

  const loadDashboard = useCallback(async () => {

    try {
      const [overview, health, quarterly, categories, orders] = await Promise.all([
        apiRequest('/api/overview'),
        apiRequest('/health'),
        apiRequest('/api/analytics/spending-by-quarter'),
        apiRequest('/api/analytics/top-categories?limit=8'),
        apiRequest('/api/analytics/orders'),
      ])

      setDashboard({ overview, health, quarterly, categories })
      setOrderStats(orders)
    } catch (err) {
      setError(err.message || t.apiError)
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [t.apiError])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadDashboard()
    }, 0)

    return () => window.clearTimeout(timer)
  }, [loadDashboard])

  function refreshDashboard() {
    setRefreshing(true)
    setError('')
    void loadDashboard()
  }

  function retryDashboard() {
    setLoading(true)
    setError('')
    void loadDashboard()
  }

  const quarterlyRows = dashboard?.quarterly?.quarters || []
  const categoryRows = dashboard?.categories?.categories || []
  const highestQuarter = dashboard?.quarterly?.highest_spending_quarter
  const maxQuarterSpend = Math.max(
    1,
    ...quarterlyRows.map((row) => Number(row.total_spending) || 0),
  )

  // RUSHD AI - Executive quarterly analytics
  // All values are calculated from the active filtered API response.

  const quarterlySpendTotal = quarterlyRows.reduce(
    (total, row) => total + (Number(row.total_spending) || 0),
    0,
  )

  const quarterlyOrderTotal = orderStats?.order_count != null
    ? Number(orderStats.order_count) || 0
    : quarterlyRows.reduce(
        (total, row) => total + (Number(row.order_count ?? row.orders) || 0),
        0,
      )

  const quarterlyLineItemTotal = orderStats?.line_item_count != null
    ? Number(orderStats.line_item_count) || 0
    : quarterlyRows.reduce(
        (total, row) => total + (
          Number(row.line_items ?? row.line_item_count ?? row.total_line_items) || 0
        ),
        0,
      )

  const quarterlyAverageOrderValue = quarterlyOrderTotal > 0
    ? quarterlySpendTotal / quarterlyOrderTotal
    : 0

  const rankedQuarterRows = [...quarterlyRows].sort(
    (a, b) => (Number(a.total_spending) || 0)
      - (Number(b.total_spending) || 0),
  )

  const topQuarterForDisplay = highestQuarter
    || rankedQuarterRows[rankedQuarterRows.length - 1]
    || null

  const lowestQuarter = rankedQuarterRows[0] || null
  const maxCategoryItems = Math.max(
    1,
    ...categoryRows.map((row) => Number(row.line_items) || 0),
  )

  // RUSHD AI EXECUTIVE INSIGHTS AND DATA EXPLORER
  const topCategoryByItems = [...categoryRows].sort(
    (a, b) => (Number(b.line_items) || 0) - (Number(a.line_items) || 0),
  )[0] || null

  const topCategoryBySpending = [...categoryRows].sort(
    (a, b) => (Number(b.total_spending) || 0) - (Number(a.total_spending) || 0),
  )[0] || null

  const activeExplorerRow = selectedExplorer?.type === 'quarter'
    ? quarterlyRows.find(
        (row) => Number(row.year) === Number(selectedExplorer.year)
          && Number(row.quarter) === Number(selectedExplorer.quarter),
      ) || null
    : selectedExplorer?.type === 'category'
      ? categoryRows.find((row) => row.category === selectedExplorer.category) || null
      : null

  async function runOrderSearch(event) {
    event.preventDefault()
    setDateLoading(true)
    setDateError('')

    try {
      const params = new URLSearchParams()

      if (startDate) params.set('start_date', startDate)
      if (endDate) params.set('end_date', endDate)

      const query = params.toString()

      const categoryParams = new URLSearchParams(params)
      categoryParams.set('limit', '8')

      const [
        result,
        quarterly,
        categories,
      ] = await Promise.all([
        apiRequest(`/api/analytics/orders?${query}`),
        apiRequest(`/api/analytics/spending-by-quarter?${query}`),
        apiRequest(`/api/analytics/top-categories?${categoryParams.toString()}`),
      ])

      setOrderStats(result)

      setDashboard((current) => current
        ? {
            ...current,
            quarterly,
            categories,
          }
        : current
      )

      // Keep the current selection only if it still exists
      // inside the newly selected analysis period.
      const updatedQuarterRows = quarterly?.quarters || []
      const updatedCategoryRows = categories?.categories || []

      setSelectedExplorer((current) => {
        if (!current) return null

        const stillExists = current.type === 'quarter'
          ? updatedQuarterRows.some(
              (row) => Number(row.year) === Number(current.year)
                && Number(row.quarter) === Number(current.quarter),
            )
          : updatedCategoryRows.some(
              (row) => row.category === current.category,
            )

        return stillExists ? current : null
      })

    } catch (error) {
      console.error('Date-filtered analytics request failed:', error)
      setDateError(t.dateError)
    } finally {
      setDateLoading(false)
    }
  }

  async function submitQuestion(event) {
    event.preventDefault()

    const submittedQuestion = question.trim()

    if (submittedQuestion.length < 3 || asking) return

    setAsking(true)
    setAskError('')

    const userMessage = {
      role: 'user',
      content: submittedQuestion,
    }

    // Show the user's message immediately while the API is processing it.
    setConversationMessages((current) => [...current, userMessage])

    const context = activeExplorerRow && selectedExplorer?.type === 'quarter'
      ? {
          type: 'quarter',
          year: Number(activeExplorerRow.year),
          quarter: Math.trunc(Number(activeExplorerRow.quarter)),
        }
      : activeExplorerRow && selectedExplorer?.type === 'category'
        ? {
            type: 'category',
            category: activeExplorerRow.category,
          }
        : null

    try {
      const result = await apiRequest('/api/ask', {
        method: 'POST',
        body: JSON.stringify({
          question: submittedQuestion,
          ...(conversationId ? { conversation_id: conversationId } : {}),
          ...(context ? { context } : {}),
        }),
      })

      const serverMessages = Array.isArray(result.messages)
        ? result.messages
        : []

      // Never attach cards from an expired conversation to its replacement.
      const cachedMessages = result.conversation_reset
        ? [userMessage]
        : [...conversationMessages, userMessage]

      const cachedQueues = new Map()

      for (const cached of cachedMessages) {
        const key = JSON.stringify([cached.role, cached.content])
        const queue = cachedQueues.get(key) || []
        queue.push(cached)
        cachedQueues.set(key, queue)
      }

      const enrichedMessages = serverMessages.map((message) => {
        const key = JSON.stringify([message.role, message.content])
        const cached = cachedQueues.get(key)?.shift()

        return cached?.result
          ? { ...message, result: cached.result }
          : message
      })

      // Attach the complete API result to the newest assistant message.
      for (let index = enrichedMessages.length - 1; index >= 0; index -= 1) {
        const message = enrichedMessages[index]

        if (
          message.role === 'assistant'
          && message.content === result.answer
        ) {
          enrichedMessages[index] = {
            ...message,
            result,
          }
          break
        }
      }

      setConversationId(result.conversation_id || conversationId)
      setConversationMessages(enrichedMessages)

      // The selected dashboard context is now part of the conversation memory.
      if (context) {
        setSelectedExplorer(null)
      }
    } catch (error) {
      // Remove the optimistic message if the request did not succeed.
      setConversationMessages((current) => {
        if (current.length > conversationMessages.length) {
          return current.slice(0, conversationMessages.length)
        }

        return current
      })

      setAskError(error.message || t.askError)
    } finally {
      setAsking(false)
    }
  }

  function startNewConversation() {
    setConversationId('')
    setConversationMessages([])
    setQuestion('')
    setAskError('')
    setSelectedExplorer(null)
  }

  function showPrompt(prompt) {
    setQuestion(prompt)
    setAskError('')
  }

  const quickQuestions = [
    t.prompt1,
    t.prompt2,
    t.prompt3,
  ]

  function renderAskFacts(result) {
    if (!result?.data) return null
    const data = result.data

    if (result.intent === 'procurement_insights') {
      const summary = data.summary || {}
      const suppliers = data.supplier_analysis || {}
      const departments = Array.isArray(data.top_departments) ? data.top_departments : []
      const categories = Array.isArray(data.top_categories) ? data.top_categories : []
      const quarterly = Array.isArray(data.quarterly_trend) ? data.quarterly_trend : []
      const highlights = data.highlights || {}
      const quality = data.data_quality || {}
      const supplierRows = Array.isArray(suppliers.top_suppliers)
        ? suppliers.top_suppliers
        : []

      const labels = isArabic ? {
        sourceRecords: 'سجلات المصدر',
        identities: 'هويات المشتريات المركبة',
        lineItems: 'بنود الشراء الفعلية',
        positive: 'المبالغ الموجبة',
        negative: 'إجمالي المبالغ السالبة',
        net: 'صافي المبالغ المسجلة',
        supplierAnalysis: 'تحليل الموردين',
        supplierCount: 'عدد أكواد الموردين المميزة',
        supplierPositive: 'إجمالي المبالغ الموجبة للموردين المؤهلين',
        supplierNegative: 'إجمالي المبالغ السالبة للموردين المؤهلين',
        supplierNet: 'صافي المبالغ المسجلة للموردين المؤهلين',
        eligibleRecords: 'سجلات الموردين المؤهلة',
        excludedRecords: 'سجلات مستبعدة من تحليل الموردين',
        topTenShare: 'حصة أكبر 10 موردين من المبالغ الموجبة المؤهلة',
        positiveRanking: 'الترتيب حسب المبالغ المسجلة الموجبة',
        supplierCode: 'رمز المورد',
        orders: 'هويات مركبة',
        records: 'سجلات',
        departments: 'الإدارات الأعلى حسب المبالغ الموجبة',
        categories: 'الفئات الأعلى حسب صافي المبالغ',
        netRanking: 'الترتيب حسب صافي المبالغ المسجلة',
        quarterly: 'الاتجاه ربع السنوي',
        quarterNet: 'صافي المبالغ المسجلة',
        change: 'التغير عن الربع السابق',
        highlights: 'أبرز النتائج',
        highestQuarter: 'أعلى ربع بحسب صافي المبالغ',
        largestIncrease: 'أكبر ارتفاع ربع سنوي',
        largestDecrease: 'أكبر انخفاض ربع سنوي',
        dataQuality: 'جودة البيانات المالية',
        priced: 'سجلات بقيم مالية',
        missing: 'قيم مالية مفقودة',
        positiveRecords: 'سجلات موجبة',
        negativeRecords: 'سجلات سالبة',
        zeroRecords: 'سجلات صفرية',
        methodology: 'منهجية الحساب',
        identityDefinition: 'تُحتسب هوية المشتريات بالجمع بين رقم أمر الشراء ورمز المورد والإدارة.',
        shareDefinition: 'نسبة أكبر 10 موردين محسوبة من المبالغ الموجبة للموردين ذوي الأكواد الصالحة والأسماء النصية غير الفارغة.',
        missingDefinition: 'القيم المالية المفقودة مستبعدة من المجاميع المالية ومحسوبة بصورة منفصلة.',
        negativeDefinition: 'المبالغ السالبة معروضة بصورة منفصلة ومدرجة في صافي المبالغ المسجلة.',
        changeDefinition: 'نسبة التغير مقارنة بالقيمة المطلقة لصافي الربع السابق، وتُعرض كقيمة غير متاحة إذا كان صافي الربع السابق صفرًا.',
        noData: 'لا تتوفر بيانات لهذا القسم.',
      } : {
        sourceRecords: 'Source records',
        identities: 'Distinct procurement identities',
        lineItems: 'Meaningful line items',
        positive: 'Positive recorded amounts',
        negative: 'Negative amounts total',
        net: 'Net recorded amount',
        supplierAnalysis: 'Supplier analysis',
        supplierCount: 'Distinct supplier codes',
        supplierPositive: 'Eligible suppliers’ positive amounts',
        supplierNegative: 'Eligible suppliers’ negative amounts',
        supplierNet: 'Eligible suppliers’ net recorded amount',
        eligibleRecords: 'Eligible supplier records',
        excludedRecords: 'Records excluded from supplier analysis',
        topTenShare: 'Top 10 share of eligible positive supplier amounts',
        positiveRanking: 'Ranked by positive recorded amounts',
        supplierCode: 'Supplier code',
        orders: 'procurement identities',
        records: 'records',
        departments: 'Top departments by positive recorded amounts',
        categories: 'Top categories by net recorded amount',
        netRanking: 'Ranked by net recorded amount',
        quarterly: 'Quarterly trend',
        quarterNet: 'Net recorded amount',
        change: 'Change from previous quarter',
        highlights: 'Key highlights',
        highestQuarter: 'Highest quarter by net recorded amount',
        largestIncrease: 'Largest quarterly increase',
        largestDecrease: 'Largest quarterly decrease',
        dataQuality: 'Financial data quality',
        priced: 'Records with financial values',
        missing: 'Missing financial values',
        positiveRecords: 'Positive records',
        negativeRecords: 'Negative records',
        zeroRecords: 'Zero-value records',
        methodology: 'Methodology',
        identityDefinition: 'A procurement identity combines purchase order number, supplier code, and department.',
        shareDefinition: 'The top-10 share uses positive recorded amounts for suppliers with valid codes and non-empty text names.',
        missingDefinition: 'Missing financial values are excluded from financial sums and counted separately.',
        negativeDefinition: 'Negative amounts are shown separately and included in net recorded amounts.',
        changeDefinition: 'Quarterly percentage changes use the absolute prior-quarter net amount as the denominator; the percentage is unavailable when the prior-quarter net is zero.',
        noData: 'No data available for this section.',
      }

      const optionalAmount = (value) => (
        value === null || value === undefined ? '—' : formatCompact(value)
      )
      const optionalPercent = (value) => (
        value === null || value === undefined ? '—' : `${formatAmount(value)}%`
      )
      const quarterName = (row) => (
        `Q${Math.trunc(Number(row.quarter))} ${row.year}`
      )
      const highlightRows = [
        { label: labels.highestQuarter, row: highlights.highest_net_recorded_quarter },
        { label: labels.largestIncrease, row: highlights.largest_quarterly_increase },
        { label: labels.largestDecrease, row: highlights.largest_quarterly_decrease },
      ].filter((item) => item.row)

      return (
        <div className="answer-insights" aria-label={isArabic ? 'تقرير رؤى المشتريات' : 'Procurement insights report'}>
          <div className="answer-facts">
            <div><span>{labels.sourceRecords}</span><strong>{formatNumber(summary.total_records)}</strong></div>
            <div><span>{labels.identities}</span><strong>{formatNumber(summary.total_orders)}</strong></div>
            <div><span>{labels.lineItems}</span><strong>{formatNumber(summary.total_line_items)}</strong></div>
            <div><span>{labels.positive}</span><strong>{formatCompact(summary.positive_spending)}</strong></div>
            <div><span>{labels.negative}</span><strong>{formatCompact(summary.negative_amounts_total)}</strong></div>
            <div><span>{labels.net}</span><strong>{formatCompact(summary.net_recorded_amount)}</strong></div>
          </div>

          <div className="answer-text"><strong>{labels.supplierAnalysis}</strong></div>
          <div className="answer-facts">
            <div><span>{labels.supplierCount}</span><strong>{formatNumber(suppliers.supplier_count)}</strong></div>
            <div><span>{labels.supplierPositive}</span><strong>{formatCompact(suppliers.positive_spending)}</strong></div>
            <div><span>{labels.supplierNegative}</span><strong>{formatCompact(suppliers.negative_amounts_total)}</strong></div>
            <div><span>{labels.supplierNet}</span><strong>{formatCompact(suppliers.net_recorded_amount)}</strong></div>
            <div><span>{labels.eligibleRecords}</span><strong>{formatNumber(suppliers.valid_supplier_records)}</strong></div>
            <div><span>{labels.excludedRecords}</span><strong>{formatNumber(suppliers.records_excluded_from_supplier_analysis)}</strong></div>
            <div><span>{labels.topTenShare}</span><strong>{optionalPercent(suppliers.top_10_positive_spending_share_pct)}</strong></div>
          </div>
          <div className="answer-category-list">
            {supplierRows.length ? supplierRows.slice(0, 10).map((row, index) => (
              <div className="answer-category" key={`supplier-${row.supplier_code}-${index}`}>
                <span>
                  {row.supplier_name}
                  <small>{labels.supplierCode}: {formatNumber(row.supplier_code)} · {formatNumber(row.order_count)} {labels.orders} · {formatNumber(row.record_count)} {labels.records}</small>
                </span>
                <strong>{formatCompact(row.positive_spending)}</strong>
              </div>
            )) : <div className="answer-text">{labels.noData}</div>}
          </div>
          <div className="answer-text">{labels.positiveRanking}. {labels.shareDefinition}</div>

          <div className="answer-text"><strong>{labels.departments}</strong></div>
          <div className="answer-category-list">
            {departments.length ? departments.slice(0, 5).map((row, index) => (
              <div className="answer-category" key={`department-${row.department}-${index}`}>
                <span>
                  {row.department}
                  <small>{formatNumber(row.order_count)} {labels.orders} · {formatNumber(row.line_items)} {labels.lineItems} · {labels.negative}: {formatCompact(row.negative_amounts_total)} · {labels.net}: {formatCompact(row.net_recorded_amount)}</small>
                </span>
                <strong>{formatCompact(row.positive_spending)}</strong>
              </div>
            )) : <div className="answer-text">{labels.noData}</div>}
          </div>

          <div className="answer-text"><strong>{labels.categories}</strong></div>
          <div className="answer-category-list">
            {categories.length ? categories.slice(0, 5).map((row, index) => (
              <div className="answer-category" key={`insight-category-${row.category}-${index}`}>
                <span>
                  {displayCategoryName(row.category, locale)}
                  <small>{formatNumber(row.line_items)} {labels.lineItems} · {formatNumber(row.order_count)} {labels.orders}</small>
                </span>
                <strong>{formatCompact(row.total_spending)}</strong>
              </div>
            )) : <div className="answer-text">{labels.noData}</div>}
          </div>
          <div className="answer-text">{labels.netRanking}</div>

          <div className="answer-text"><strong>{labels.quarterly} · {labels.quarterNet}</strong></div>
          <div className="answer-category-list">
            {quarterly.length ? quarterly.map((row) => (
              <div className="answer-category" key={`quarter-${row.year}-${row.quarter}`}>
                <span>
                  {quarterName(row)}
                  <small>{labels.change}: {optionalAmount(row.change_amount)} ({optionalPercent(row.change_pct)})</small>
                </span>
                <strong>{formatCompact(row.total_spending)}</strong>
              </div>
            )) : <div className="answer-text">{labels.noData}</div>}
          </div>
          <div className="answer-text">{labels.changeDefinition}</div>

          <div className="answer-text"><strong>{labels.highlights}</strong></div>
          <div className="answer-facts">
            {highlightRows.length ? highlightRows.map((item) => (
              <div key={item.label}>
                <span>{item.label}</span>
                <strong>{quarterName(item.row)}</strong>
                <small>{formatCompact(item.row.total_spending)} · {optionalPercent(item.row.change_pct)}</small>
              </div>
            )) : <div><span>{labels.noData}</span></div>}
          </div>

          <div className="answer-text"><strong>{labels.dataQuality}</strong></div>
          <div className="answer-facts">
            <div><span>{labels.priced}</span><strong>{formatNumber(quality.priced_records)}</strong></div>
            <div><span>{labels.missing}</span><strong>{formatNumber(quality.missing_amount_records)}</strong></div>
            <div><span>{labels.positiveRecords}</span><strong>{formatNumber(quality.positive_records)}</strong></div>
            <div><span>{labels.negativeRecords}</span><strong>{formatNumber(quality.negative_records)}</strong></div>
            <div><span>{labels.zeroRecords}</span><strong>{formatNumber(quality.zero_records)}</strong></div>
          </div>

          <div className="answer-text"><strong>{labels.methodology}</strong></div>
          <div className="answer-text">
            {labels.identityDefinition}<br />
            {labels.missingDefinition}<br />
            {labels.negativeDefinition}
          </div>
        </div>
      )
    }

    if (result.intent === 'overview') {
      return (
        <div className="answer-facts">
          <div><span>{t.recordsShort}</span><strong>{formatNumber(data.total_records)}</strong></div>
          <div><span>{t.itemsFound}</span><strong>{formatNumber(data.total_line_items)}</strong></div>
          <div><span>{t.ordersShort}</span><strong>{formatNumber(data.total_orders)}</strong></div>
          <div><span>{t.spendingLabel}</span><strong>{formatCompact(data.total_spending)}</strong></div>
        </div>
      )
    }

    if (result.intent === 'orders_by_date') {
      return (
        <div className="answer-facts">
          <div><span>{t.ordersFound}</span><strong>{formatNumber(data.order_count)}</strong></div>
          <div><span>{t.recordsShort}</span><strong>{formatNumber(data.record_count)}</strong></div>
          <div><span>{t.itemsFound}</span><strong>{formatNumber(data.line_item_count)}</strong></div>
        </div>
      )
    }

    if (result.intent === 'highest_spending_quarter' && data.highest_spending_quarter) {
      const row = data.highest_spending_quarter
      return (
        <div className="answer-facts">
          <div><span>{t.highestLabel}</span><strong>Q{Math.trunc(Number(row.quarter))} {row.year}</strong></div>
          <div><span>{t.spendingLabel}</span><strong>{formatCompact(row.total_spending)}</strong></div>
          <div><span>{t.lineItemsLabel}</span><strong>{formatNumber(row.line_items)}</strong></div>
        </div>
      )
    }

    if (result.intent === 'quarter_details' && data.selected_quarter) {
      const row = data.selected_quarter
      return (
        <div className="answer-facts">
          <div><span>{t.quarterLabel}</span><strong>Q{Math.trunc(Number(row.quarter))} {row.year}</strong></div>
          <div><span>{t.spendingLabel}</span><strong>{formatCompact(row.total_spending)}</strong></div>
          <div><span>{t.ordersShort}</span><strong>{formatNumber(row.order_count)}</strong></div>
          <div><span>{t.lineItemsLabel}</span><strong>{formatNumber(row.line_items)}</strong></div>
        </div>
      )
    }

    if (result.intent === 'category_details' && data.selected_category) {
      const row = data.selected_category
      return (
        <div className="answer-facts">
          <div><span>{t.category}</span><strong>{displayCategoryName(row.category, locale)}</strong></div>
          <div><span>{t.spendingLabel}</span><strong>{formatCompact(row.total_spending)}</strong></div>
          <div><span>{t.lineItemsLabel}</span><strong>{formatNumber(row.line_items)}</strong></div>
          <div><span>{t.ordersShort}</span><strong>{formatNumber(row.order_count)}</strong></div>
        </div>
      )
    }

    if (result.intent === 'top_categories' && data.top_categories?.length) {
      const sortBySpending = data.sort_by === 'total_spending'
      return (
        <div className="answer-category-list">
          {data.top_categories.slice(0, 5).map((row, index) => (
            <div className="answer-category" key={`${row.category}-${index}`}>
              <span>{displayCategoryName(row.category, locale)}</span>
              <strong>{sortBySpending ? formatCompact(row.total_spending) : formatNumber(row.line_items)}</strong>
            </div>
          ))}
        </div>
      )
    }

    if (result.intent === 'top_line_items' && data.top_line_items?.length) {
      return (
        <div className="answer-line-item-list">
          {data.top_line_items.slice(0, 5).map((row, index) => (
            <div className="answer-line-item" key={`${row.item_name}-${index}`}>
              <span className="answer-line-item-name">{row.item_name}</span>
              <div className="answer-line-item-meta">
                <strong>{formatNumber(row.line_item_count)}</strong>
                <span>{isArabic ? 'سجل بند' : 'line records'}</span>
                <small>
                  {formatNumber(row.order_count)} {isArabic ? 'أمر شراء مميز' : 'distinct orders'}
                </small>
              </div>
            </div>
          ))}
        </div>
      )
    }

    return null
  }



  function renderExplainability(explanation) {
    if (!explanation || typeof explanation !== 'object') return null

    const interpretation = explanation.question_interpretation || {}
    const plan = explanation.analysis_plan || {}
    const provenance = explanation.data_provenance || {}
    const method = explanation.result_explanation || {}
    const evidence = Array.isArray(explanation.evidence) ? explanation.evidence : []
    const limitations = Array.isArray(explanation.limitations) ? explanation.limitations : []
    const recommendations = Array.isArray(explanation.recommendations)
      ? explanation.recommendations
      : []

    const intentLabels = {
      overview: t.explainabilityOverview,
      procurement_insights: t.explainabilityInsights,
      orders_by_date: t.explainabilityOrdersByDate,
      highest_spending_quarter: t.explainabilityHighestQuarter,
      quarter_details: t.explainabilityQuarterDetails,
      top_categories: t.explainabilityTopCategories,
      top_line_items: t.explainabilityTopItems,
      category_details: t.explainabilityCategoryDetails,
    }

    const metricLabels = {
      procurement_records: isArabic ? '\u0633\u062c\u0644\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a' : 'Procurement records',
      line_items: t.explainabilityLineItems,
      distinct_procurement_identities: t.explainabilityOrders,
      total_recorded_spending: isArabic ? '\u0625\u062c\u0645\u0627\u0644\u064a \u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0627\u0644\u0645\u0633\u062c\u0644' : 'Total recorded spending',
      quarters_compared: isArabic ? '\u0627\u0644\u0623\u0631\u0628\u0627\u0639 \u0627\u0644\u0645\u0642\u0627\u0631\u0646\u0629' : 'Quarters compared',
      categories_returned: isArabic ? '\u0627\u0644\u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0639\u0631\u0648\u0636\u0629' : 'Categories returned',
      ranked_category: isArabic ? '\u0627\u0644\u0641\u0626\u0629' : 'Ranked category',
      items_returned: isArabic ? '\u0627\u0644\u0623\u0635\u0646\u0627\u0641 \u0627\u0644\u0645\u0639\u0631\u0648\u0636\u0629' : 'Items returned',
      ranked_line_item: isArabic ? '\u0628\u0646\u062f \u0627\u0644\u0634\u0631\u0627\u0621' : 'Ranked line item',
      positive_recorded_amounts: isArabic ? '\u0627\u0644\u0645\u0628\u0627\u0644\u063a \u0627\u0644\u0645\u0648\u062c\u0628\u0629' : 'Positive recorded amounts',
      negative_recorded_amounts: isArabic ? '\u0627\u0644\u0645\u0628\u0627\u0644\u063a \u0627\u0644\u0633\u0627\u0644\u0628\u0629' : 'Negative recorded amounts',
      net_recorded_amount: isArabic ? '\u0635\u0627\u0641\u064a \u0627\u0644\u0645\u0628\u0627\u0644\u063a \u0627\u0644\u0645\u0633\u062c\u0644\u0629' : 'Net recorded amount',
      priced_records: isArabic ? '\u0633\u062c\u0644\u0627\u062a \u0628\u0642\u064a\u0645 \u0645\u0627\u0644\u064a\u0629' : 'Priced records',
      missing_amount_records: isArabic ? '\u0633\u062c\u0644\u0627\u062a \u0628\u0645\u0628\u0627\u0644\u063a \u0645\u0641\u0642\u0648\u062f\u0629' : 'Records with missing amounts',
      positive_records: isArabic ? '\u0633\u062c\u0644\u0627\u062a \u0645\u0648\u062c\u0628\u0629' : 'Positive records',
      negative_records: isArabic ? '\u0633\u062c\u0644\u0627\u062a \u0633\u0627\u0644\u0628\u0629' : 'Negative records',
      zero_amount_records: isArabic ? '\u0633\u062c\u0644\u0627\u062a \u0635\u0641\u0631\u064a\u0629' : 'Zero-amount records',
      supplier_count: isArabic ? '\u0639\u062f\u062f \u0627\u0644\u0645\u0648\u0631\u062f\u064a\u0646' : 'Supplier count',
      top_10_supplier_positive_spending_share: isArabic ? '\u062d\u0635\u0629 \u0623\u0643\u0628\u0631 10 \u0645\u0648\u0631\u062f\u064a\u0646 \u0645\u0646 \u0627\u0644\u0645\u0628\u0627\u0644\u063a \u0627\u0644\u0645\u0648\u062c\u0628\u0629' : 'Top 10 suppliers? positive-spending share',
      highest_net_recorded_quarter: isArabic ? '\u0623\u0639\u0644\u0649 \u0631\u0628\u0639 \u0628\u062d\u0633\u0628 \u0635\u0627\u0641\u064a \u0627\u0644\u0645\u0628\u0627\u0644\u063a' : 'Highest net quarter',
      largest_quarterly_increase: isArabic ? '\u0623\u0643\u0628\u0631 \u0627\u0631\u062a\u0641\u0627\u0639 \u0631\u0628\u0639 \u0633\u0646\u0648\u064a' : 'Largest quarterly increase',
      largest_quarterly_decrease: isArabic ? '\u0623\u0643\u0628\u0631 \u0627\u0646\u062e\u0641\u0627\u0636 \u0631\u0628\u0639 \u0633\u0646\u0648\u064a' : 'Largest quarterly decrease',
      quarter: t.quarterLabel,
    }

    const detailLabels = {
      rank: t.explainabilityRank,
      line_items: t.explainabilityLineItems,
      order_count: t.explainabilityOrders,
      total_spending: t.explainabilitySpending,
      line_item_record_count: isArabic ? '\u062a\u0643\u0631\u0627\u0631 \u0633\u062c\u0644\u0627\u062a \u0627\u0644\u0628\u0646\u062f' : 'Line-item record count',
      denominator: isArabic ? '\u0623\u0633\u0627\u0633 \u0627\u0644\u0627\u062d\u062a\u0633\u0627\u0628' : 'Calculation denominator',
      change_amount: isArabic ? '\u0645\u0642\u062f\u0627\u0631 \u0627\u0644\u062a\u063a\u064a\u0631' : 'Change amount',
      change_pct: isArabic ? '\u0646\u0633\u0628\u0629 \u0627\u0644\u062a\u063a\u064a\u0631' : 'Change percentage',
      year: isArabic ? '\u0627\u0644\u0633\u0646\u0629' : 'Year',
      quarter: t.quarterLabel,
    }

    const methodLabels = {
      dataset_overview: isArabic ? '\u062a\u0644\u062e\u064a\u0635 \u0645\u0628\u0627\u0634\u0631 \u0644\u0644\u0628\u064a\u0627\u0646\u0627\u062a' : 'Dataset aggregation',
      multi_dimension_procurement_report: isArabic ? '\u062a\u062d\u0644\u064a\u0644 \u0645\u062a\u0639\u062f\u062f \u0627\u0644\u0623\u0628\u0639\u0627\u062f' : 'Multi-dimensional procurement analysis',
      date_filtered_distinct_identity_count: isArabic ? '\u0639\u062f\u0651 \u0627\u0644\u0647\u0648\u064a\u0627\u062a \u0627\u0644\u0645\u0631\u0643\u0628\u0629 \u0628\u0639\u062f \u062a\u0637\u0628\u064a\u0642 \u0641\u062a\u0631\u0629 \u0627\u0644\u062a\u0627\u0631\u064a\u062e' : 'Date-filtered distinct identity count',
      quarterly_spending_comparison: isArabic ? '\u0645\u0642\u0627\u0631\u0646\u0629 \u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0631\u0628\u0639 \u0633\u0646\u0648\u064a\u0627\u064b' : 'Quarterly spending comparison',
      selected_quarter_aggregation: isArabic ? '\u062a\u062c\u0645\u064a\u0639 \u0645\u0642\u0627\u064a\u064a\u0633 \u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0645\u062d\u062f\u062f' : 'Selected-quarter aggregation',
      category_grouping_and_ranking: isArabic ? '\u062a\u0635\u0646\u064a\u0641 \u0648\u062a\u0631\u062a\u064a\u0628 \u0627\u0644\u0641\u0626\u0627\u062a' : 'Category grouping and ranking',
      normalized_item_name_record_ranking: isArabic ? '\u062a\u0648\u062d\u064a\u062f \u0623\u0633\u0645\u0627\u0621 \u0627\u0644\u0623\u0635\u0646\u0627\u0641 \u0648\u062a\u0631\u062a\u064a\u0628 \u062a\u0643\u0631\u0627\u0631 \u0633\u062c\u0644\u0627\u062a\u0647\u0627' : 'Normalised item-name record ranking',
      selected_category_aggregation: isArabic ? '\u062a\u062c\u0645\u064a\u0639 \u0645\u0642\u0627\u064a\u064a\u0633 \u0627\u0644\u0641\u0626\u0629 \u0627\u0644\u0645\u062d\u062f\u062f\u0629' : 'Selected-category aggregation',
    }

    const limitationLabels = {
      creation_date_is_the_time_dimension: isArabic ? '\u064a\u0639\u062a\u0645\u062f \u0627\u0644\u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0632\u0645\u0646\u064a \u0639\u0644\u0649 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0625\u0646\u0634\u0627\u0621.' : 'Time-based analysis uses the creation date.',
      purchase_date_is_not_used_due_to_known_data_quality_issues: isArabic ? '\u0644\u0627 \u064a\u064f\u0633\u062a\u062e\u062f\u0645 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0634\u0631\u0627\u0621 \u0628\u0633\u0628\u0628 \u0645\u0634\u0643\u0644\u0627\u062a \u062c\u0648\u062f\u0629 \u0645\u0639\u0631\u0648\u0641\u0629.' : 'Purchase date is not used because of known data-quality issues.',
      line_item_record_count_is_not_physical_quantity: isArabic ? '\u0639\u062f\u062f \u0633\u062c\u0644\u0627\u062a \u0628\u0646\u0648\u062f \u0627\u0644\u0634\u0631\u0627\u0621 \u0644\u0627 \u064a\u0645\u062b\u0644 \u0627\u0644\u0643\u0645\u064a\u0629 \u0627\u0644\u0641\u0639\u0644\u064a\u0629 \u0627\u0644\u0645\u0634\u062a\u0631\u0627\u0629.' : 'Line-item record count is not physical purchase quantity.',
      recorded_spending_is_not_a_savings_estimate: isArabic ? '\u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0627\u0644\u0645\u0633\u062c\u0644 \u0644\u0627 \u064a\u0645\u062b\u0644 \u062a\u0642\u062f\u064a\u0631\u0627\u064b \u0644\u0644\u0648\u0641\u0631.' : 'Recorded spending is not a savings estimate.',
      negative_amounts_do_not_establish_misconduct_or_error: isArabic ? '\u0627\u0644\u0645\u0628\u0627\u0644\u063a \u0627\u0644\u0633\u0627\u0644\u0628\u0629 \u0644\u0627 \u062a\u062b\u0628\u062a \u0648\u062c\u0648\u062f \u0645\u062e\u0627\u0644\u0641\u0629 \u0623\u0648 \u062e\u0637\u0623.' : 'Negative amounts do not establish misconduct or error.',
      supplier_concentration_is_descriptive_not_a_risk_finding: isArabic ? '\u062a\u0631\u0643\u0632 \u0627\u0644\u0645\u0648\u0631\u062f\u064a\u0646 \u0645\u0624\u0634\u0631 \u0648\u0635\u0641\u064a \u0648\u0644\u064a\u0633 \u062d\u0643\u0645\u0627\u064b \u0628\u0648\u062c\u0648\u062f \u0645\u062e\u0627\u0637\u0631.' : 'Supplier concentration is descriptive, not a risk finding.',
      no_external_price_benchmark_or_savings_estimate_used: isArabic ? '\u0644\u0645 \u064a\u064f\u0633\u062a\u062e\u062f\u0645 \u0645\u0639\u064a\u0627\u0631 \u0633\u0639\u0631\u064a \u062e\u0627\u0631\u062c\u064a \u0623\u0648 \u062a\u0642\u062f\u064a\u0631 \u0644\u0644\u0648\u0641\u0631.' : 'No external price benchmark or savings estimate was used.',
      no_matching_result_rows: isArabic ? '\u0644\u0645 \u062a\u064f\u0639\u062f \u0635\u0641\u0648\u0641 \u0646\u062a\u0627\u0626\u062c \u0645\u0637\u0627\u0628\u0642\u0629.' : 'No matching result rows were returned.',
    }

    const recommendationLabels = {
      review_records_with_missing_amounts: isArabic ? '\u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0644\u0633\u062c\u0644\u0627\u062a \u0627\u0644\u062a\u064a \u062a\u0641\u062a\u0642\u0631 \u0625\u0644\u0649 \u0645\u0628\u0627\u0644\u063a \u0645\u0627\u0644\u064a\u0629.' : 'Review records with missing financial amounts.',
      review_negative_amount_records_in_business_context: isArabic ? '\u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0644\u0645\u0628\u0627\u0644\u063a \u0627\u0644\u0633\u0627\u0644\u0628\u0629 \u0641\u064a \u0636\u0648\u0621 \u0633\u064a\u0627\u0642\u0647\u0627 \u0627\u0644\u062a\u0634\u063a\u064a\u0644\u064a.' : 'Review negative amounts in their business context.',
      interpret_supplier_concentration_with_market_context: isArabic ? '\u062a\u0641\u0633\u064a\u0631 \u062a\u0631\u0643\u0632 \u0627\u0644\u0645\u0648\u0631\u062f\u064a\u0646 \u0645\u0639 \u0645\u0631\u0627\u0639\u0627\u0629 \u0633\u064a\u0627\u0642 \u0627\u0644\u0633\u0648\u0642.' : 'Interpret supplier concentration in its market context.',
    }

    const labelFor = (key, dictionary = {}) =>
      dictionary[key] || String(key || '').replaceAll('_', ' ')

    const formatQuarterLabel = (year, quarter) => {
      const quarterNumber = Number(quarter)
      const yearNumber = Number(year)
      const displayQuarter = Number.isFinite(quarterNumber) ? Math.trunc(quarterNumber) : quarter
      const displayYear = Number.isFinite(yearNumber) ? Math.trunc(yearNumber) : year
      return `Q${displayQuarter} ${formatNumber(displayYear)}`
    }

    const formatValue = (item) => {
      const value = item.value
      if (value === null || value === undefined) return '?'
      if (item.unit === 'currency_amount') return formatAmount(value)
      if (item.unit === 'percent') return `${formatAmount(value)}%`
      if (item.unit === 'quarterly_result' && typeof value === 'object') {
        const parts = []
        if (value.year && value.quarter) parts.push(formatQuarterLabel(value.year, value.quarter))
        if (value.total_spending !== undefined) parts.push(formatAmount(value.total_spending))
        if (value.change_amount !== undefined) {
          parts.push(`${isArabic ? '\u0627\u0644\u062a\u063a\u064a\u0631' : 'Change'}: ${formatAmount(value.change_amount)}`)
        }
        return parts.join(' ? ') || '?'
      }
      if (item.unit === 'category' || item.metric === 'ranked_category') {
        return displayCategoryName(value, locale)
      }
      return typeof value === 'number' ? formatNumber(value) : String(value)
    }

    const formatDetail = (key, value) => {
      const shown = ['total_spending', 'change_amount'].includes(key)
        ? formatAmount(value)
        : typeof value === 'number' ? formatNumber(value) : String(value)
      return `${labelFor(key, detailLabels)}: ${shown}`
    }

    const dateScope = plan.date_scope || null
    const context = plan.applied_filters?.selected_context
    const provenanceRows = [
      [t.explainabilityDatabase, provenance.database],
      [t.explainabilityCollection, provenance.collection],
      [t.explainabilityDateField, provenance.date_field],
      [t.explainabilityAmountField, provenance.amount_field],
      [t.explainabilityItemNameField, provenance.item_name_field],
    ].filter(([, value]) => value)

    const intentLabel = labelFor(interpretation.effective_intent, intentLabels)
    const contextSourceLabel = ({
      dashboard_selection: t.explainabilityDashboardContext,
      conversation_memory: t.explainabilityConversationContext,
      none: t.explainabilityContextNone,
    })[interpretation.context_source] || interpretation.context_source || t.explainabilityContextNone

    const selectedContextLabel = context
      ? context.type === 'quarter'
        ? formatQuarterLabel(context.year, context.quarter)
        : context.type === 'category'
          ? displayCategoryName(context.category, locale)
          : context.category || context.type || t.explainabilityNoContext
      : t.explainabilityNoContext

    const formatDateScope = (scope) => {
      if (!scope?.type) return null

      if (scope.type === 'date_range_filter') {
        return `${t.explainabilityScopeFilteredRange}: ${scope.start || t.explainabilityUnbounded} ? ${scope.end || t.explainabilityUnbounded}`
      }

      if (scope.type === 'selected_calendar_quarter') {
        return `${t.explainabilityScopeQuarter}: ${formatQuarterLabel(scope.year, scope.quarter)}`
      }

      if (scope.type === 'all_available_calendar_quarters') {
        const count = Number.isFinite(scope.quarters_compared)
          ? ` (${formatNumber(scope.quarters_compared)} ${t.explainabilityQuartersCompared})`
          : ''
        return `${t.explainabilityScopeAllQuarters}${count}`
      }

      if (scope.type === 'all_available_creation_dates') {
        const hasCoverage = scope.earliest || scope.latest
        const coverage = hasCoverage
          ? ` (${scope.earliest || t.explainabilityUnbounded} ? ${scope.latest || t.explainabilityUnbounded})`
          : ''
        return `${t.explainabilityScopeAllCreationDates}${coverage}`
      }

      return scope.type
    }

    const dateScopeLabel = formatDateScope(dateScope)
    const planOriginLabel = {
      planner: isArabic ? '\u0645\u062e\u0637\u0637 \u0627\u0644\u0633\u0624\u0627\u0644' : 'Question planner',
      date_follow_up_rules: isArabic ? '\u0642\u0648\u0627\u0639\u062f \u0627\u0644\u0645\u062a\u0627\u0628\u0639\u0629 \u0627\u0644\u0632\u0645\u0646\u064a\u0629' : 'Date follow-up rules',
      context_override: isArabic ? '\u0633\u064a\u0627\u0642 \u0627\u0644\u062a\u062d\u062f\u064a\u062f \u0627\u0644\u0645\u062e\u062a\u0627\u0631' : 'Selected context override',
    }

    const appliedFilterEntries = Object.entries(plan.applied_filters || {})
      .filter(([key, value]) =>
        key !== 'selected_context' &&
        value !== null &&
        value !== undefined &&
        value !== ''
      )

    const appliedFilterValueLabels = {
      sort_by: {
        total_spending: t.explainabilitySpending,
        line_items: t.explainabilityLineItems,
      },
    }

    const appliedFilterKeyLabels = {
      sort_by: isArabic ? '\u0627\u0644\u062a\u0631\u062a\u064a\u0628' : 'Ranking',
    }

    const formatAppliedFilterValue = (key, item) =>
      appliedFilterValueLabels[key]?.[item] || String(item)

    const appliedFiltersLabel = appliedFilterEntries
      .map(([key, value]) => {
        const shown = Array.isArray(value)
          ? value.map((item) => formatAppliedFilterValue(key, item)).join(', ')
          : typeof value === 'object'
            ? JSON.stringify(value)
            : formatAppliedFilterValue(key, value)

        return `${labelFor(key, appliedFilterKeyLabels)}: ${shown}`
      })
      .join(' · ')

    const plannerSourceLabel = plan.planner_source === 'ollama'
      ? t.model
      : plan.planner_source === 'rules'
        ? t.rules
        : plan.planner_source || (isArabic ? 'غير محدد' : 'Not specified')

    const evidenceSources = evidence
      .map((item) => item.source_path)
      .filter(Boolean)
      .slice(0, 5)
      .join(' · ')

    const unavailableLabel = isArabic
      ? 'غير متاح في بيانات التفسير'
      : 'Not exposed in explanation payload'

    const availableLabel = isArabic ? 'البيانات متاحة' : 'TRACE AVAILABLE'

    const pipelineStages = [
      {
        key: 'question',
        code: '01',
        title: isArabic ? 'سؤال المستخدم' : 'USER QUESTION',
        headline: interpretation.question || unavailableLabel,
        available: Boolean(interpretation.question),
        status: interpretation.question ? availableLabel : unavailableLabel,
        details: [
          [isArabic ? 'السؤال الأصلي' : 'Original question', interpretation.question || unavailableLabel],
          [isArabic ? 'مصدر السياق' : 'Context source', contextSourceLabel],
        ],
      },
      {
        key: 'intent',
        code: '02',
        title: isArabic ? 'تحديد النية' : 'INTENT DETECTION',
        headline: intentLabel,
        available: Boolean(interpretation.effective_intent),
        status: interpretation.effective_intent ? availableLabel : unavailableLabel,
        details: [
          [isArabic ? 'النية المكتشفة' : 'Detected intent', intentLabel],
          [isArabic ? 'السياق مطبّق' : 'Context applied', interpretation.context_applied ? (isArabic ? 'نعم' : 'Yes') : (isArabic ? 'لا' : 'No')],
          [isArabic ? 'السياق المحدد' : 'Selected context', selectedContextLabel],
          [isArabic ? 'مصدر السياق' : 'Context source', contextSourceLabel],
        ],
      },
      {
        key: 'planner',
        code: '03',
        title: isArabic ? 'مخطط الذكاء الاصطناعي' : 'AI PLANNER',
        headline: plannerSourceLabel,
        available: Boolean(plan.planner_source || plan.plan_origin),
        status: (plan.planner_source || plan.plan_origin) ? availableLabel : unavailableLabel,
        details: [
          [isArabic ? 'مصدر التخطيط' : 'Planner source', plannerSourceLabel],
          [isArabic ? 'أصل الخطة' : 'Plan origin', labelFor(plan.plan_origin, planOriginLabel)],
          [isArabic ? 'الترتيب' : 'Ranking', plan.sort_by ? labelFor(plan.sort_by, { total_spending: t.explainabilitySpending, line_items: t.explainabilityLineItems }) : (isArabic ? 'غير محدد' : 'Not specified')],
        ],
      },
      {
        key: 'execution',
        code: '04',
        title: isArabic ? 'تنفيذ الاستعلام' : 'QUERY EXECUTION',
        headline: dateScopeLabel || (isArabic ? 'نطاق البيانات المحدد' : 'Analysis scope'),
        available: Boolean(dateScopeLabel || appliedFilterEntries.length || evidence.length),
        status: evidence.length
          ? (isArabic ? 'بيانات نتيجة مستلمة' : 'RESULT DATA RECEIVED')
          : unavailableLabel,
        details: [
          [isArabic ? 'النطاق الزمني' : 'Date scope', dateScopeLabel || (isArabic ? 'لم يُحدد نطاق زمني' : 'No explicit date scope')],
          [isArabic ? 'الفلاتر المطبقة' : 'Applied filters', appliedFiltersLabel || (isArabic ? 'لا توجد فلاتر إضافية مسجلة' : 'No additional filters recorded')],
          [isArabic ? 'شفافية التنفيذ' : 'Execution transparency', isArabic ? 'تفاصيل الاستعلام الداخلي غير مرفقة في الاستجابة الحالية.' : 'The low-level database execution trace is not included in the current response.'],
        ],
      },
      {
        key: 'evidence',
        code: '05',
        title: isArabic ? 'محرك الأدلة' : 'EVIDENCE ENGINE',
        headline: `${formatNumber(evidence.length)} ${isArabic ? 'مؤشرات فعلية' : 'evidence indicators'}`,
        available: evidence.length > 0,
        status: evidence.length ? availableLabel : unavailableLabel,
        details: [
          [isArabic ? 'عدد الأدلة' : 'Evidence count', formatNumber(evidence.length)],
          [isArabic ? 'مسارات المصدر' : 'Source paths', evidenceSources || unavailableLabel],
        ],
      },
      {
        key: 'result',
        code: '06',
        title: isArabic ? 'النتيجة النهائية' : 'FINAL RESULT',
        headline: labelFor(method.method_code, methodLabels) || unavailableLabel,
        available: Boolean(method.method_code || method.primary_metric),
        status: (method.method_code || method.primary_metric) ? availableLabel : unavailableLabel,
        details: [
          [isArabic ? 'المنهج الحسابي' : 'Calculation method', labelFor(method.method_code, methodLabels)],
          [isArabic ? 'المؤشر الرئيسي' : 'Primary metric', labelFor(method.primary_metric, metricLabels)],
          [isArabic ? 'التوصيات' : 'Recommendations', formatNumber(recommendations.length)],
          [isArabic ? 'القيود والتحذيرات' : 'Limitations and cautions', formatNumber(limitations.length)],
        ],
      },
    ]

    // Keep the ranking order returned by the backend.
    // These values are visualised, never recalculated.
    const rankedEvidenceItems = evidence.filter((item) =>
      item.metric === 'ranked_category' ||
      item.metric === 'ranked_line_item'
    )

    const evidenceSortMode =
      plan.sort_by || plan.applied_filters?.sort_by

    const rankedChartMetric = evidenceSortMode === 'total_spending'
      ? 'total_spending'
      : rankedEvidenceItems.some((item) => item.metric === 'ranked_line_item')
        ? 'line_item_record_count'
        : 'line_items'

    const rankedChartMetricLabel = rankedChartMetric === 'total_spending'
      ? t.explainabilitySpending
      : rankedChartMetric === 'line_item_record_count'
        ? (isArabic ? '\u062a\u0643\u0631\u0627\u0631 \u0633\u062c\u0644\u0627\u062a \u0627\u0644\u0628\u0646\u062f' : 'Line-item record count')
        : t.explainabilityLineItems

    const rankedChartRows = rankedEvidenceItems
      .map((item, index) => {
        const rawValue = item.details?.[rankedChartMetric]
        const numericValue = rawValue === null || rawValue === undefined
          ? Number.NaN
          : Number(rawValue)

        return {
          item,
          index,
          numericValue,
          displayLabel: item.metric === 'ranked_category'
            ? displayCategoryName(item.value, locale)
            : String(item.value ?? unavailableLabel),
        }
      })
      .filter((row) => Number.isFinite(row.numericValue))

    const rankedChartMaximum = rankedChartRows.reduce(
      (maximum, row) => Math.max(maximum, Math.abs(row.numericValue)),
      0,
    )

    // Each answer keeps its own selected evidence tab.
    const panelKey = String(
      interpretation.question || interpretation.effective_intent || 'analysis'
    )

    const panelHash = Array.from(panelKey)
      .reduce(
        (hash, character) =>
          ((hash * 31) + character.codePointAt(0)) >>> 0,
        7,
      )
      .toString(36)

    const panelId = `rushd-xai-${panelHash}`
    const activeExplainabilityTab = explainabilityTabs[panelKey] || 'analysis'

    const selectExplainabilityTab = (tab) => {
      setExplainabilityTabs((current) => ({
        ...current,
        [panelKey]: tab,
      }))
    }

    // Four visible mission stations retain all six original trace stages.
    const pipelineStations = [
      {
        code: '01',
        title: isArabic ? '\u0641\u0647\u0645 \u0627\u0644\u0637\u0644\u0628' : 'REQUEST ANALYSIS',
        summary: isArabic ? '\u0641\u0647\u0645 \u0627\u0644\u0633\u0624\u0627\u0644 \u0648\u062a\u062d\u062f\u064a\u062f \u0646\u064a\u062a\u0647' : 'Question and intent',
        stages: pipelineStages.slice(0, 2),
      },
      {
        code: '02',
        title: isArabic ? '\u0627\u0644\u062a\u062e\u0637\u064a\u0637' : 'AI PLANNING',
        summary: isArabic ? '\u0628\u0646\u0627\u0621 \u062e\u0637\u0629 \u0627\u0644\u062a\u0646\u0641\u064a\u0630' : 'Analysis plan',
        stages: pipelineStages.slice(2, 3),
      },
      {
        code: '03',
        title: isArabic ? '\u062a\u0646\u0641\u064a\u0630 \u0627\u0644\u0627\u0633\u062a\u0639\u0644\u0627\u0645' : 'QUERY EXECUTION',
        summary: isArabic ? '\u0646\u0637\u0627\u0642 \u0627\u0644\u062a\u0646\u0641\u064a\u0630 \u0648\u0627\u0644\u0641\u0644\u0627\u062a\u0631' : 'Scope and filters',
        stages: pipelineStages.slice(3, 4),
      },
      {
        code: '04',
        title: isArabic ? '\u0627\u0644\u0623\u062f\u0644\u0629 \u0648\u0627\u0644\u0646\u062a\u064a\u062c\u0629' : 'EVIDENCE & RESULT',
        summary: isArabic ? '\u0627\u0644\u0623\u062f\u0644\u0629 \u0648\u0627\u0644\u0645\u062e\u0631\u062c \u0627\u0644\u0646\u0647\u0627\u0626\u064a' : 'Evidence and final output',
        stages: pipelineStages.slice(4, 6),
      },
    ]

    const financialEvidence = evidence.find(
      (item) => item.unit === 'currency_amount'
    )

    const percentageEvidence = evidence.find(
      (item) => item.unit === 'percent'
    )

    const identityEvidence = evidence.find(
      (item) => item.metric === 'distinct_procurement_identities'
    )

    const volumeEvidence = evidence.find((item) =>
      [
        'procurement_records',
        'line_items',
        'categories_returned',
        'items_returned',
        'supplier_count',
      ].includes(item.metric)
    )

    const missionMetricCandidates = [
      financialEvidence || evidence[0],
      percentageEvidence || identityEvidence,
      volumeEvidence || evidence.find(
        (item) => item !== financialEvidence && item !== identityEvidence
      ),
    ]

    const missionMetricItems = missionMetricCandidates
      .filter(Boolean)
      .reduce((unique, item) => {
        if (!unique.some((existing) => existing.metric === item.metric)) {
          unique.push({
            ...item,
            displayLabel: labelFor(item.metric, metricLabels),
            displayValue: formatValue(item),
            shortCode: item.unit === 'currency_amount'
              ? 'FIN'
              : item.unit === 'percent'
                ? 'SHARE'
                : 'COUNT',
          })
        }

        return unique
      }, [])
      .slice(0, 3)

    // The visual share chart uses only positive returned ranking values.
    // Its denominator is the sum of the positive displayed rows.
    const rankedDonutRows = rankedChartRows.filter(
      (row) => row.numericValue > 0
    )

    const rankedDonutTotal = rankedDonutRows.reduce(
      (total, row) => total + row.numericValue,
      0,
    )

    const donutPalette = [
      '#00B878',
      '#4AA6DC',
      '#56C7C2',
      '#78A9E8',
      '#A4D9C8',
      '#74C6A6',
      '#3D8DBB',
      '#9AC6E2',
    ]

    let donutOffset = 0

    const rankedDonutSegments = rankedDonutRows.map((row, index) => {
      const share = rankedDonutTotal > 0
        ? (row.numericValue / rankedDonutTotal) * 100
        : 0

      const segment = {
        ...row,
        share,
        start: donutOffset,
        end: donutOffset + share,
        color: donutPalette[index % donutPalette.length],
      }

      donutOffset += share

      return segment
    })

    const rankedDonutGradient = rankedDonutSegments.length
      ? `conic-gradient(${rankedDonutSegments
          .map((segment) =>
            `${segment.color} ${segment.start}% ${segment.end}%`
          )
          .join(', ')})`
      : 'none'

    const formatShare = (value) =>
      `${new Intl.NumberFormat(isArabic ? 'ar-SA' : 'en-US', {
        minimumFractionDigits: 1,
        maximumFractionDigits: 1,
      }).format(value)}%`

    return (
      <details className="explainability-panel explainability-command-center" dir={isArabic ? 'rtl' : 'ltr'}>
        <summary>
          <span className="explainability-summary-title">{t.explainabilityTitle}</span>
          <span className="explainability-summary-hint">{t.explainabilityHint}</span>
        </summary>

        <div className="explainability-content">
          <div className="explainability-header">
            <div className="explainability-header-copy">
              <span className="explainability-kicker">
                {isArabic
                  ? '\u0634\u0641\u0627\u0641\u064a\u0629 \u0627\u0644\u062a\u062d\u0644\u064a\u0644 \u0648\u0642\u0627\u0628\u0644\u064a\u0629 \u0627\u0644\u062a\u062f\u0642\u064a\u0642'
                  : 'TRANSPARENCY & AUDIT'}
              </span>
              <h3>{t.explainabilityTitle}</h3>
              <p>
                {isArabic
                  ? '\u0631\u062d\u0644\u0629 \u0627\u0644\u062a\u062d\u0644\u064a\u0644 \u0645\u0646 \u0641\u0647\u0645 \u0627\u0644\u0633\u0624\u0627\u0644 \u0625\u0644\u0649 \u0627\u0644\u0623\u062f\u0644\u0629 \u0627\u0644\u0641\u0639\u0644\u064a\u0629 \u0648\u0645\u0635\u062f\u0631 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a.'
                  : 'A traceable journey from question interpretation to analytical evidence and source data.'}
              </p>
            </div>
            <div className="explainability-header-badge" dir="ltr" aria-label="RUSHD Explainable AI">
              <span>RUSHD</span>
              <strong>XAI</strong>
            </div>
          </div>

          <div className="xai-dual-board">

            {/* LEFT BOARD: MISSION CONTROL */}

            <section className="xai-mission-board" aria-label={isArabic ? 'مركز قيادة رُشد' : 'RUSHD AI Mission Control'}>

              <div className="xai-board-heading">
                <div>
                  <span className="xai-board-eyebrow">RUSHD AI / MISSION CONTROL</span>
                  <h4>{isArabic ? '\u0645\u0631\u0643\u0632 \u0642\u064a\u0627\u062f\u0629 \u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a' : 'Mission Control'}</h4>
                  <p>{isArabic ? '\u0631\u062d\u0644\u0629 \u0627\u0644\u062a\u062d\u0644\u064a\u0644 \u0645\u0646 \u0627\u0644\u0633\u0624\u0627\u0644 \u0625\u0644\u0649 \u0627\u0644\u0623\u062f\u0644\u0629 \u0627\u0644\u0641\u0639\u0644\u064a\u0629' : 'From the original question to traceable evidence'}</p>
                </div>

                <span className="xai-board-state">
                  <i />
                  {formatNumber(pipelineStages.filter((stage) => stage.available).length)} / 6
                  {' '}{isArabic ? '\u0645\u0631\u0627\u062d\u0644 \u0645\u062a\u0627\u062d\u0629' : 'TRACE STAGES'}
                </span>
              </div>

              <div className="xai-mission-route-line">
                <span>{isArabic ? '\u0631\u062d\u0644\u0629 \u0627\u0644\u0642\u0631\u0627\u0631 \u0627\u0644\u062a\u062d\u0644\u064a\u0644\u064a' : 'ANALYTICAL EXECUTION ROUTE'}</span>
                <span className="xai-route-endpoint">
                  {isArabic ? '\u0627\u0644\u0623\u062f\u0644\u0629 \u0627\u0644\u0641\u0639\u0644\u064a\u0629' : 'EVIDENCE OUTPUT'}
                </span>
              </div>

              <div className="xai-mission-stations" role="list">

                {pipelineStations.map((station) => (
                  <div className="xai-mission-station" key={station.code} role="listitem">

                    <div className="xai-mission-station-heading">
                      <span className="xai-mission-station-number">{station.code}</span>

                      <div>
                        <strong>{station.title}</strong>
                        <small>{station.summary}</small>
                      </div>
                    </div>

                    <div className="xai-mission-stage-stack">
                      {station.stages.map((stage) => (
                        <details
                          className={`xai-mission-stage${stage.available ? ' is-available' : ' is-unavailable'}`}
                          key={stage.key}
                          open={stage.key === 'question'}
                        >
                          <summary className="xai-mission-stage-summary">
                            <span className="explainability-route-marker xai-stage-marker">
                              {stage.code}
                            </span>

                            <span className="xai-stage-copy">
                              <span className="xai-stage-kicker">{stage.title}</span>
                              <strong>{stage.headline}</strong>
                            </span>

                            <span className="xai-stage-state">
                              {stage.available
                                ? (isArabic ? '\u0645\u062a\u0627\u062d' : 'READY')
                                : (isArabic ? '\u063a\u064a\u0631 \u0645\u062a\u0627\u062d' : 'N/A')}
                            </span>
                          </summary>

                          <div className="xai-stage-details">
                            <span className="xai-stage-detail-caption">
                              {isArabic ? '\u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u062a\u062a\u0628\u0639' : 'TRACE DETAILS'}
                            </span>

                            <dl>
                              {stage.details
                                .filter(([, value]) =>
                                  value !== null &&
                                  value !== undefined &&
                                  value !== ''
                                )
                                .map(([label, value], index) => (
                                  <div className="xai-stage-detail-row" key={`${stage.key}-${index}`}>
                                    <dt>{label}</dt>
                                    <dd dir="auto">{String(value)}</dd>
                                  </div>
                                ))}
                            </dl>
                          </div>
                        </details>
                      ))}
                    </div>

                  </div>
                ))}

              </div>

              <div className="xai-mission-metrics-heading">
                <span>{isArabic ? '\u0645\u0624\u0634\u0631\u0627\u062a \u0646\u062a\u064a\u062c\u0629 \u0627\u0644\u062a\u062d\u0644\u064a\u0644' : 'ANALYSIS OUTPUT METRICS'}</span>
                <bdi>{formatNumber(evidence.length)} {isArabic ? '\u0623\u062f\u0644\u0629' : 'EVIDENCE ITEMS'}</bdi>
              </div>

              {missionMetricItems.length > 0 ? (
                <div className="xai-mission-metrics">
                  {missionMetricItems.map((item, index) => (
                    <article className={`xai-mission-metric-card metric-${index + 1}`} key={item.metric}>
                      <div className="xai-metric-card-top">
                        <span>{item.displayLabel}</span>
                        <bdi>{item.shortCode}</bdi>
                      </div>

                      <strong dir="auto">{item.displayValue}</strong>

                      {item.source_path && (
                        <small dir="ltr">{item.source_path}</small>
                      )}
                    </article>
                  ))}
                </div>
              ) : (
                <p className="xai-empty-state">{t.explainabilityNoEvidence}</p>
              )}

              <div className="xai-transparency-strip">
                <span className="xai-transparency-check" aria-hidden="true">✓</span>

                <div>
                  <strong>
                    {isArabic ? '\u0634\u0641\u0627\u0641\u064a\u0629 \u0643\u0627\u0645\u0644\u0629: \u0627\u0644\u0646\u062a\u0627\u0626\u062c \u0645\u0631\u062a\u0628\u0637\u0629 \u0628\u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u062a\u062d\u0644\u064a\u0644' : 'Evidence-linked analytical output'}
                  </strong>

                  <small>
                    {formatNumber(evidence.length)}
                    {' '}{isArabic ? '\u0645\u0624\u0634\u0631\u0627\u062a \u0645\u0633\u062a\u0644\u0645\u0629 \u0645\u0646 \u0645\u062d\u0631\u0643 \u0627\u0644\u0623\u062f\u0644\u0629' : 'indicators received from the evidence engine'}
                  </small>
                </div>
              </div>

            </section>

            {/* RIGHT BOARD: ANALYTICAL EVIDENCE */}

            <section className="xai-evidence-board" aria-label={isArabic ? 'لوحة الأدلة التحليلية' : 'Analytical Evidence Board'}>

              <div className="xai-board-heading">
                <div>
                  <span className="xai-board-eyebrow">RUSHD AI / EVIDENCE INTELLIGENCE</span>
                  <h4>{isArabic ? '\u0644\u0648\u062d\u0629 \u0627\u0644\u0623\u062f\u0644\u0629 \u0627\u0644\u062a\u062d\u0644\u064a\u0644\u064a\u0629' : 'Analytical Evidence Board'}</h4>
                  <p>{isArabic ? '\u0627\u0644\u0623\u062f\u0644\u0629 \u0648\u0627\u0644\u0645\u0646\u0647\u062c\u064a\u0629 \u0648\u0645\u0635\u0627\u062f\u0631 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a' : 'Evidence, methodology and data lineage'}</p>
                </div>

                <span className="xai-board-evidence-count">
                  {formatNumber(evidence.length)}
                </span>
              </div>

              <div className="xai-evidence-tabs" role="tablist" aria-label={isArabic ? '\u0623\u0642\u0633\u0627\u0645 \u0627\u0644\u0623\u062f\u0644\u0629' : 'Evidence board sections'}>

                <button
                  type="button"
                  role="tab"
                  id={`${panelId}-tab-analysis`}
                  aria-selected={activeExplainabilityTab === 'analysis'}
                  aria-controls={`${panelId}-analysis`}
                  className={`xai-evidence-tab${activeExplainabilityTab === 'analysis' ? ' is-active' : ''}`}
                  onClick={() => selectExplainabilityTab('analysis')}
                >
                  {isArabic ? '\u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0646\u062a\u0627\u0626\u062c' : 'RESULT ANALYSIS'}
                </button>

                <button
                  type="button"
                  role="tab"
                  id={`${panelId}-tab-method`}
                  aria-selected={activeExplainabilityTab === 'method'}
                  aria-controls={`${panelId}-method`}
                  className={`xai-evidence-tab${activeExplainabilityTab === 'method' ? ' is-active' : ''}`}
                  onClick={() => selectExplainabilityTab('method')}
                >
                  {isArabic ? '\u062a\u0641\u0627\u0635\u064a\u0644 \u0627\u0644\u0645\u0646\u0647\u062c\u064a\u0629' : 'METHODOLOGY'}
                </button>

                <button
                  type="button"
                  role="tab"
                  id={`${panelId}-tab-source`}
                  aria-selected={activeExplainabilityTab === 'source'}
                  aria-controls={`${panelId}-source`}
                  className={`xai-evidence-tab${activeExplainabilityTab === 'source' ? ' is-active' : ''}`}
                  onClick={() => selectExplainabilityTab('source')}
                >
                  {isArabic ? '\u0645\u0635\u062f\u0631 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a' : 'DATA SOURCE'}
                </button>

                <button
                  type="button"
                  role="tab"
                  id={`${panelId}-tab-audit`}
                  aria-selected={activeExplainabilityTab === 'audit'}
                  aria-controls={`${panelId}-audit`}
                  className={`xai-evidence-tab${activeExplainabilityTab === 'audit' ? ' is-active' : ''}`}
                  onClick={() => selectExplainabilityTab('audit')}
                >
                  {isArabic ? '\u0633\u062c\u0644 \u0627\u0644\u062a\u062f\u0642\u064a\u0642' : 'AUDIT TRACE'}
                </button>

              </div>

              {/* TAB 1: RESULT ANALYSIS */}

              <div
                id={`${panelId}-analysis`}
                className="xai-tab-panel"
                role="tabpanel"
                aria-labelledby={`${panelId}-tab-analysis`}
                hidden={activeExplainabilityTab !== 'analysis'}
              >

                <section className="explainability-section explainability-evidence-section xai-tab-section">

                  <div className="explainability-section-heading">
                    <span className="explainability-section-index">01</span>

                    <div>
                      <h4>{t.explainabilityEvidence}</h4>
                      <p>
                        {isArabic
                          ? '\u0627\u0644\u0645\u0624\u0634\u0631\u0627\u062a \u0627\u0644\u0641\u0639\u0644\u064a\u0629 \u0627\u0644\u0645\u0633\u062a\u062e\u0631\u062c\u0629 \u0645\u0646 \u0646\u062a\u064a\u062c\u0629 \u0627\u0644\u062a\u062d\u0644\u064a\u0644.'
                          : 'Measured indicators returned by the executed analysis.'}
                      </p>
                    </div>
                  </div>

                  {evidence.length ? (
                    <div className="xai-evidence-context-list">
                      {evidence
                        .map((item, index) => ({ item, index }))
                        .filter(({ item }) =>
                          rankedChartRows.length === 0 ||
                          !['ranked_category', 'ranked_line_item'].includes(item.metric)
                        )
                        .map(({ item, index }) => (
                          <article
                            className="xai-evidence-context-row"
                            key={item.source_path || `${item.metric}-${index}`}
                          >
                            <span className="xai-evidence-context-rank">
                              {String(index + 1).padStart(2, '0')}
                            </span>

                            <div className="xai-evidence-context-main">
                              <div className="xai-evidence-context-heading">
                                <span>{labelFor(item.metric, metricLabels)}</span>
                                <strong dir="auto">{formatValue(item)}</strong>
                              </div>

                              {item.details && Object.keys(item.details).length > 0 && (
                                <div className="xai-evidence-context-details">
                                  {Object.entries(item.details).map(([key, value]) => (
                                    <span key={key}>{formatDetail(key, value)}</span>
                                  ))}
                                </div>
                              )}

                              {item.source_path && (
                                <code className="xai-evidence-context-source" dir="ltr">
                                  {item.source_path}
                                </code>
                              )}
                            </div>
                          </article>
                        ))}

                      {rankedChartRows.length > 0 && (
                        <div className="xai-evidence-context-note">
                          <strong>{formatNumber(rankedChartRows.length)}</strong>
                          <span>
                            {isArabic
                              ? '\u0646\u062a\u0627\u0626\u062c \u0645\u0631\u062a\u0628\u0629 \u0645\u0639\u0631\u0648\u0636\u0629 \u0623\u062f\u0646\u0627\u0647 \u0645\u0639 \u0627\u0644\u0645\u0628\u0644\u063a \u0648\u0645\u0624\u0634\u0631\u0627\u062a \u0627\u0644\u0634\u0631\u0627\u0621.'
                              : 'Ranked results are presented below with spending and purchase indicators.'}
                          </span>
                        </div>
                      )}
                    </div>
                  ) : (
                    <p className="xai-empty-state">{t.explainabilityNoEvidence}</p>
                  )}

                </section>

                {rankedChartRows.length > 0 && (
                  <div
                    className="xai-evidence-lab"
                    aria-label={isArabic ? '\u0645\u062e\u062a\u0628\u0631 \u062a\u0631\u062a\u064a\u0628 \u0627\u0644\u0623\u062f\u0644\u0629' : 'Evidence ranking lab'}
                  >

                    <div className="xai-evidence-lab-heading">
                      <div>
                        <span className="xai-evidence-lab-kicker">
                          {isArabic ? '\u062a\u062d\u0644\u064a\u0644 \u0628\u0635\u0631\u064a \u0644\u0644\u0623\u062f\u0644\u0629' : 'VISUAL EVIDENCE ANALYTICS'}
                        </span>

                        <h5>
                          {isArabic ? '\u0645\u0642\u0627\u0631\u0646\u0629 \u0627\u0644\u0646\u062a\u0627\u0626\u062c \u0627\u0644\u0645\u0631\u062a\u0628\u0629' : 'Ranked results comparison'}
                        </h5>

                        <p>
                          {isArabic
                            ? '\u0645\u0642\u0627\u0631\u0646\u0629 \u0627\u0644\u0642\u064a\u0645 \u0627\u0644\u0645\u0639\u0627\u062f\u0629 \u0645\u0646 \u0645\u062d\u0631\u0643 \u0627\u0644\u0623\u062f\u0644\u0629.'
                            : 'Compare the ranked values returned by the evidence engine.'}
                        </p>
                      </div>

                      <span className="xai-evidence-lab-metric">
                        {rankedChartMetricLabel}
                      </span>
                    </div>

                    <div className="xai-evidence-visual-grid">

                      {rankedDonutSegments.length > 1 ? (
                        <div className="xai-evidence-share-card">
                          <span className="xai-evidence-share-title">
                            {isArabic ? '\u062a\u0648\u0632\u064a\u0639 \u0627\u0644\u0642\u064a\u0645 \u0627\u0644\u0645\u0639\u0631\u0648\u0636\u0629' : 'DISPLAYED VALUE DISTRIBUTION'}
                          </span>

                          <div
                            className="xai-evidence-donut"
                            role="img"
                            aria-label={isArabic ? '\u062a\u0648\u0632\u064a\u0639 \u0642\u064a\u0645 \u0627\u0644\u0646\u062a\u0627\u0626\u062c \u0627\u0644\u0645\u0639\u0631\u0648\u0636\u0629' : 'Distribution of displayed ranked values'}
                            style={{ background: rankedDonutGradient }}
                          >
                            <div className="xai-evidence-donut-center">
                              <strong>
                                {formatNumber(rankedDonutSegments.length)}
                              </strong>
                              <span>
                                {isArabic ? '\u0646\u062a\u0627\u0626\u062c' : 'RESULTS'}
                              </span>
                            </div>
                          </div>

                          <div className="xai-evidence-share-list">
                            {rankedDonutSegments.slice(0, 5).map((segment) => (
                              <div className="xai-evidence-share-row" key={segment.item.source_path || segment.index}>
                                <span
                                  className="xai-evidence-share-dot"
                                  style={{ backgroundColor: segment.color }}
                                />

                                <bdi>{segment.displayLabel}</bdi>
                                <strong>{formatShare(segment.share)}</strong>
                              </div>
                            ))}
                          </div>

                          <p className="xai-evidence-share-note">
                            {isArabic
                              ? '\u0627\u0644\u0646\u0633\u0628 \u0645\u062d\u0633\u0648\u0628\u0629 \u0645\u0646 \u0645\u062c\u0645\u0648\u0639 \u0627\u0644\u0642\u064a\u0645 \u0627\u0644\u0645\u0648\u062c\u0628\u0629 \u0627\u0644\u0645\u0639\u0631\u0648\u0636\u0629 \u0641\u0642\u0637.'
                              : 'Shares use positive values among the displayed ranked results only.'}
                          </p>
                        </div>
                      ) : (
                        <div className="xai-evidence-share-card xai-evidence-share-empty">
                          <span className="xai-evidence-share-title">
                            {isArabic ? '\u0627\u0644\u062a\u0648\u0632\u064a\u0639 \u0627\u0644\u0646\u0633\u0628\u064a' : 'RELATIVE DISTRIBUTION'}
                          </span>

                          <p>
                            {isArabic
                              ? '\u064a\u062a\u0637\u0644\u0628 \u0627\u0644\u0631\u0633\u0645 \u0642\u064a\u0645\u062a\u064a\u0646 \u0645\u0648\u062c\u0628\u062a\u064a\u0646 \u0639\u0644\u0649 \u0627\u0644\u0623\u0642\u0644 \u0645\u0646 \u0627\u0644\u0646\u062a\u0627\u0626\u062c \u0627\u0644\u0645\u0639\u0631\u0648\u0636\u0629.'
                              : 'At least two positive ranked values are required to display a meaningful distribution.'}
                          </p>
                        </div>
                      )}

                      <div className="xai-evidence-ranking-list">
                        {rankedChartRows.map((row) => {
                          const barWidth = rankedChartMaximum > 0
                            ? `${Math.max(2, Math.min(100, Math.abs(row.numericValue) / rankedChartMaximum * 100))}%`
                            : '0%'

                          const formattedValue = rankedChartMetric === 'total_spending'
                            ? formatAmount(row.numericValue)
                            : formatNumber(row.numericValue)

                          const rank = row.item.details?.rank ?? row.index + 1
                          const lineItems = row.item.details?.line_items
                          const compositeIdentityCount = row.item.details?.order_count
                          const recordedSpending = row.item.details?.total_spending

                          const hasRecordedSpending =
                            recordedSpending !== null &&
                            recordedSpending !== undefined &&
                            recordedSpending !== '' &&
                            Number.isFinite(Number(recordedSpending))

                          const hasLineItems =
                            lineItems !== null &&
                            lineItems !== undefined &&
                            lineItems !== '' &&
                            Number.isFinite(Number(lineItems))

                          const hasCompositeIdentityCount =
                            compositeIdentityCount !== null &&
                            compositeIdentityCount !== undefined &&
                            compositeIdentityCount !== '' &&
                            Number.isFinite(Number(compositeIdentityCount))

                          return (
                            <details
                              className={`xai-evidence-row${row.numericValue < 0 ? ' is-negative' : ''}${Number(rank) === 1 ? ' is-top-ranked' : ''}`}
                              key={row.item.source_path || `${row.item.metric}-${row.index}`}
                            >
                              <summary className="xai-evidence-row-summary">
                                <div className="xai-evidence-row-heading">
                                  <span className="xai-evidence-row-rank">
                                    {String(rank).padStart(2, '0')}
                                  </span>

                                  <bdi className="xai-evidence-row-name">
                                    {row.displayLabel}
                                  </bdi>

                                  <strong className="xai-evidence-row-value" dir="auto">
                                    {formattedValue}
                                  </strong>
                                </div>

                                <div
                                  className="xai-evidence-bar-track"
                                  role="img"
                                  aria-label={`${row.displayLabel}: ${rankedChartMetricLabel}${formattedValue}`}
                                >
                                  <span
                                    className="xai-evidence-bar"
                                    style={{ width: barWidth }}
                                  />
                                </div>
                              <div className="xai-evidence-row-meta">
                                {hasRecordedSpending && rankedChartMetric !== 'total_spending' && (
                                  <span>
                                    <strong>{formatAmount(Number(recordedSpending))}</strong>
                                    <small>{isArabic ? '\u0627\u0644\u0645\u0628\u0644\u063a \u0627\u0644\u0645\u0633\u062c\u0644' : 'Recorded spending'}</small>
                                  </span>
                                )}

                                {hasLineItems && (
                                  <span>
                                    <strong>{formatNumber(lineItems)}</strong>
                                    <small>{isArabic ? '\u0628\u0646\u0648\u062f \u0627\u0644\u0634\u0631\u0627\u0621' : 'Purchase line items'}</small>
                                  </span>
                                )}

                                {hasCompositeIdentityCount && (
                                  <span>
                                    <strong>{formatNumber(compositeIdentityCount)}</strong>
                                    <small>{isArabic ? '\u0647\u0648\u064a\u0627\u062a \u0634\u0631\u0627\u0621 \u0645\u0631\u0643\u0628\u0629' : 'Composite purchase identities'}</small>
                                  </span>
                                )}
                              </div>
                              </summary>

                              <div className="xai-evidence-row-details">

                                <div className="xai-evidence-row-detail-list">
                                  {Object.entries(row.item.details || {}).map(([key, value]) => (
                                    <span key={key}>{formatDetail(key, value)}</span>
                                  ))}
                                </div>

                                {row.item.source_path && (
                                  <div className="xai-evidence-source-path">
                                    <span>
                                      {isArabic ? '\u0645\u0633\u0627\u0631 \u0627\u0644\u0645\u0635\u062f\u0631' : 'SOURCE PATH'}
                                    </span>

                                    <code dir="ltr">{row.item.source_path}</code>
                                  </div>
                                )}

                              </div>
                            </details>
                          )
                        })}
                      </div>

                    </div>

                    <p className="xai-evidence-lab-footnote">
                      {isArabic
                        ? '\u0637\u0648\u0644 \u0627\u0644\u0634\u0631\u064a\u0637 \u0646\u0633\u0628\u064a \u0625\u0644\u0649 \u0623\u0643\u0628\u0631 \u0642\u064a\u0645\u0629\u060c \u0645\u0639 \u0627\u0644\u062d\u0641\u0627\u0638 \u0639\u0644\u0649 \u062a\u0631\u062a\u064a\u0628 \u0627\u0644\u0645\u0635\u062f\u0631.'
                        : 'Bar lengths are relative to the largest returned value. Original backend ranking order is preserved.'}
                    </p>

                  </div>
                )}

              </div>

              {/* TAB 2: CALCULATION METHODOLOGY */}

              <div
                id={`${panelId}-method`}
                className="xai-tab-panel"
                role="tabpanel"
                aria-labelledby={`${panelId}-tab-method`}
                hidden={activeExplainabilityTab !== 'method'}
              >

                <section className="explainability-section explainability-method-section xai-tab-section">

                  <div className="explainability-section-heading">
                    <span className="explainability-section-index">02</span>

                    <div>
                      <h4>{t.explainabilityMethod}</h4>
                      <p>
                        {isArabic
                          ? '\u0627\u0644\u0625\u062c\u0631\u0627\u0621 \u0627\u0644\u062d\u0633\u0627\u0628\u064a \u0627\u0644\u0645\u0637\u0628\u0651\u0642 \u0644\u0625\u0646\u062a\u0627\u062c \u0627\u0644\u0646\u062a\u064a\u062c\u0629.'
                          : 'The calculation procedure used to produce the result.'}
                      </p>
                    </div>

                    <span className="explainability-method-tag" dir="ltr">METHOD TRACE</span>
                  </div>

                  <div className="explainability-method-readout">
                    <span>{isArabic ? '\u0627\u0644\u0625\u062c\u0631\u0627\u0621 \u0627\u0644\u0645\u0646\u0641\u0651\u0630' : 'EXECUTED METHOD'}</span>

                    <strong>{labelFor(method.method_code, methodLabels)}</strong>

                    <small>
                      {isArabic ? '\u0627\u0644\u0645\u0624\u0634\u0631 \u0627\u0644\u0631\u0626\u064a\u0633\u064a' : 'Primary metric'}:
                      {' '}{labelFor(method.primary_metric, metricLabels)}
                    </small>
                  </div>

                  {Array.isArray(method.order_identity_fields) && method.order_identity_fields.length > 0 && (
                    <div className="xai-method-fields">
                      <span>{t.explainabilityIdentityFields}</span>
                      <code dir="ltr">{method.order_identity_fields.join(' + ')}</code>
                    </div>
                  )}

                  {appliedFilterEntries.length > 0 && (
                    <div className="xai-method-fields">
                      <span>{isArabic ? '\u0645\u0639\u0627\u064a\u064a\u0631 \u0627\u0644\u062a\u0646\u0641\u064a\u0630' : 'APPLIED EXECUTION FILTERS'}</span>

                      {appliedFilterEntries.map(([key, value]) => (
                        <code key={key}>
                          {labelFor(key, appliedFilterKeyLabels)}: {
                            Array.isArray(value)
                              ? value.map((item) => formatAppliedFilterValue(key, item)).join(', ')
                              : formatAppliedFilterValue(key, value)
                          }
                        </code>
                      ))}
                    </div>
                  )}

                </section>

              </div>

              {/* TAB 3: DATA SOURCE AND LINEAGE */}

              <div
                id={`${panelId}-source`}
                className="xai-tab-panel"
                role="tabpanel"
                aria-labelledby={`${panelId}-tab-source`}
                hidden={activeExplainabilityTab !== 'source'}
              >

                <section className="explainability-section explainability-provenance-section xai-tab-section">

                  <div className="explainability-section-heading">
                    <span className="explainability-section-index">03</span>

                    <div>
                      <h4>{t.explainabilityProvenance}</h4>
                      <p>
                        {isArabic
                          ? '\u0645\u0635\u062f\u0631 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u0648\u062d\u0642\u0648\u0644 \u0627\u0644\u062a\u062d\u0644\u064a\u0644.'
                          : 'Source registry and analytical field lineage.'}
                      </p>
                    </div>

                    <span className="explainability-source-stamp" dir="ltr">
                      <i />
                      {provenance.source_type === 'mongodb_collection'
                        ? 'MONGODB'
                        : provenance.source_type || 'NOT SPECIFIED'}
                    </span>
                  </div>

                  <div className="explainability-provenance-grid">
                    {provenanceRows.map(([label, value]) => (
                      <div className="explainability-provenance-field" key={label}>
                        <span>{label}</span>
                        <bdi>{value}</bdi>
                      </div>
                    ))}

                    {Array.isArray(provenance.order_identity_fields) && provenance.order_identity_fields.length > 0 && (
                      <div className="explainability-provenance-field is-wide">
                        <span>{t.explainabilityIdentityFields}</span>
                        <bdi dir="ltr">{provenance.order_identity_fields.join(' + ')}</bdi>
                      </div>
                    )}

                    {Array.isArray(provenance.category_field_priority) && provenance.category_field_priority.length > 0 && (
                      <div className="explainability-provenance-field is-wide">
                        <span>{t.explainabilityCategoryFields}</span>
                        <bdi dir="ltr">{provenance.category_field_priority.join(' / ')}</bdi>
                      </div>
                    )}
                  </div>

                </section>

              </div>

              {/* TAB 4: AUDIT TRACE */}

              <div
                id={`${panelId}-audit`}
                className="xai-tab-panel"
                role="tabpanel"
                aria-labelledby={`${panelId}-tab-audit`}
                hidden={activeExplainabilityTab !== 'audit'}
              >

                <section className="explainability-section xai-audit-section xai-tab-section">

                  <div className="explainability-section-heading">
                    <span className="explainability-section-index">04</span>

                    <div>
                      <h4>{isArabic ? '\u0633\u062c\u0644 \u0627\u0644\u062a\u062f\u0642\u064a\u0642 \u0648\u0645\u0633\u0627\u0631 \u0627\u0644\u062a\u0646\u0641\u064a\u0630' : 'Audit trail & execution trace'}</h4>
                      <p>
                        {isArabic
                          ? '\u062a\u062a\u0628\u0639 \u0627\u0644\u0633\u064a\u0627\u0642 \u0648\u0627\u0644\u062a\u062e\u0637\u064a\u0637 \u0648\u0645\u0635\u0627\u062f\u0631 \u0627\u0644\u0623\u062f\u0644\u0629.'
                          : 'Trace the interpretation, planning, scope and evidence references.'}
                      </p>
                    </div>
                  </div>

                  <div className="xai-audit-grid">

                    <div className="xai-audit-field">
                      <span>{isArabic ? '\u0627\u0644\u0633\u0624\u0627\u0644 \u0627\u0644\u0623\u0635\u0644\u064a' : 'ORIGINAL QUESTION'}</span>
                      <strong dir="auto">{interpretation.question || unavailableLabel}</strong>
                    </div>

                    <div className="xai-audit-field">
                      <span>{isArabic ? '\u0627\u0644\u0646\u064a\u0629 \u0627\u0644\u0645\u062d\u062f\u062f\u0629' : 'DETECTED INTENT'}</span>
                      <strong>{intentLabel}</strong>
                    </div>

                    <div className="xai-audit-field">
                      <span>{isArabic ? '\u0645\u0635\u062f\u0631 \u0627\u0644\u062a\u062e\u0637\u064a\u0637' : 'PLANNER SOURCE'}</span>
                      <strong>{plannerSourceLabel}</strong>
                    </div>

                    <div className="xai-audit-field">
                      <span>{isArabic ? '\u0627\u0644\u0646\u0637\u0627\u0642 \u0627\u0644\u0632\u0645\u0646\u064a' : 'ANALYSIS DATE SCOPE'}</span>
                      <strong>{dateScopeLabel || (isArabic ? '\u0644\u0645 \u064a\u062d\u062f\u062f' : 'Not specified')}</strong>
                    </div>

                    <div className="xai-audit-field">
                      <span>{isArabic ? '\u0627\u0644\u0641\u0644\u0627\u062a\u0631 \u0627\u0644\u0645\u0637\u0628\u0642\u0629' : 'APPLIED FILTERS'}</span>
                      <strong>{appliedFiltersLabel || (isArabic ? '\u0644\u0627 \u062a\u0648\u062c\u062f \u0641\u0644\u0627\u062a\u0631 \u0625\u0636\u0627\u0641\u064a\u0629 \u0645\u0633\u062c\u0644\u0629' : 'No additional filters recorded')}</strong>
                    </div>

                    <div className="xai-audit-field">
                      <span>{isArabic ? '\u0645\u0633\u0627\u0631\u0627\u062a \u0645\u0635\u0627\u062f\u0631 \u0627\u0644\u0623\u062f\u0644\u0629' : 'EVIDENCE SOURCE PATHS'}</span>
                      <strong dir="ltr">{evidenceSources || unavailableLabel}</strong>
                    </div>

                  </div>

                  <div className="xai-audit-execution-note">
                    <span className="xai-audit-note-indicator" />

                    <div>
                      <strong>{isArabic ? '\u0634\u0641\u0627\u0641\u064a\u0629 \u062d\u062f\u0648\u062f \u0627\u0644\u062a\u0646\u0641\u064a\u0630' : 'EXECUTION TRACE AVAILABILITY'}</strong>
                      <p>
                        {isArabic
                          ? '\u062a\u0641\u0627\u0635\u064a\u0644 \u0627\u0644\u0627\u0633\u062a\u0639\u0644\u0627\u0645 \u0627\u0644\u0645\u0646\u062e\u0641\u0636 \u0627\u0644\u0645\u0633\u062a\u0648\u0649 \u0644\u0642\u0627\u0639\u062f\u0629 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u063a\u064a\u0631 \u0645\u0636\u0645\u0646\u0629 \u0641\u064a \u0627\u0644\u0627\u0633\u062a\u062c\u0627\u0628\u0629 \u0627\u0644\u062d\u0627\u0644\u064a\u0629.'
                          : 'The low-level database execution trace is not included in the current response.'}
                      </p>
                    </div>
                  </div>

                  {(recommendations.length > 0 || limitations.length > 0) && (
                    <div className="xai-audit-notes">

                      {recommendations.length > 0 && (
                        <div className="xai-audit-note-group is-recommendation">
                          <h5>{t.explainabilityRecommendations}</h5>
                          <ul>
                            {recommendations.map((item, index) => (
                              <li key={`${item.code}-${index}`}>
                                {labelFor(item.code, recommendationLabels)}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {limitations.length > 0 && (
                        <div className="xai-audit-note-group is-limitation">
                          <h5>{t.explainabilityLimitations}</h5>
                          <ul>
                            {limitations.map((item) => (
                              <li key={item}>{labelFor(item, limitationLabels)}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                    </div>
                  )}

                </section>

              </div>

            </section>

          </div>        </div>
      </details>
    )
  }

  function renderAskAnswer(result) {
    if (!result) return t.noAnswer

    const data = result.data || {}

    if (result.intent === 'procurement_insights') {
      const summary = data.summary || {}
      const startDate = summary.earliest_creation_date
        ? String(summary.earliest_creation_date).slice(0, 10)
        : ''
      const endDate = summary.latest_creation_date
        ? String(summary.latest_creation_date).slice(0, 10)
        : ''

      return isArabic
        ? `أُعدّ تقرير تحليلي منهجي من ${formatNumber(summary.total_records)} سجلات مصدر، باستخدام تواريخ الإنشاء من ${startDate} إلى ${endDate}. المصدر هو بيانات المشتريات العامة لولاية كاليفورنيا للفترة 2012–2015، وليست بيانات المشتريات الحكومية السعودية.`
        : `A deterministic procurement insights report was calculated from ${formatNumber(summary.total_records)} source records, using creation dates from ${startDate} through ${endDate}. The source is California public procurement data for 2012–2015, not Saudi government procurement data.`
    }

    const datePeriod = (startDate, endDate) => {
      if (startDate && endDate) {
        if (startDate === endDate) {
          return isArabic
            ? ` \u0641\u064a \u062a\u0627\u0631\u064a\u062e ${startDate}`
            : ` on ${startDate}`
        }

        return isArabic
          ? ` \u062e\u0644\u0627\u0644 \u0627\u0644\u0641\u062a\u0631\u0629 \u0645\u0646 ${startDate} \u0625\u0644\u0649 ${endDate}`
          : ` from ${startDate} through ${endDate}`
      }

      if (!startDate && !endDate) {
        return isArabic
          ? ' \u0636\u0645\u0646 \u062c\u0645\u064a\u0639 \u0627\u0644\u062a\u0648\u0627\u0631\u064a\u062e \u0627\u0644\u0645\u062a\u0627\u062d\u0629'
          : ' across all available dates'
      }

      if (startDate) {
        return isArabic
          ? ` \u0627\u0628\u062a\u062f\u0627\u0621\u064b \u0645\u0646 ${startDate}`
          : ` from ${startDate}`
      }

      return isArabic
        ? ` \u062d\u062a\u0649 \u062a\u0627\u0631\u064a\u062e ${endDate}`
        : ` through ${endDate}`
    }

    if (result.intent === 'overview') {
      return isArabic
        ? `تتضمن مجموعة البيانات ${formatNumber(data.total_records)} سجلًا من سجلات المصدر، منها ${formatNumber(data.total_line_items)} بند مشتريات فعلي، و${formatNumber(data.total_orders)} هوية مركبة للمشتريات، بإجمالي إنفاق مسجل قدره ${formatAmount(data.total_spending)}.`
        : `The dataset contains ${formatNumber(data.total_records)} source records, including ${formatNumber(data.total_line_items)} procurement line items, ${formatNumber(data.total_orders)} distinct procurement identities, and total recorded spending of ${formatAmount(data.total_spending)}.`
    }

    if (result.intent === 'orders_by_date') {
      const period = datePeriod(data.start_date, data.end_date)

      return isArabic
        ? `بلغ عدد الهويات المركبة للمشتريات ${formatNumber(data.order_count)}${period}، ضمن ${formatNumber(data.record_count)} سجلًا من سجلات المصدر، منها ${formatNumber(data.line_item_count)} بند مشتريات فعلي.`
        : `There are ${formatNumber(data.order_count)} distinct procurement identities${period}, across ${formatNumber(data.record_count)} source records including ${formatNumber(data.line_item_count)} procurement line items.`
    }

    if (result.intent === 'highest_spending_quarter') {
      const row = data.highest_spending_quarter

      if (!row) {
        return isArabic
          ? '\u0644\u0645 \u064a\u062a\u0645 \u0627\u0644\u0639\u062b\u0648\u0631 \u0639\u0644\u0649 \u0633\u062c\u0644\u0627\u062a \u0625\u0646\u0641\u0627\u0642 \u0645\u0624\u0631\u062e\u0629.'
          : 'No dated spending records were found.'
      }

      const quarter = Math.trunc(Number(row.quarter))

      return isArabic
        ? `\u0623\u0639\u0644\u0649 \u0631\u0628\u0639 \u0645\u0646 \u062d\u064a\u062b \u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0647\u0648 Q${quarter} \u0644\u0639\u0627\u0645 ${row.year}\u060c \u0628\u0625\u062c\u0645\u0627\u0644\u064a \u0625\u0646\u0641\u0627\u0642 \u0645\u0633\u062c\u0644 \u0642\u062f\u0631\u0647 ${formatAmount(row.total_spending)}.`
        : `The highest-spending quarter is Q${quarter} ${row.year}, with recorded spending of ${formatAmount(row.total_spending)}.`
    }

    if (result.intent === 'quarter_details' && data.selected_quarter) {
      const row = data.selected_quarter
      const quarter = Math.trunc(Number(row.quarter))

      return isArabic
        ? `\u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0645\u062d\u062f\u062f \u0647\u0648 Q${quarter} \u0644\u0639\u0627\u0645 ${row.year}\u060c \u0628\u0625\u062c\u0645\u0627\u0644\u064a \u0625\u0646\u0641\u0627\u0642 \u0645\u0633\u062c\u0644 \u0642\u062f\u0631\u0647 ${formatAmount(row.total_spending)}\u060c \u0648\u064a\u0634\u0645\u0644 ${formatNumber(row.order_count)} \u0647\u0648\u064a\u0629 \u0645\u0631\u0643\u0628\u0629 \u0648${formatNumber(row.line_items)} \u0628\u0646\u062f\u064b\u0627.`
        : (result.answer || `The selected quarter is Q${quarter} ${row.year}, with recorded spending of ${formatAmount(row.total_spending)}, across ${formatNumber(row.order_count)} distinct procurement identities and ${formatNumber(row.line_items)} line items.`)
    }

    if (result.intent === 'category_details' && data.selected_category) {
      const row = data.selected_category
      const category = displayCategoryName(row.category, locale)

      return isArabic
        ? `\u0627\u0644\u0641\u0626\u0629 \u0627\u0644\u0645\u062d\u062f\u062f\u0629 \u00ab${category}\u00bb \u062a\u0636\u0645 ${formatNumber(row.line_items)} \u0628\u0646\u062f\u064b\u0627 \u0636\u0645\u0646 ${formatNumber(row.order_count)} \u0647\u0648\u064a\u0629 \u0645\u0631\u0643\u0628\u0629\u060c \u0628\u0625\u062c\u0645\u0627\u0644\u064a \u0625\u0646\u0641\u0627\u0642 \u0645\u0633\u062c\u0644 \u0642\u062f\u0631\u0647 ${formatAmount(row.total_spending)}.`
        : `The selected category '${category}' contains ${formatNumber(row.line_items)} line items across ${formatNumber(row.order_count)} distinct procurement identities, with recorded spending of ${formatAmount(row.total_spending)}.`
    }

    if (result.intent === 'top_categories') {
      const rows = Array.isArray(data.top_categories)
        ? data.top_categories
        : []

      if (!rows.length) return t.noCategories

      const sortBySpending = data.sort_by === 'total_spending'

      if (isArabic) {
        return sortBySpending
          ? '\u062a\u0645 \u062a\u0631\u062a\u064a\u0628 \u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u062a\u0646\u0627\u0632\u0644\u064a\u064b\u0627 \u062d\u0633\u0628 \u0625\u062c\u0645\u0627\u0644\u064a \u0627\u0644\u0625\u0646\u0641\u0627\u0642. \u062a\u0638\u0647\u0631 \u0623\u0633\u0645\u0627\u0621 \u0627\u0644\u0641\u0626\u0627\u062a \u0648\u0645\u0628\u0627\u0644\u063a \u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0623\u062f\u0646\u0627\u0647.'
          : '\u062a\u0645 \u062a\u0631\u062a\u064a\u0628 \u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u062a\u0646\u0627\u0632\u0644\u064a\u064b\u0627 \u062d\u0633\u0628 \u0639\u062f\u062f \u0628\u0646\u0648\u062f \u0627\u0644\u0634\u0631\u0627\u0621. \u062a\u0638\u0647\u0631 \u0623\u0633\u0645\u0627\u0621 \u0627\u0644\u0641\u0626\u0627\u062a \u0648\u0623\u0639\u062f\u0627\u062f \u0627\u0644\u0628\u0646\u0648\u062f \u0623\u062f\u0646\u0627\u0647.'
      }

      return sortBySpending
        ? 'The top procurement categories are ranked by total spending. Category names and spending amounts are listed below.'
        : 'The top procurement categories are ranked by number of line items. Category names and item counts are listed below.'
    }

    if (result.intent === 'top_line_items') {
      const rows = Array.isArray(data.top_line_items)
        ? data.top_line_items
        : []

      if (!rows.length) {
        return isArabic
          ? 'لم يتم العثور على أسماء بنود مشتريات مطابقة ضمن البيانات المتاحة.'
          : 'No matching procurement item names were found in the available data.'
      }

      const period = datePeriod(data.start_date, data.end_date)

      return isArabic
        ? `تم ترتيب بنود المشتريات الأكثر تكراراً${period} حسب عدد سجلات البنود في البيانات، وليس حسب الكميات الفعلية المشتراة. ويظهر عدد هويات المشتريات المركبة لكل بند للمقارنة.`
        : `The most frequently appearing procurement line items${period} are ranked by line-item record count, not physical purchase quantity. Distinct procurement identity counts are shown for context.`
    }

    return isArabic ? t.noAnswer : (result.answer || t.noAnswer)
  }

  // RUSHD_CONVERSATION_LATEST_FIRST_V1
  // Keep every user question together with its assistant answer.
  // Reverse conversation turns without reversing messages inside a turn.
  const conversationTurns = []

  for (const message of conversationMessages) {
    if (message.role === 'user') {
      conversationTurns.push([message])
      continue
    }

    const currentTurn = conversationTurns[conversationTurns.length - 1]

    if (currentTurn && currentTurn.length === 1 && currentTurn[0].role === 'user') {
      currentTurn.push(message)
    } else {
      conversationTurns.push([message])
    }
  }

  const displayedConversationMessages = [...conversationTurns]
    .reverse()
    .flat()

  return (
    <div className={`app-shell ${isArabic ? 'is-rtl' : ''}`} dir={isArabic ? 'rtl' : 'ltr'}>
      <header className="topbar">
        <a
          className="brand"
          href="#"
          aria-label={isArabic
            ? 'RUSHD AI - \u0627\u0644\u0645\u0633\u0627\u0639\u062f \u0627\u0644\u0630\u0643\u064a \u0644\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0627\u0644\u062d\u0643\u0648\u0645\u064a\u0629'
            : 'RUSHD AI - Government Procurement Assistant'}
        >
          <img className="brand-logo" src="/brand/rushd-emblem.png" alt="" />

          <span className="brand-copy">
            <span className="brand-name">RUSHD<span> AI</span></span>

            <span className="brand-tagline">
              {isArabic
                ? '\u0627\u0644\u0645\u0633\u0627\u0639\u062f \u0627\u0644\u0630\u0643\u064a \u0644\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0627\u0644\u062d\u0643\u0648\u0645\u064a\u0629'
                : 'PROCUREMENT INTELLIGENCE ASSISTANT'}
            </span>
          </span>
        </a>

        <div className="topbar-right">
          <div className="connection-status">
            <span className={`status-dot ${dashboard ? 'is-online' : ''}`} />
            <span>{dashboard ? t.live : t.loading}</span>
          </div>
          <button
            type="button"
            className="language-button"
            onClick={() => setLocale(isArabic ? 'en' : 'ar')}
          >
            <UiIcon name="globe" size={16} /> {t.language}
          </button>
        </div>
      </header>

      <main className="main-content">
        <section className="welcome-row">
          <div className="welcome-copy">
            <div className="eyebrow"><span />{t.eyebrow}</div>
            <h1>{t.title}</h1>
            <p>{t.subtitle}</p>
          </div>
          <button
            type="button"
            className="refresh-button"
            onClick={refreshDashboard}
            disabled={refreshing}
          >
            <span className={refreshing ? 'spin' : ''} aria-hidden="true"><UiIcon name="refresh" size={18} /></span>
            {refreshing ? t.refreshing : t.refresh}
          </button>
        </section>

        {error && (
          <div className="error-banner" role="alert">
            <span>{error === 'Failed to fetch' ? t.apiError : error}</span>
            <button type="button" onClick={retryDashboard}>{t.retry}</button>
          </div>
        )}

        <section className="dashboard-section">
          <SectionHeading
            eyebrow={isArabic ? '01 / \u0646\u0638\u0631\u0629 \u0639\u0627\u0645\u0629' : '01 / OVERVIEW'}
            title={t.overview}
            description={t.overviewDesc}
            extra={<span className="data-badge"><span />{dashboard ? 'MongoDB' : '—'}</span>}
          />

          <div className="metric-grid">
            <MetricCard
              label={t.records}
              value={loading || dateLoading ? null : (orderStats?.line_item_count ?? dashboard?.overview.total_line_items)}
              detail={loading || dateLoading
                ? t.loading
                : `${t.recordsShort}: ${formatNumber(orderStats?.record_count ?? dashboard?.overview.total_records)}`}
              icon="fileText"
              accent="metric-blue"
            />
            <MetricCard
              label={t.orders}
              value={loading || dateLoading ? null : (orderStats?.order_count ?? dashboard?.overview.total_orders)}
              detail={t.ordersShort}
              icon="clipboardList"
              accent="metric-violet"
            />
            <MetricCard
              label={t.spending}
              value={loading || dateLoading ? null : ((startDate || endDate) ? quarterlySpendTotal : dashboard?.overview.total_spending)}
              compact
              detail={loading || dateLoading ? t.loading : formatAmount((startDate || endDate) ? quarterlySpendTotal : dashboard?.overview.total_spending)}
              icon="wallet"
              accent="metric-green"
            />
          </div>
        </section>

        <section className="analytics-grid">
          <article className="panel quarter-panel">
            <SectionHeading
              eyebrow={isArabic ? '02 / \u0627\u0644\u0625\u0646\u0641\u0627\u0642' : '02 / SPENDING'}
              title={t.quarterly}
              description={t.quarterlyDesc}
            />

            {loading ? (
              <div className="empty-state">{t.loading}</div>
            ) : quarterlyRows.length ? (
              <>
                <div className="spend-executive">

                  {/* EXECUTIVE SPENDING HERO */}

                  <div className="spend-hero">
                    <div className="spend-hero-heading">
                      <span className="spend-eyebrow">
                        RUSHD AI / PROCUREMENT INTELLIGENCE
                      </span>

                      <h3>
                        {isArabic
                          ? '\u0644\u0648\u062d\u0629 \u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u0627\u0644\u062a\u0646\u0641\u064a\u0630\u064a\u0629'
                          : 'Executive Spending Intelligence'}
                      </h3>

                      <p>
                        {isArabic
                          ? '\u0642\u0631\u0627\u0621\u0629 \u062a\u062d\u0644\u064a\u0644\u064a\u0629 \u0645\u062a\u0643\u0627\u0645\u0644\u0629 \u0644\u0623\u062f\u0627\u0621 \u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u062e\u0644\u0627\u0644 \u0627\u0644\u0641\u062a\u0631\u0629 \u0627\u0644\u0645\u062d\u062f\u062f\u0629'
                          : 'A detailed view of procurement spending performance across the selected period.'}
                      </p>
                    </div>

                    <div className="spend-period-badge">
                      <span className="spend-status-dot" />
                      {quarterlyRows.length}
                      {' '}
                      {isArabic ? '\u0623\u0631\u0628\u0627\u0639 \u0645\u062d\u0644 \u0627\u0644\u062a\u062d\u0644\u064a\u0644' : 'quarters analyzed'}
                    </div>

                    <div className="spend-hero-decoration" aria-hidden="true">
                      <span />
                      <span />
                      <span />
                    </div>
                  </div>

                  {/* EXECUTIVE KPI CARDS */}

                  <div className="spend-kpi-grid">

                    <div className="spend-kpi spend-kpi-primary">
                      <div className="spend-kpi-top">
                        <span className="spend-kpi-icon"><UiIcon name="wallet" size={17} /></span>
                        <span className="spend-kpi-label">
                          {isArabic ? '\u0625\u062c\u0645\u0627\u0644\u064a \u0627\u0644\u0625\u0646\u0641\u0627\u0642' : 'Total spending'}
                        </span>
                      </div>

                      <strong>{formatCompact(quarterlySpendTotal)}</strong>

                      <small>{formatAmount(quarterlySpendTotal)}</small>
                    </div>

                    <div className="spend-kpi">
                      <div className="spend-kpi-top">
                        <span className="spend-kpi-icon"><UiIcon name="clipboardList" size={17} /></span>
                        <span className="spend-kpi-label">
                          {isArabic ? '\u0627\u0644\u0647\u0648\u064a\u0627\u062a \u0627\u0644\u0645\u0631\u0643\u0628\u0629' : 'Procurement identities'}
                        </span>
                      </div>

                      <strong>{formatNumber(quarterlyOrderTotal)}</strong>

                      <small>
                        {isArabic ? '\u0625\u062c\u0645\u0627\u0644\u064a \u0627\u0644\u0647\u0648\u064a\u0627\u062a \u0627\u0644\u0645\u0631\u0643\u0628\u0629 \u0641\u064a \u0627\u0644\u0641\u062a\u0631\u0629' : 'Procurement identities in selected period'}
                      </small>
                    </div>

                    <div className="spend-kpi">
                      <div className="spend-kpi-top">
                        <span className="spend-kpi-icon"><UiIcon name="fileText" size={17} /></span>
                        <span className="spend-kpi-label">
                          {isArabic ? '\u0628\u0646\u0648\u062f \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a' : 'Procurement line items'}
                        </span>
                      </div>

                      <strong>{formatNumber(quarterlyLineItemTotal)}</strong>

                      <small>
                        {isArabic ? '\u0625\u062c\u0645\u0627\u0644\u064a \u0627\u0644\u0628\u0646\u0648\u062f \u0627\u0644\u0645\u0633\u062c\u0644\u0629' : 'Recorded line items'}
                      </small>
                    </div>

                    <div className="spend-kpi">
                      <div className="spend-kpi-top">
                        <span className="spend-kpi-icon"><UiIcon name="chart" size={17} /></span>
                        <span className="spend-kpi-label">
                          {isArabic ? '\u0645\u062a\u0648\u0633\u0637 \u0642\u064a\u0645\u0629 \u0627\u0644\u0623\u0645\u0631' : 'Average order value'}
                        </span>
                      </div>

                      <strong>{formatCompact(quarterlyAverageOrderValue)}</strong>

                      <small>{formatAmount(quarterlyAverageOrderValue)}</small>
                    </div>

                  </div>

                  {/* MAIN SPENDING CHART */}

                  <div className="spend-analysis-body">

                    <div className="spend-chart-heading">
                      <div>
                        <span className="spend-section-eyebrow">
                          {isArabic ? '\u0627\u0644\u0627\u062a\u062c\u0627\u0647\u0627\u062a \u0627\u0644\u0632\u0645\u0646\u064a\u0629' : 'SPENDING TIMELINE'}
                        </span>

                        <h4>
                          {isArabic ? '\u062a\u0648\u0632\u064a\u0639 \u0627\u0644\u0625\u0646\u0641\u0627\u0642 \u062d\u0633\u0628 \u0627\u0644\u0631\u0628\u0639' : 'Quarterly spending distribution'}
                        </h4>

                        <p>
                          {isArabic
                            ? '\u0627\u0636\u063a\u0637 \u0639\u0644\u0649 \u0623\u064a \u0631\u0628\u0639 \u0644\u0639\u0631\u0636 \u062a\u0641\u0627\u0635\u064a\u0644\u0647.'
                            : 'Select a quarter to explore its procurement details.'}
                        </p>
                      </div>

                      {topQuarterForDisplay && (
                        <div className="spend-top-badge">
                          <span><UiIcon name="arrowUpRight" size={17} /></span>
                          <div>
                            <small>
                              {isArabic ? '\u0627\u0644\u0623\u0639\u0644\u0649 \u0625\u0646\u0641\u0627\u0642\u064b\u0627' : 'HIGHEST SPENDING'}
                            </small>
                            <strong>
                              Q{Math.trunc(Number(topQuarterForDisplay.quarter))}
                              {' '}
                              {topQuarterForDisplay.year}
                            </strong>
                          </div>
                        </div>
                      )}
                    </div>

                    <div className="quarter-chart" role="group" aria-label={t.quarterly}>
                      {quarterlyRows.map((row) => {
                        const amount = Number(row.total_spending) || 0

                        const height = Math.max(
                          4,
                          Math.min(100, (amount / maxQuarterSpend) * 100),
                        )

                        const share = quarterlySpendTotal > 0
                          ? (amount / quarterlySpendTotal) * 100
                          : 0

                        const isHighest = topQuarterForDisplay
                          && Number(row.year) === Number(topQuarterForDisplay.year)
                          && Math.trunc(Number(row.quarter))
                            === Math.trunc(Number(topQuarterForDisplay.quarter))

                        const isSelected = selectedExplorer?.type === 'quarter'
                          && Number(selectedExplorer.year) === Number(row.year)
                          && Math.trunc(Number(selectedExplorer.quarter))
                            === Math.trunc(Number(row.quarter))

                        const valueLabel = formatAmount(amount)
                        const quarterNumber = Math.trunc(Number(row.quarter))
                        const quarterLabel = `Q${quarterNumber} ${row.year}`

                        return (
                          <button
                            type="button"
                            className={`quarter-column ${isHighest ? 'quarter-column-highest' : ''} ${isSelected ? 'is-selected' : ''}`}
                            key={`${row.year}-Q${quarterNumber}`}
                            aria-pressed={isSelected}
                            aria-label={`${quarterLabel}: ${valueLabel}. ${formatNumber(share)}%`}
                            title={`${quarterLabel} · ${valueLabel}`}
                            onClick={() => setSelectedExplorer({
                              type: 'quarter',
                              year: row.year,
                              quarter: row.quarter,
                            })}
                          >
                            <span className="quarter-value">
                              {formatCompact(amount)}
                            </span>

                            <span className="bar-area">
                              <span
                                className="quarter-bar-wrap"
                                style={{ height: `${height}%` }}
                              >
                                <span
                                  className={`quarter-bar ${isHighest ? 'bar-highlight' : ''} ${isSelected ? 'explorer-active' : ''}`}
                                  style={{ height: '100%' }}
                                />
                              </span>
                            </span>

                            <span className="quarter-label">
                              Q{quarterNumber}
                            </span>

                            <span className="quarter-year">
                              {row.year}
                            </span>

                            <span className="quarter-share">
                              {share.toFixed(1)}%
                            </span>
                          </button>
                        )
                      })}
                    </div>

                    <div className="chart-caption">
                      <span>
                        <i className="legend-dot" />
                        {t.spendingLabel}
                      </span>

                      <span>
                        {isArabic
                          ? '\u0646\u0633\u0628\u0629 \u0627\u0644\u0645\u0633\u0627\u0647\u0645\u0629 \u0645\u0646 \u0625\u062c\u0645\u0627\u0644\u064a \u0627\u0644\u0641\u062a\u0631\u0629'
                          : 'Share of selected-period spending'}
                      </span>
                    </div>

                    {/* RUSHD AI - QUARTER PERFORMANCE LEDGER */}
                    <div
                      className="quarter-ledger"
                      role="group"
                      aria-label={isArabic ? '\u0645\u0642\u0627\u0631\u0646\u0629 \u0623\u062f\u0627\u0621 \u0627\u0644\u0623\u0631\u0628\u0627\u0639' : 'Quarter performance comparison'}
                    >
                      <div className="quarter-ledger-header" aria-hidden="true">
                        <span>{isArabic ? '\u0627\u0644\u0631\u0628\u0639' : 'Quarter'}</span>
                        <span>{isArabic ? '\u0627\u0644\u0625\u0646\u0641\u0627\u0642' : 'Recorded spending'}</span>
                        <span>{isArabic ? '\u0627\u0644\u0645\u0633\u0627\u0647\u0645\u0629' : 'Share'}</span>
                        <span>{isArabic ? '\u0623\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621' : 'Orders'}</span>
                        <span>{isArabic ? '\u0627\u0644\u0628\u0646\u0648\u062f' : 'Line items'}</span>
                      </div>

                      {quarterlyRows.map((row) => {
                        const amount = Number(row.total_spending) || 0
                        const share = quarterlySpendTotal > 0
                          ? (amount / quarterlySpendTotal) * 100
                          : 0

                        const quarterNumber = Math.trunc(Number(row.quarter))
                        const quarterLabel = `Q${quarterNumber} ${row.year}`

                        const isSelected = selectedExplorer?.type === 'quarter'
                          && Number(selectedExplorer.year) === Number(row.year)
                          && Math.trunc(Number(selectedExplorer.quarter)) === quarterNumber

                        const isHighest = topQuarterForDisplay
                          && Number(topQuarterForDisplay.year) === Number(row.year)
                          && Math.trunc(Number(topQuarterForDisplay.quarter)) === quarterNumber

                        const orders = Number(row.order_count ?? row.orders) || 0
                        const items = Number(
                          row.line_items ?? row.line_item_count ?? row.total_line_items,
                        ) || 0

                        return (
                          <button
                            type="button"
                            key={`ledger-${row.year}-Q${quarterNumber}`}
                            className={`quarter-ledger-row ${isSelected ? 'is-selected' : ''} ${isHighest ? 'is-highest' : ''}`}
                            aria-pressed={isSelected}
                            aria-label={`${quarterLabel}: ${formatAmount(amount)}, ${share.toFixed(1)}%, ${formatNumber(orders)} orders, ${formatNumber(items)} line items`}
                            title={`${quarterLabel} Â· ${formatAmount(amount)}`}
                            onClick={() => setSelectedExplorer({
                              type: 'quarter',
                              year: row.year,
                              quarter: row.quarter,
                            })}
                          >
                            <span className="quarter-ledger-period">
                              <strong className="quarter-ledger-code">Q{quarterNumber}</strong>
                              <span className="quarter-ledger-year">{row.year}</span>
                              {isHighest && (
                                <span className="quarter-ledger-badge">
                                  {isArabic ? '\u0627\u0644\u0623\u0639\u0644\u0649 \u0625\u0646\u0641\u0627\u0642\u064b\u0627' : 'TOP SPEND'}
                                </span>
                              )}
                            </span>

                            <span className="quarter-ledger-spending">
                              <strong>{formatCompact(amount)}</strong>
                              <small>{formatAmount(amount)}</small>
                            </span>

                            <span className="quarter-ledger-share">
                              <strong className="quarter-ledger-share-value">{share.toFixed(1)}%</strong>
                              <span className="quarter-ledger-track" aria-hidden="true">
                                <span style={{ width: `${Math.max(0, Math.min(100, share))}%` }} />
                              </span>
                            </span>

                            <span className="quarter-ledger-metric quarter-ledger-orders">
                              <small>{isArabic ? '\u0623\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621' : 'Orders'}</small>
                              <strong>{formatNumber(orders)}</strong>
                            </span>

                            <span className="quarter-ledger-metric quarter-ledger-items">
                              <small>{isArabic ? '\u0627\u0644\u0628\u0646\u0648\u062f' : 'Line items'}</small>
                              <strong>{formatNumber(items)}</strong>
                            </span>
                          </button>
                        )
                      })}
                    </div>


                    {/* EXECUTIVE COMPARISON INSIGHTS */}

                    {quarterlyRows.length > 1 && topQuarterForDisplay && lowestQuarter && (
                      <div className="spend-insight-strip">
                        <div className="spend-insight-item spend-insight-high">
                          <span className="spend-insight-icon"><UiIcon name="trendingUp" size={18} /></span>
                          <div>
                            <small>
                              {isArabic ? '\u0623\u0639\u0644\u0649 \u0631\u0628\u0639 \u0625\u0646\u0641\u0627\u0642\u064b\u0627' : 'Highest quarter'}
                            </small>

                            <strong>
                              Q{Math.trunc(Number(topQuarterForDisplay.quarter))}
                              {' '}
                              {topQuarterForDisplay.year}
                            </strong>

                            <span>
                              {formatCompact(topQuarterForDisplay.total_spending)}
                            </span>
                          </div>
                        </div>

                        <div className="spend-insight-item spend-insight-low">
                          <span className="spend-insight-icon"><UiIcon name="trendingDown" size={18} /></span>
                          <div>
                            <small>
                              {isArabic ? '\u0623\u0642\u0644 \u0631\u0628\u0639 \u0625\u0646\u0641\u0627\u0642\u064b\u0627' : 'Lowest quarter'}
                            </small>

                            <strong>
                              Q{Math.trunc(Number(lowestQuarter.quarter))}
                              {' '}
                              {lowestQuarter.year}
                            </strong>

                            <span>
                              {formatCompact(lowestQuarter.total_spending)}
                            </span>
                          </div>
                        </div>

                        <div className="spend-insight-item spend-insight-gap">
                          <span className="spend-insight-icon"><UiIcon name="scale" size={18} /></span>
                          <div>
                            <small>
                              {isArabic ? '\u0627\u0644\u0641\u0627\u0631\u0642 \u0628\u064a\u0646 \u0627\u0644\u0631\u0628\u0639\u064a\u0646' : 'Spending gap'}
                            </small>

                            <strong>
                              {formatCompact(
                                Math.max(
                                  0,
                                  (Number(topQuarterForDisplay.total_spending) || 0)
                                    - (Number(lowestQuarter.total_spending) || 0),
                                ),
                              )}
                            </strong>

                            <span>
                              {isArabic ? '\u0623\u0639\u0644\u0649 \u0645\u0642\u0627\u0628\u0644 \u0623\u0642\u0644 \u0625\u0646\u0641\u0627\u0642' : 'Highest vs. lowest spending'}
                            </span>
                          </div>
                        </div>
                      </div>
                    )}

                  </div>
                </div>              </>
            ) : (
              <div className="empty-state">{t.noQuarterly}</div>
            )}
          </article>

          <article className="panel categories-panel">
            <SectionHeading
              eyebrow={isArabic ? '03 / \u0627\u0644\u0641\u0626\u0627\u062a' : '03 / CATEGORIES'}
              title={t.categories}
              description={t.categoriesDesc}
            />

            {loading ? (
              <div className="empty-state">{t.loading}</div>
            ) : categoryRows.length ? (
              <div className="category-list">
                {categoryRows.map((row, index) => {
                  const width = Math.max(
                    3,
                    (Number(row.line_items || 0) / maxCategoryItems) * 100,
                  )

                  return (
                    <div
                      className="category-row"
                      key={`${row.category}-${index}`}
                      tabIndex={0}
                      role="button"
                      aria-pressed={selectedExplorer?.type === 'category'
                        && selectedExplorer.category === row.category}
                      onClick={() => setSelectedExplorer({
                        type: 'category',
                        category: row.category,
                      })}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter' || event.key === ' ') {
                          event.preventDefault()
                          setSelectedExplorer({
                            type: 'category',
                            category: row.category,
                          })
                        }
                      }}
                      aria-label={`${displayCategoryName(row.category, locale)}: ${formatNumber(row.line_items)} ${t.lineItemsLabel}, ${formatNumber(row.order_count)} ${t.ordersShort}, ${formatAmount(row.total_spending)} ${t.spendingLabel}`}
                    >
                      <div className="category-line">
                        <span className="category-rank">{String(index + 1).padStart(2, '0')}</span>
                        <span className="category-name" title={displayCategoryName(row.category, locale)}>{displayCategoryName(row.category, locale)}</span>
                        <strong className="category-count">{formatNumber(row.line_items)}</strong>
                      </div>
                      <div
                        className="category-track"
                        role="meter"
                        aria-valuemin={0}
                        aria-valuemax={maxCategoryItems}
                        aria-valuenow={Number(row.line_items) || 0}
                        aria-valuetext={`${formatNumber(row.line_items)} ${t.lineItemsLabel}`}
                      >
                        <span style={{ width: `${width}%` }} />
                      </div>
                      <div className="category-meta">
                        <span>{formatNumber(row.order_count)} {t.ordersShort}</span>
                        <span>{formatCompact(row.total_spending)}</span>
                      </div>
                    </div>
                  )
                })}
              </div>
            ) : (
              <div className="empty-state">{t.noCategories}</div>
            )}
          </article>
        </section>

        {/* RUSHD AI EXECUTIVE INSIGHTS AND DATA EXPLORER */}
        <section className="executive-section">
          <SectionHeading
            eyebrow={t.executiveEyebrow}
            title={t.executiveTitle}
            description={t.executiveDesc}
          />

          {loading ? (
            <div className="empty-state">{t.loading}</div>
          ) : (
            <>
              <div className="insight-grid">
                {highestQuarter && (
                  <button
                    type="button"
                    className={`insight-card insight-quarter ${
                      selectedExplorer?.type === 'quarter'
                        && Number(selectedExplorer.year) === Number(highestQuarter.year)
                        && Number(selectedExplorer.quarter) === Number(highestQuarter.quarter)
                        ? 'is-selected'
                        : ''
                    }`}
                    aria-pressed={selectedExplorer?.type === 'quarter'
                      && Number(selectedExplorer.year) === Number(highestQuarter.year)
                      && Number(selectedExplorer.quarter) === Number(highestQuarter.quarter)}
                    onClick={() => setSelectedExplorer({
                      type: 'quarter',
                      year: highestQuarter.year,
                      quarter: highestQuarter.quarter,
                    })}
                  >
                    <span className="insight-number">01</span>
                    <span className="insight-content">
                      <span className="insight-label">{t.insightQuarter}</span>
                      <strong>Q{highestQuarter.quarter} {highestQuarter.year}</strong>
                      <small>{formatAmount(highestQuarter.total_spending)} ? {t.spendingLabel}</small>
                    </span>
                    <span className="insight-arrow" aria-hidden="true"><UiIcon name="arrowUpRight" size={19} /></span>
                  </button>
                )}

                {topCategoryByItems && (
                  <button
                    type="button"
                    className={`insight-card insight-items ${
                      selectedExplorer?.type === 'category'
                        && selectedExplorer.category === topCategoryByItems.category
                        ? 'is-selected'
                        : ''
                    }`}
                    aria-pressed={selectedExplorer?.type === 'category'
                      && selectedExplorer.category === topCategoryByItems.category}
                    onClick={() => setSelectedExplorer({
                      type: 'category',
                      category: topCategoryByItems.category,
                    })}
                  >
                    <span className="insight-number">02</span>
                    <span className="insight-content">
                      <span className="insight-label">{t.insightCategoryItems}</span>
                      <strong>{displayCategoryName(topCategoryByItems.category, locale)}</strong>
                      <small>{formatNumber(topCategoryByItems.line_items)} ? {t.lineItemsLabel}</small>
                    </span>
                    <span className="insight-arrow" aria-hidden="true"><UiIcon name="arrowUpRight" size={19} /></span>
                  </button>
                )}

                {topCategoryBySpending && (
                  <button
                    type="button"
                    className={`insight-card insight-spending ${
                      selectedExplorer?.type === 'category'
                        && selectedExplorer.category === topCategoryBySpending.category
                        ? 'is-selected'
                        : ''
                    }`}
                    aria-pressed={selectedExplorer?.type === 'category'
                      && selectedExplorer.category === topCategoryBySpending.category}
                    onClick={() => setSelectedExplorer({
                      type: 'category',
                      category: topCategoryBySpending.category,
                    })}
                  >
                    <span className="insight-number">03</span>
                    <span className="insight-content">
                      <span className="insight-label">{t.insightCategorySpending}</span>
                      <strong>{displayCategoryName(topCategoryBySpending.category, locale)}</strong>
                      <small>{formatAmount(topCategoryBySpending.total_spending)} ? {t.spendingLabel}</small>
                    </span>
                    <span className="insight-arrow" aria-hidden="true"><UiIcon name="arrowUpRight" size={19} /></span>
                  </button>
                )}
              </div>

              <article className="panel explorer-panel">
                <div className="explorer-header">
                  <div>
                    <div className="section-eyebrow">{t.selectionSource}</div>
                    <h3>{t.explorerTitle}</h3>
                  </div>
                  {activeExplorerRow && (
                    <button
                      type="button"
                      className="explorer-clear"
                      onClick={() => setSelectedExplorer(null)}
                    >
                      {t.clearSelection}
                    </button>
                  )}
                </div>

                {activeExplorerRow ? (
                  <div className="explorer-content">
                    <div className="explorer-selection-head">
                      <div>
                        <span>
                          {selectedExplorer.type === 'quarter'
                            ? t.quarterDetails
                            : t.categoryDetails}
                        </span>
                        <strong>
                          {selectedExplorer.type === 'quarter'
                            ? `Q${Math.trunc(Number(activeExplorerRow.quarter))} ${activeExplorerRow.year}`
                            : displayCategoryName(activeExplorerRow.category, locale)}
                        </strong>
                      </div>
                      <span className="explorer-selected-badge">
                        {t.exploreData}
                      </span>
                    </div>

                    <div className="explorer-metrics">
                      {selectedExplorer.type === 'quarter' ? (
                        <>
                          <div className="explorer-metric explorer-metric-primary">
                            <span>{t.spendingLabel}</span>
                            <strong>{formatAmount(activeExplorerRow.total_spending)}</strong>
                          </div>
                          {(activeExplorerRow.line_items
                            ?? activeExplorerRow.line_item_count
                            ?? activeExplorerRow.total_line_items) != null && (
                            <div className="explorer-metric">
                              <span>{t.lineItemsLabel}</span>
                              <strong>{formatNumber(
                                activeExplorerRow.line_items
                                ?? activeExplorerRow.line_item_count
                                ?? activeExplorerRow.total_line_items
                              )}</strong>
                            </div>
                          )}
                          {(activeExplorerRow.order_count
                            ?? activeExplorerRow.orders
                            ?? activeExplorerRow.total_orders) != null && (
                            <div className="explorer-metric">
                              <span>{t.ordersShort}</span>
                              <strong>{formatNumber(
                                activeExplorerRow.order_count
                                ?? activeExplorerRow.orders
                                ?? activeExplorerRow.total_orders
                              )}</strong>
                            </div>
                          )}
                        </>
                      ) : (
                        <>
                          <div className="explorer-metric explorer-metric-primary">
                            <span>{t.spendingLabel}</span>
                            <strong>{formatAmount(activeExplorerRow.total_spending)}</strong>
                          </div>
                          <div className="explorer-metric">
                            <span>{t.lineItemsLabel}</span>
                            <strong>{formatNumber(activeExplorerRow.line_items)}</strong>
                          </div>
                          <div className="explorer-metric">
                            <span>{t.ordersShort}</span>
                            <strong>{formatNumber(activeExplorerRow.order_count)}</strong>
                          </div>
                        </>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="explorer-empty">
                    <span className="explorer-empty-icon" aria-hidden="true"><UiIcon name="chart" size={22} /></span>
                    <div>
                      <strong>{t.explorerPromptTitle}</strong>
                      <p>{t.explorerPrompt}</p>
                    </div>
                  </div>
                )}
              </article>
            </>
          )}
        </section>

        <section className="lower-grid">
          <article className="panel order-panel">
            <SectionHeading
              eyebrow={isArabic ? '05 / \u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u062a\u0648\u0627\u0631\u064a\u062e' : '05 / DATE ANALYSIS'}
              title={t.orderAnalysis}
              description={t.orderAnalysisDesc}
            />

            <form className="date-form" onSubmit={runOrderSearch}>
              <DateRangePicker
                startDate={startDate}
                endDate={endDate}
                onStartDateChange={setStartDate}
                onEndDateChange={setEndDate}
                isArabic={isArabic}
              />
              <button type="submit" disabled={dateLoading}>
                {dateLoading ? '...' : t.apply}
              </button>
            </form>

            {dateError && <div className="inline-error" role="alert">{dateError}</div>}

            <div className="order-result">
              <div className="order-result-primary">
                <span>{t.ordersFound}</span>
                <strong>{dateLoading ? '—' : formatNumber(orderStats?.order_count)}</strong>
                <small>
                  {startDate || endDate
                    ? `${orderStats?.start_date || '…'} — ${orderStats?.end_date || '…'}`
                    : t.allTime}
                </small>
              </div>
              <div className="order-result-secondary">
                <span>{t.itemsFound}</span>
                <strong>{dateLoading ? '—' : formatNumber(orderStats?.line_item_count)}</strong>
              </div>
            </div>
          </article>

          <article className="panel data-note-panel">
            <div className="note-icon" aria-hidden="true"><UiIcon name="info" size={17} /></div>
            <div>
              <div className="section-eyebrow">{t.source}</div>
              <h3>{isArabic ? '\u0645\u0644\u0627\u062d\u0638\u0629 \u062d\u0648\u0644 \u062c\u0648\u062f\u0629 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a' : 'Data quality note'}</h3>
              <p>{t.dateNote}</p>
              <div className="source-field">
                <span>Creation_Date_BSON</span>
                <span className="source-check">✓ {isArabic ? '\u0627\u0644\u062d\u0642\u0644 \u0627\u0644\u0645\u0639\u062a\u0645\u062f' : 'Analytics date field'}</span>
              </div>
            </div>
          </article>
        </section>

        <section className="ask-section">
          <div className="ask-intro">
            <div className="ask-orb"><UiIcon name="sparkles" size={25} /></div>
            <div>
              <div className="section-eyebrow">{isArabic ? '05 / \u0645\u0633\u0627\u0639\u062f RUSHD AI' : '06 / RUSHD AI'}</div>
              <h2>{t.askTitle}</h2>
              <p>{t.askDesc}</p>
            </div>
          </div>

          <div className="ask-toolbar">
            <span className="ask-toolbar-status">
              {conversationMessages.length
                ? (isArabic ? 'محادثة نشطة' : 'Conversation active')
                : (isArabic ? 'ابدأ محادثة جديدة' : 'Ready for a new conversation')}
            </span>

            <button
              type="button"
              className="ask-new-conversation"
              onClick={startNewConversation}
              disabled={asking || (!conversationMessages.length && !conversationId)}
            >
              <span aria-hidden="true"><UiIcon name="plus" size={16} /></span>
              {isArabic ? 'محادثة جديدة' : 'New conversation'}
            </button>
          </div>

          {activeExplorerRow && selectedExplorer && (
            <div className="ask-context" role="status">
              <div className="ask-context-copy">
                <span className="ask-context-label">{t.askContext}</span>
                <strong>
                  {selectedExplorer.type === 'quarter'
                    ? `Q${Math.trunc(Number(activeExplorerRow.quarter))} ${activeExplorerRow.year}`
                    : displayCategoryName(activeExplorerRow.category, locale)}
                </strong>
                <small>{t.askContextHint}</small>
              </div>
              <button
                type="button"
                onClick={() => setSelectedExplorer(null)}
              >
                {t.clearSelection}
              </button>
            </div>
          )}

          <form className="ask-form" onSubmit={submitQuestion}>
            <input
              id="ask-rushd-question"
              name="question"
              type="text"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder={t.askPlaceholder}
              minLength={3}
              maxLength={1000}
              aria-label={t.askPlaceholder}
            />
            <button type="submit" disabled={asking || question.trim().length < 3}>
              {asking ? t.asking : t.askButton}
              <span aria-hidden="true"><UiIcon name={isArabic ? 'arrowLeft' : 'arrowRight'} size={18} /></span>
            </button>
          </form>

          <div className="quick-questions">
            <span>{t.tryAsking}</span>
            {quickQuestions.map((prompt) => (
              <button type="button" key={prompt} onClick={() => showPrompt(prompt)}>
                {prompt}
              </button>
            ))}
          </div>

          {askError && <div className="inline-error ask-inline-error" role="alert">{askError}</div>}

          <div className="conversation-thread" aria-live="polite">
            {displayedConversationMessages.map((message, index) => {
              const messageExplainability = (
                message.result?.explainability || message.explainability
              )

              if (message.role === 'user') {
                return (
                  <div
                    className="conversation-user-message"
                    key={`user-${index}`}
                  >
                    <div className="conversation-message-label">
                      {isArabic ? '\u0623\u0646\u062a' : 'You'}
                    </div>
                    <p>{message.content}</p>
                  </div>
                )
              }

              return (
                <article
                  className="answer-card conversation-assistant-message"
                  key={`assistant-${index}`}
                >
                  <div className="answer-header">
                    <span className="answer-icon"><UiIcon name="sparkles" size={18} /></span>
                    <div>
                      <div className="answer-label">{t.answer}</div>
                      <div className="answer-question">
                        {message.result?.question
                          || (isArabic ? '\u0631\u062f \u0631\u0634\u062f AI' : 'RUSHD AI response')}
                      </div>
                    </div>

                    <span className="planner-badge">
                      {message.result?.planner === 'ollama' ? t.model : t.rules}
                    </span>
                  </div>

                  <p className="answer-text">
                    {message.result
                      ? renderAskAnswer(message.result)
                      : (message.content || t.noAnswer)}
                  </p>

                  {message.result && renderAskFacts(message.result)}
                  {messageExplainability && renderExplainability(messageExplainability)}

                  <div className="answer-footnote">
                    {t.planner}: {message.result?.planner === 'ollama' ? t.model : t.rules}
                    {' ? '}
                    {message.result?.intent || message.intent || '?'}
                  </div>
                </article>
              )
            })}

            {asking && (
              <div className="conversation-pending" role="status">
                <span className="conversation-pending-dot" />
                {t.asking}
              </div>
            )}
          </div>
        </section>

        <footer className="footer">
          <span>{t.footer}</span>
          <span>{t.powered}</span>
        </footer>
      </main>
    </div>
  )
}

export default App