"""Constrained natural-language planner using LangGraph and local Ollama.

The LLM can select only approved analytical intents. It cannot generate
MongoDB filters, field names, or aggregation pipelines.
"""

import json
import os
import re
from datetime import date
from typing import TypedDict

from langgraph.graph import END, StateGraph
from openai import OpenAI


ALLOWED_INTENTS = {
    "overview",
    "procurement_insights",
    "orders_by_date",
    "highest_spending_quarter",
    "top_categories",
    "top_line_items",
    "category_details",
    "unknown",
}



def _normalize_question_text(value: str) -> str:
    text = str(value or "").lower()

    text = text.translate(str.maketrans({
        "\u0623": "\u0627",
        "\u0625": "\u0627",
        "\u0622": "\u0627",
        "\u0649": "\u064a",
        "\u0629": "\u0647",
    }))

    text = re.sub(r"[\u064b-\u065f\u0670]", "", text)

    return " ".join(text.split())


def _has_procurement_domain_signal(question: str) -> bool:
    """Return whether a question explicitly concerns procurement data."""
    text = _normalize_question_text(question)

    english_patterns = (
        r"\bprocurement\b",
        r"\bpurchas(?:e|es|ed|ing)\b",
        r"\bpurchase orders?\b",
        r"\bsuppliers?\b",
        r"\bvendors?\b",
        r"\bspend(?:ing)?\b",
        r"\bspent\b",
        r"\bexpenditures?\b",
        r"\bcommodit(?:y|ies)\b",
        r"\bcategor(?:y|ies)\b",
        r"\bline[\s-]?items?\b",
        r"\bdepartments?\b",
        r"\bcontracts?\b",
        r"\binvoices?\b",
        r"\bbudgets?\b",
        r"\bhow many orders?\b",
        r"\bnumber of orders?\b",
        r"\border counts?\b",
        r"\borders? by date\b",
    )

    if any(re.search(pattern, text) for pattern in english_patterns):
        return True

    arabic_terms = (
        "\u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a",
        "\u0645\u0634\u062a\u0631\u064a\u0627\u062a",
        "\u0627\u0644\u0634\u0631\u0627\u0621",
        "\u0627\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621",
        "\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621",
        "\u0627\u0644\u0627\u0646\u0641\u0627\u0642",
        "\u0627\u0646\u0641\u0627\u0642",
        "\u0627\u0644\u0635\u0631\u0641",
        "\u0627\u0644\u0645\u0648\u0631\u062f",
        "\u0645\u0648\u0631\u062f",
        "\u0627\u0644\u0641\u0626\u0627\u062a",
        "\u0641\u0626\u0627\u062a",
        "\u0627\u0644\u0627\u0635\u0646\u0627\u0641",
        "\u0627\u0644\u0628\u0646\u0648\u062f",
        "\u0627\u0644\u0645\u0648\u0627\u062f",
        "\u0627\u0644\u0627\u062f\u0627\u0631\u0627\u062a",
        "\u0627\u0644\u062c\u0647\u0627\u062a",
        "\u0627\u0644\u0637\u0644\u0628\u0627\u062a",
        "\u0639\u062f\u062f \u0627\u0644\u0637\u0644\u0628\u0627\u062a",
    )

    if any(term in text for term in arabic_terms):
        return True

    # Known category aliases are also procurement-domain evidence.
    return any(alias in text for alias in CATEGORY_ALIASES)


