"""Constrained natural-language planner using LangGraph and OpenAI.

The LLM can select only approved analytical intents. It cannot generate
MongoDB filters, field names, or aggregation pipelines.
"""

import json
import os
import re
from typing import TypedDict

from langgraph.graph import END, StateGraph
from openai import OpenAI


ALLOWED_INTENTS = {
    "overview",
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
        date_args = {"start_date": dates[0], "end_date": dates[0]}

    item_terms = (
        "most frequently ordered line items",
        "most frequently ordered items",
        "most ordered line items",
        "most ordered items",
        "most ordered item",
        "top line items",
        "top ordered items",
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
        "اكثر البنود طلبا",
        "البنود الاكثر طلبا",
        "الاكثر طلبا من البنود",
        "اكثر الاصناف طلبا",
        "الاصناف الاكثر طلبا",
        "الاكثر طلبا من الاصناف",
        "اكثر المواد طلبا",
        "المواد الاكثر طلبا",
        "البند الاكثر طلبا",
        "البنود الاكثر تكرارا",
        "اكثر الاصناف شراء",
        "الاصناف الاكثر شراء",
        "اكثر المنتجات طلبا",
        "المنتجات الاكثر طلبا",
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
        return {"intent": "top_categories"}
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
            plan[key] = value

    if intent in ("orders_by_date", "top_line_items"):
        if plan.get("start_date") and plan.get("end_date"):
            if plan["start_date"] > plan["end_date"]:
                return {"intent": "unknown"}

    return plan


def _classify_node(state: PlannerState) -> dict:
    question = state["question"]

    # Named category details use deterministic classification.
    rule_plan = _rule_based_plan(question)

    if rule_plan.get("intent") in ("category_details", "top_line_items"):
        return {"plan": _validate_plan(rule_plan)}

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        return {"plan": _validate_plan(_rule_based_plan(question))}

    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Classify the procurement question. Return JSON only. "
                        "Allowed intent values: overview, orders_by_date, "
                        "highest_spending_quarter, top_categories, "
                        "top_line_items, category_details, unknown. "
                        "For category_details, extract the requested category "
                        "name into the category field. "
                        "For orders_by_date, extract start_date and end_date "
                        "only when explicitly supplied, in YYYY-MM-DD format. "
                        "Never provide MongoDB queries, field names, or pipelines. "
                        "Do not invent dates."
                    ),
                },
                {"role": "user", "content": question},
            ],
        )
        raw = json.loads(response.choices[0].message.content or "{}")
        return {"plan": _validate_plan(raw)}
    except Exception:
        # Keep the API usable if the model service is temporarily unavailable.
        return {"plan": _validate_plan(_rule_based_plan(question))}


_builder = StateGraph(PlannerState)
_builder.add_node("classify", _classify_node)
_builder.set_entry_point("classify")
_builder.add_edge("classify", END)
_planner = _builder.compile()


def plan_question(question: str) -> tuple[dict, str]:
    result = _planner.invoke({"question": question, "plan": {}})
    source = "openai_langgraph" if os.getenv("OPENAI_API_KEY") else "rules_fallback"
    return result["plan"], source