_CATEGORY_ALIAS_PAIRS = (
    ("gasoline or petrol", "Gasoline or Petrol"),
    ("gasoline", "Gasoline or Petrol"),
    ("petrol", "Gasoline or Petrol"),
    ("\u0627\u0644\u0628\u0646\u0632\u064a\u0646 (\u0648\u0642\u0648\u062f \u0627\u0644\u0633\u064a\u0627\u0631\u0627\u062a)", "Gasoline or Petrol"),
    ("\u0627\u0644\u0628\u0646\u0632\u064a\u0646", "Gasoline or Petrol"),
    ("\u0648\u0642\u0648\u062f \u0627\u0644\u0633\u064a\u0627\u0631\u0627\u062a", "Gasoline or Petrol"),

    ("printer or facsimile toner", "Printer or facsimile toner"),
    ("\u0645\u0633\u062d\u0648\u0642 \u062d\u0628\u0631 \u0627\u0644\u0637\u0627\u0628\u0639\u0627\u062a \u0648\u0623\u062c\u0647\u0632\u0629 \u0627\u0644\u0641\u0627\u0643\u0633", "Printer or facsimile toner"),

    ("medical vocational training services", "Medical vocational training services"),
    ("\u062e\u062f\u0645\u0627\u062a \u0627\u0644\u062a\u062f\u0631\u064a\u0628 \u0627\u0644\u0645\u0647\u0646\u064a \u0627\u0644\u0637\u0628\u064a", "Medical vocational training services"),

    ("\u0627\u0644\u0635\u062d\u0629 \u0627\u0644\u0639\u0627\u0645\u0629", "Public health administration"),
    ("public health administration", "Public health administration"),
    ("\u0625\u062f\u0627\u0631\u0629 \u0627\u0644\u0635\u062d\u0629 \u0627\u0644\u0639\u0627\u0645\u0629", "Public health administration"),

    ("maintenance or support fees", "Maintenance or support fees"),
    ("\u0631\u0633\u0648\u0645 \u0627\u0644\u0635\u064a\u0627\u0646\u0629 \u0648\u0627\u0644\u062f\u0639\u0645", "Maintenance or support fees"),

    ("expert witness service", "Expert witness service"),
    ("\u062e\u062f\u0645\u0627\u062a \u0627\u0644\u0634\u0647\u0648\u062f \u0627\u0644\u062e\u0628\u0631\u0627\u0621", "Expert witness service"),

    ("notebook computers", "Notebook computers"),
    ("\u0623\u062c\u0647\u0632\u0629 \u0627\u0644\u062d\u0627\u0633\u0628 \u0627\u0644\u0645\u062d\u0645\u0648\u0644\u0629", "Notebook computers"),

    ("photocopiers", "Photocopiers"),
    ("\u0622\u0644\u0627\u062a \u062a\u0635\u0648\u064a\u0631 \u0627\u0644\u0645\u0633\u062a\u0646\u062f\u0627\u062a", "Photocopiers"),
)


CATEGORY_ALIASES = {
    _normalize_question_text(alias): canonical
    for alias, canonical in _CATEGORY_ALIAS_PAIRS
}


def _canonical_category_name(category: str) -> str:
    original = str(category or "").strip()

    if not original:
        return ""

    normalized = _normalize_question_text(original)

    return CATEGORY_ALIASES.get(normalized, original)


def _extract_category_details(question: str, normalized_text: str):
    english_patterns = (
        r"(?:details?|information|info)\s+"
        r"(?:for|of|about)\s+(?:the\s+)?categor(?:y|ies)\s+(.+)$",

        r"(?:categor(?:y|ies)\s+details?)\s+"
        r"(?:for|of|about)?\s*(.+)$",
    )

    arabic_patterns = (
        r"(?:\u062a\u0641\u0627\u0635\u064a\u0644|"
        r"\u0645\u0639\u0644\u0648\u0645\u0627\u062a|"
        r"\u0628\u064a\u0627\u0646\u0627\u062a)\s+"
        r"(?:\u0639\u0646\s+)?"
        r"(?:\u0641\u0626\u0647|\u0627\u0644\u0641\u0626\u0647)\s+(.+)$",
    )

    for pattern in english_patterns:
        match = re.search(
            pattern,
            question,
            flags=re.IGNORECASE,
        )

        if match:
            category = match.group(1).strip()
            category = re.sub(r"[\s.,;:!?]+$", "", category)
            category = category.strip().strip("\"'`")

            if category:
                return _canonical_category_name(category)

    for pattern in arabic_patterns:
        match = re.search(pattern, normalized_text)

        if match:
            category = match.group(1).strip()
            category = re.sub(
                r"[\s.,;:!??\u061f]+$",
                "",
                category,
            ).strip()

            if category:
                return _canonical_category_name(category)

    detail_cues = (
        "details", "detail", "information", "info",
        "how many", "number of", "count", "spending",
        "total", "orders", "items",
        "\u062a\u0641\u0627\u0635\u064a\u0644",
        "\u0643\u0645",
        "\u0639\u062f\u062f",
        "\u0627\u062c\u0645\u0627\u0644\u064a",
        "\u0627\u0646\u0641\u0627\u0642",
        "\u0628\u0646\u0648\u062f",
        "\u0627\u0648\u0627\u0645\u0631",
    )

    if any(cue in normalized_text for cue in detail_cues):
        for alias in sorted(CATEGORY_ALIASES, key=len, reverse=True):
            if alias in normalized_text:
                return CATEGORY_ALIASES[alias]

    return None


class PlannerState(TypedDict):
    question: str
    plan: dict
    source: str


def _category_sort_by(text: str):
    spending_terms = (
        "total spending", "highest spending", "highest-spending",
        "highest spend", "largest spend", "most spending",
        "by spending", "spending", "total spend",
        "expenditure", "expenditures", "most expensive",
        "amount spent", "total value",
        "اكثر الفئات انفاقا",

        "\u0627\u0644\u0627\u0643\u062b\u0631 \u0627\u0646\u0641\u0627\u0642\u0627",
        "\u0627\u0644\u0627\u0639\u0644\u064a \u0627\u0646\u0641\u0627\u0642\u0627",
        "\u0627\u062c\u0645\u0627\u0644\u064a \u0627\u0644\u0627\u0646\u0641\u0627\u0642",
        "\u062d\u0633\u0628 \u0627\u0644\u0627\u0646\u0641\u0627\u0642",
        "\u0627\u0644\u0627\u0646\u0641\u0627\u0642",
        "\u0627\u0644\u0627\u0643\u062b\u0631 \u0635\u0631\u0641\u0627",
        "\u0642\u064a\u0645\u0629 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a",
    )

    line_item_terms = (
        "most ordered categor",
        "most frequently ordered categor",
        "most requested categor",
        "most purchased categor",
        "most frequently purchased categor",
        "by line-item count",
        "by line item count",
        "line-item count",
        "line item count",
        "number of line items",
        "by item count",
        "item count",
        "most frequent categor",
        "ordered most often",
        "frequency of orders",
        "purchased most frequently",
        "most common procurement categor",

        "\u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
        "\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
        "\u0627\u0644\u0627\u0643\u062b\u0631 \u0634\u0631\u0627\u0621",
        "\u062d\u0633\u0628 \u0639\u062f\u062f \u0627\u0644\u0628\u0646\u0648\u062f",
        "\u0639\u062f\u062f \u0627\u0644\u0628\u0646\u0648\u062f",
        "\u062d\u0633\u0628 \u0639\u062f\u062f \u0627\u0644\u0627\u0635\u0646\u0627\u0641",
        "\u0639\u062f\u062f \u0627\u0644\u0627\u0635\u0646\u0627\u0641",
        "\u0627\u0644\u0627\u0643\u062b\u0631 \u062a\u0643\u0631\u0627\u0631\u0627",
        "\u062a\u0643\u0631\u0627\u0631 \u0627\u0644\u0637\u0644\u0628\u0627\u062a",
        "\u0627\u0644\u0627\u0643\u062b\u0631 \u0634\u064a\u0648\u0639\u0627",
    )

    if any(term in text for term in spending_terms):
        return "total_spending"

    # Allow descriptive words between ordering verbs and category names.
    line_item_patterns = (
        r"\u0627\u0643\u062b\u0631\s+(?:\u0627\u0644)?\u0641\u0626\u0627\u062a(?:\s+\u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a)?\s+\u062a\u0643\u0631\u0627\u0631",
        r"\bmost\s+(?:frequently\s+)?(?:ordered|requested|purchased)\s+(?:[a-z-]+\s+){0,3}categor(?:y|ies)\b",
    )

    if any(re.search(pattern, text) for pattern in line_item_patterns):
        return "line_items"

    if any(term in text for term in line_item_terms):
        return "line_items"

    return None


def _rule_based_plan(question: str) -> dict:
    text = question.lower()

    # Normalize Arabic spelling and remove diacritics for reliable matching.
    text = text.translate(str.maketrans({
        "\u0623": "\u0627", "\u0625": "\u0627", "\u0622": "\u0627",
        "\u0649": "\u064a", "\u0629": "\u0647",
    }))
    text = re.sub(r"[\u064b-\u065f\u0670]", "", text)

    dates = re.findall(r"(?<!\d)(20\d{2}-\d{2}-\d{2})(?!\d)", text)
    date_args = {}
    if len(dates) >= 2:
        date_args = {"start_date": dates[0], "end_date": dates[1]}
    elif len(dates) == 1:
        date_value = dates[0]
        date_prefix = text[:text.index(date_value)]

        end_only = re.search(
            r"(?:\b(?:until|through|up\s+to|up\s+until|by|as\s+of)\s+(?:(?:the\s+)?date\s+)?"
            r"|\u062d\u062a\u064a\s*(?:\u062a\u0627\u0631\u064a\u062e\s*)?"
            r"|\u0627\u0644\u064a\s*(?:\u062a\u0627\u0631\u064a\u062e\s*)?)$",
            date_prefix,
        )

        start_only = re.search(
            r"(?:\b(?:from|since|starting\s+from|beginning\s+from|as\s+from)\s+(?:(?:the\s+)?date\s+)?"
            r"|\u0645\u0646(?:\s+\u062a\u0627\u0631\u064a\u062e)?\s*"
            r"|\u0645\u0646\u0630(?:\s+\u062a\u0627\u0631\u064a\u062e)?\s*)$",
            date_prefix,
        )

        if end_only:
            date_args = {"end_date": date_value}
        elif start_only:
            date_args = {"start_date": date_value}
        else:
            # Preserve single-day behavior when no direction is specified.
            date_args = {"start_date": date_value, "end_date": date_value}

    item_terms = (
        "most frequently ordered line items",
        "most frequently ordered items",
        "most ordered line items",
        "most ordered items",
        "most ordered item",
        "top line items",
        "top ordered items",
        "most frequently purchased line items",
        "most frequently purchased line item",
        "most commonly purchased line items",
        "most commonly purchased line item",
        "most requested line items",
        "most requested line item",

        "\u0627\u0643\u062b\u0631 \u0628\u0646\u0648\u062f \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u062a\u0643\u0631\u0627\u0631\u0627",
        "\u0628\u0646\u0648\u062f \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0627\u0644\u0627\u0643\u062b\u0631 \u062a\u0643\u0631\u0627\u0631\u0627",
        "\u0627\u0643\u062b\u0631 \u0628\u0646\u0648\u062f \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0637\u0644\u0628\u0627",
        "\u0628\u0646\u0648\u062f \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
        "most frequently purchased items",
        "most purchased items",
        "most common line items",
        "most frequent items",
        "frequently ordered items",
        "items ordered most often",
        "items are ordered most often",
        "which items are ordered most often",
        "which items are ordered most frequently",
        "line items ordered most often",
        "line item frequency",
        "item frequency",

        "\u0627\u0643\u062b\u0631 \u0627\u0644\u0628\u0646\u0648\u062f \u0637\u0644\u0628\u0627",
        "\u0627\u0644\u0628\u0646\u0648\u062f \u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
        "\u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627 \u0645\u0646 \u0627\u0644\u0628\u0646\u0648\u062f",
        "\u0627\u0643\u062b\u0631 \u0627\u0644\u0627\u0635\u0646\u0627\u0641 \u0637\u0644\u0628\u0627",
        "\u0627\u0644\u0627\u0635\u0646\u0627\u0641 \u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
        "\u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627 \u0645\u0646 \u0627\u0644\u0627\u0635\u0646\u0627\u0641",
        "\u0627\u0643\u062b\u0631 \u0627\u0644\u0645\u0648\u0627\u062f \u0637\u0644\u0628\u0627",
        "\u0627\u0644\u0645\u0648\u0627\u062f \u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
        "\u0627\u0644\u0628\u0646\u062f \u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
        "\u0627\u0643\u062b\u0631 \u0627\u0644\u0628\u0646\u0648\u062f \u062a\u0643\u0631\u0627\u0631\u0627",
        "\u0627\u0644\u0628\u0646\u0648\u062f \u0627\u0644\u0627\u0643\u062b\u0631 \u062a\u0643\u0631\u0627\u0631\u0627",
        "\u0627\u0643\u062b\u0631 \u0628\u0646\u0648\u062f \u0627\u0644\u0634\u0631\u0627\u0621 \u062a\u0643\u0631\u0627\u0631\u0627",
        "\u0628\u0646\u0648\u062f \u0627\u0644\u0634\u0631\u0627\u0621 \u0627\u0644\u0627\u0643\u062b\u0631 \u062a\u0643\u0631\u0627\u0631\u0627",
        "\u0627\u0643\u062b\u0631 \u0627\u0644\u0627\u0635\u0646\u0627\u0641 \u0634\u0631\u0627\u0621",
        "\u0627\u0644\u0627\u0635\u0646\u0627\u0641 \u0627\u0644\u0627\u0643\u062b\u0631 \u0634\u0631\u0627\u0621",
        "\u0627\u0643\u062b\u0631 \u0627\u0644\u0645\u0646\u062a\u062c\u0627\u062a \u0637\u0644\u0628\u0627",
        "\u0627\u0644\u0645\u0646\u062a\u062c\u0627\u062a \u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
    )

    if any(term in text for term in item_terms):
        return {"intent": "top_line_items", **date_args}

    category = _extract_category_details(question, text)

    if category:
        return {
            "intent": "category_details",
            "category": category,
        }

    category_terms = (
        "categor", "commodity",
        "top categor", "categories", "category",
        "\u0627\u0644\u0641\u0626\u0627\u062a",
        "\u0627\u0644\u0641\u0626\u0647",
        "\u0627\u0644\u0627\u0635\u0646\u0627\u0641",
        "\u0627\u0644\u0633\u0644\u0639",
        "\u0627\u0643\u062b\u0631 \u0627\u0644\u0641\u0626\u0627\u062a",
        "\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
        "\u0641\u0626\u0627\u062a",
        "\u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a",
        "\u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u0637\u0644\u0628\u0627",
        "\u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627",
        "\u0627\u0643\u062b\u0631 \u0634\u0631\u0627\u0621"
    )
    quarter_terms = (
        "quarter", "highest spending", "highest-spending",
        "highest spend", "largest spend",
        "\u0627\u0639\u0644\u064a \u0631\u0628\u0639",
        "\u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0627\u0639\u0644\u064a",
        "\u0627\u0639\u0644\u064a \u0627\u0644\u0627\u0646\u0641\u0627\u0642",
        "\u0631\u0628\u0639 \u0645\u0646 \u062d\u064a\u062b \u0627\u0644\u0627\u0646\u0641\u0627\u0642",
        "\u0631\u0628\u0639 \u0633\u0646\u0647",
        "\u0627\u064a \u0631\u0628\u0639 \u0633\u0646\u0647",
        "\u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0633\u0646\u0648\u064a",
        "\u0627\u0639\u0644\u0649 \u0631\u0628\u0639 \u0633\u0646\u0647",
    )
    order_terms = (
        "order count", "number of orders", "orders by date",
        "how many orders", "count orders", "orders created",
        "purchase orders", "purchase order count",
        "\u0643\u0645 \u0639\u062f\u062f",
        "\u0639\u062f\u062f \u0627\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621",
        "\u0627\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621",
        "\u0639\u062f\u062f \u0627\u0644\u0637\u0644\u0628\u0627\u062a",
    )

    if any(term in text for term in category_terms):
        category_plan = {"intent": "top_categories"}
        sort_by = _category_sort_by(text)

        if sort_by is not None:
            category_plan["sort_by"] = sort_by

        return category_plan
    if any(term in text for term in order_terms):
        return {"intent": "orders_by_date", **date_args}
    if any(term in text for term in quarter_terms):
        return {"intent": "highest_spending_quarter"}
    if any(term in text for term in (
        "overview", "summary", "government procurement",
        "\u0627\u0639\u0631\u0636 \u0645\u0644\u062e\u0635",
        "\u0645\u0644\u062e\u0635 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a",
        "\u0646\u0638\u0631\u0647 \u0639\u0627\u0645\u0647",
    )):
        return {"intent": "overview"}

    return {"intent": "unknown"}

def _validate_plan(raw: dict) -> dict:
    intent = raw.get("intent")
    if intent not in ALLOWED_INTENTS:
        return {"intent": "unknown"}

    plan = {"intent": intent}

    if intent == "top_categories":
        sort_by = raw.get("sort_by")
        if sort_by in ("total_spending", "line_items"):
            plan["sort_by"] = sort_by

    if intent == "category_details":
        raw_category = raw.get("category")

        if (
            not isinstance(raw_category, str)
            or not raw_category.strip()
            or len(raw_category.strip()) > 300
        ):
            return {"intent": "unknown"}

        plan["category"] = _canonical_category_name(raw_category)

    for key in ("start_date", "end_date"):
        value = raw.get(key)
        if isinstance(value, str) and re.fullmatch(r"20\d{2}-\d{2}-\d{2}", value):
            try:
                date.fromisoformat(value)
            except ValueError:
                return {"intent": "unknown"}
            plan[key] = value

    if intent in ("orders_by_date", "top_line_items"):
        if plan.get("start_date") and plan.get("end_date"):
            if plan["start_date"] > plan["end_date"]:
                return {"intent": "unknown"}

    return plan



def _is_procurement_insights_request(question: str) -> bool:
    """Detect broad requests for procurement patterns, trends, or insights."""
    text = _normalize_question_text(question)

    english_patterns = (
        r"\binsights?\b",
        r"\bpatterns?\b",
        r"\btrends?\b",
        r"\banalysis\b",
        r"\banaly[sz](?:e|es|ed|ing)\b",
        r"\bkey findings\b",
        r"\bwhat stands out\b",
    )

    if any(re.search(pattern, text) for pattern in english_patterns):
        return True

    arabic_terms = (
        "\u0627\u0644\u0627\u0646\u0645\u0627\u0637",
        "\u0627\u0646\u0645\u0627\u0637",
        "\u0627\u0644\u0627\u062a\u062c\u0627\u0647\u0627\u062a",
        "\u0627\u062a\u062c\u0627\u0647\u0627\u062a",
        "\u0631\u0624\u0649",
        "\u062a\u062d\u0644\u064a\u0644",
        "\u062d\u0644\u0644",
        "\u0627\u0633\u062a\u0646\u062a\u0627\u062c\u0627\u062a",
        "\u0645\u0624\u0634\u0631\u0627\u062a",
        "\u0645\u0627 \u0627\u0644\u0630\u064a \u064a\u0638\u0647\u0631",
    )

    return any(term in text for term in arabic_terms)


def _is_supplier_comparison_request(question: str) -> bool:
    """Detect explicit supplier/vendor spending comparisons."""
    text = _normalize_question_text(question)

    english_supplier = bool(
        re.search(r"\b(?:suppliers?|vendors?)\b", text)
    )
    english_comparison = bool(
        re.search(r"\b(?:compare|comparison|rank|ranking|highest|top|most)\b", text)
    )
    english_spending = bool(
        re.search(r"\b(?:spend(?:ing)?|spent|expenditure|amount)\b", text)
    )

    if english_supplier and english_comparison and english_spending:
        return True

    arabic_supplier = any(
        term in text
        for term in (
            "\u0627\u0644\u0645\u0648\u0631\u062f",
            "\u0645\u0648\u0631\u062f",
        )
    )
    arabic_comparison = any(
        term in text
        for term in (
            "\u0642\u0627\u0631\u0646",
            "\u0645\u0642\u0627\u0631\u0646\u0647",
            "\u062a\u0631\u062a\u064a\u0628",
            "\u0627\u0639\u0644\u0649",
            "\u0627\u0644\u0627\u0639\u0644\u0649",
            "\u0627\u0644\u0627\u0643\u062b\u0631",
        )
    )
    arabic_spending = any(
        term in text
        for term in (
            "\u0627\u0646\u0641\u0627\u0642",
            "\u0635\u0631\u0641",
            "\u0642\u064a\u0645\u0647",
            "\u0645\u0628\u0627\u0644\u063a",
        )
    )

    return (
        arabic_supplier
        and arabic_comparison
        and arabic_spending
    )


def _classify_node(state: PlannerState) -> dict:
    question = state["question"]

    # Preserve deterministic classification for supported direct intents.
    rule_plan = _rule_based_plan(question)

    if _is_supplier_comparison_request(question):
        return {
            "plan": {"intent": "procurement_insights"},
            "source": "rules",
        }

    if (
        rule_plan.get("intent") in ("category_details", "top_line_items")
        or (
            rule_plan.get("intent") == "highest_spending_quarter"
            and _has_procurement_domain_signal(question)
        )
        or (
            rule_plan.get("intent") == "top_categories"
            and rule_plan.get("sort_by") in ("total_spending", "line_items")
        )
        or (
            rule_plan.get("intent") == "orders_by_date"
            and (
                rule_plan.get("start_date") is not None
                or rule_plan.get("end_date") is not None
            )
        )
    ):
        return {
            "plan": _validate_plan(rule_plan),
            "source": "rules",
        }

    # Broad procurement analysis is a deterministic backend capability.
    # The model classifies the request only; it never computes the metrics.
    if (
        _has_procurement_domain_signal(question)
        and _is_procurement_insights_request(question)
    ):
        return {
            "plan": {"intent": "procurement_insights"},
            "source": "rules",
        }

    # Do not ask the model to reinterpret unrelated general questions.
    if not _has_procurement_domain_signal(question):
        return {
            "plan": {"intent": "unknown"},
            "source": "rules",
        }

    try:
        base_url = os.getenv(
            "OLLAMA_BASE_URL",
            "http://127.0.0.1:11434/v1",
        ).rstrip("/")

        model = os.getenv(
            "OLLAMA_MODEL",
            "qwen2.5-coder:1.5b",
        )

        timeout = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "90"))

        client = OpenAI(
            api_key="ollama",
            base_url=base_url,
            timeout=timeout,
            max_retries=0,
        )

        response = client.chat.completions.create(
            model=model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Classify questions about the procurement dataset only. "
                        "Return exactly one JSON object and no Markdown. "
                        "Allowed intent values: overview, orders_by_date, "
                        "highest_spending_quarter, top_categories, "
                        "top_line_items, category_details, "
                        "procurement_insights, unknown. "
                        "Analytical questions about procurement records, "
                        "purchasing activity, orders, suppliers, departments, "
                        "spending, commodities, categories, or line items are "
                        "in scope, including open-ended requests for patterns, "
                        "trends, comparisons, and insights. "
                        "Use procurement_insights for broad requests for "
                        "procurement patterns, trends, findings, or analysis. "
                        "Use procurement_insights for supplier or vendor spending comparisons "
                        "and highest-spending supplier requests because the report "
                        "includes ranked supplier results. Do not use it for "
                        "other specific top-lists or counts. "
                        "Distinguish top_line_items (individual purchased item "
                        "descriptions) from top_categories (commodity or category "
                        "groupings). Never classify an individual item as a category. "
                        "A mere mention of procurement does not make an "
                        "unrelated request an in-scope analytics question. "
                        "Return intent unknown for general knowledge, geography, "
                        "arithmetic, science, creative writing, jokes, or other "
                        "unrelated requests. "
                        "Use overview only when explicitly asked for an overview "
                        "or summary of this procurement dataset. Never use "
                        "overview as a default or fallback. When uncertain or "
                        "unsupported, return unknown. "
                        "For top_categories, set sort_by to total_spending "
                        "for spending or expenditure rankings, or line_items "
                        "for frequency or item-count rankings; omit sort_by "
                        "when no ranking metric is requested. "
                        "For category_details, extract the requested category "
                        "name into the category field. "
                        "For orders_by_date, extract start_date and end_date "
                        "only when explicitly supplied, in YYYY-MM-DD format. "
                        "Never invent dates or category names. "
                        "Never provide MongoDB queries, field names, pipelines, "
                        "answers, or additional descriptive fields."
                    ),
                },
                {"role": "user", "content": question},
            ],
        )

        content = response.choices[0].message.content

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Ollama returned an empty classification.")

        raw_plan = json.loads(content)

        if not isinstance(raw_plan, dict):
            raise ValueError("Ollama classification must be a JSON object.")

        return {
            "plan": _validate_plan(raw_plan),
            "source": "ollama",
        }

    except Exception:
        # Preserve deterministic fallback if local Ollama is unavailable.
        return {
            "plan": _validate_plan(_rule_based_plan(question)),
            "source": "rules",
        }

_builder = StateGraph(PlannerState)
_builder.add_node("classify", _classify_node)
_builder.set_entry_point("classify")
_builder.add_edge("classify", END)
_planner = _builder.compile()


def plan_question(question: str) -> tuple[dict, str]:
    result = _planner.invoke({
        "question": question,
        "plan": {},
        "source": "rules",
    })
    return result["plan"], result["source"]

