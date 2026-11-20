"""RUSHD AI procurement analytics API."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal
import re
from typing import Generator, Literal, Optional
from uuid import UUID

from bson import Decimal128, ObjectId
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator
from pymongo.collection import Collection

from backend.backend.data_access import ProcurementDataAccess
from backend.ingestion_config import DATABASE_NAME, COLLECTION_NAME
from backend.api.planner import plan_question
from backend.api.conversation_memory import conversation_store


DATE_FIELD = "Creation_Date_BSON"
AMOUNT_FIELD = "Total_Price_Cleaned_BSON"
ORDER_FIELD = "Purchase Order Number"
SUPPLIER_CODE_FIELD = "Supplier Code"
DEPARTMENT_FIELD = "Department Name"
ORDER_IDENTITY_FIELDS = (
    ORDER_FIELD,
    SUPPLIER_CODE_FIELD,
    DEPARTMENT_FIELD,
)
ITEM_NAME_FIELD = "Item Name"

LINE_ITEM_TEXT_FIELDS = (
    "Item Name",
    "Item Description",
    "Classification Codes",
    "Normalized UNSPSC",
    "Commodity Title",
    "Class Title",
    "Family Title",
    "Segment Title",
)
LINE_ITEM_DECIMAL_FIELDS = (
    "Quantity_BSON",
    "Unit_Price_BSON",
    "Total_Price_BSON",
    "Unit_Price_Cleaned_BSON",
    "Total_Price_Cleaned_BSON",
)
LINE_ITEM_NUMERIC_CODE_FIELDS = ("Class", "Family", "Segment")

CATEGORY_FIELDS = (
    "Commodity Title",
    "Family Title",
    "Class Title",
    "Segment Title",
    "Item Name",
)

app = FastAPI(
    title="RUSHD AI - Procurement Intelligence Assistant",
    description=(
        "Read-only procurement analytics and natural-language question API."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173", "http://127.0.0.1:4173", "http://localhost:4174", "http://127.0.0.1:4174", "http://127.0.0.1:4175"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ExplorerContext(BaseModel):
    type: Literal["quarter", "category"]
    year: Optional[int] = Field(default=None, ge=1900, le=2100)
    quarter: Optional[int] = Field(default=None, ge=1, le=4)
    category: Optional[str] = Field(default=None, min_length=1, max_length=300)

    @model_validator(mode="after")
    def validate_selection(self):
        if self.type == "quarter":
            if (
                self.year is None
                or self.quarter is None
                or self.category is not None
            ):
                raise ValueError(
                    "Quarter context requires year and quarter only."
                )

        elif (
            not self.category
            or not self.category.strip()
            or self.year is not None
            or self.quarter is not None
        ):
            raise ValueError(
                "Category context requires a non-empty category only."
            )

        return self


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    context: Optional[ExplorerContext] = None
    conversation_id: Optional[UUID] = None


def _references_selected_context(question: str) -> bool:
    text = question.lower()

    text = text.translate(str.maketrans({
        "\u0623": "\u0627",
        "\u0625": "\u0627",
        "\u0622": "\u0627",
        "\u0649": "\u064a",
        "\u0629": "\u0647",
    }))

    text = re.sub(r"[\u064b-\u065f\u0670]", "", text)
    text = re.sub(r"[?!.,;:\u061f\u060c]+", " ", text)
    text = " ".join(text.split())

    references = (
        "this category",
        "in this category",
        "selected category",
        "the selected category",
        "that category",
        "in that category",
        "this quarter",
        "selected quarter",
        "the selected quarter",
        "that quarter",
        "in that quarter",
        "same quarter",
        "this selection",
        "in this selection",
        "that selection",
        "in that selection",
        "selected item",
        "this item",
        "here",
        "\u0647\u0630\u0647 \u0627\u0644\u0641\u0626\u0647",
        "\u0641\u064a \u0647\u0630\u0647 \u0627\u0644\u0641\u0626\u0647",
        "\u0627\u0644\u0641\u0626\u0647 \u0627\u0644\u0645\u062d\u062f\u062f\u0647",
        "\u0627\u0644\u0641\u0626\u0647 \u0627\u0644\u0645\u062e\u062a\u0627\u0631\u0647",
        "\u062a\u0644\u0643 \u0627\u0644\u0641\u0626\u0647",
        "\u0647\u0630\u0627 \u0627\u0644\u0631\u0628\u0639",
        "\u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0645\u062d\u062f\u062f",
        "\u0627\u0644\u0631\u0628\u0639 \u0627\u0644\u0645\u062e\u062a\u0627\u0631",
        "\u0630\u0644\u0643 \u0627\u0644\u0631\u0628\u0639",
        "\u0641\u064a \u0630\u0644\u0643 \u0627\u0644\u0631\u0628\u0639",
        "\u0647\u0630\u0627 \u0627\u0644\u0627\u062e\u062a\u064a\u0627\u0631",
        "\u0627\u0644\u0639\u0646\u0635\u0631 \u0627\u0644\u0645\u062d\u062f\u062f",
        "\u0627\u0644\u0639\u0646\u0635\u0631 \u0627\u0644\u0645\u062e\u062a\u0627\u0631",
        "\u0647\u0630\u0627 \u0627\u0644\u0639\u0646\u0635\u0631",
        "\u0641\u064a\u0647",
        "\u0641\u064a\u0647\u0627",
        "\u0639\u0646\u0647",
        "\u0639\u0646\u0647\u0627",
        "\u0643\u0645 \u0639\u062f\u062f \u0627\u0644\u0637\u0644\u0628\u0627\u062a",
        "\u0643\u0645 \u0639\u062f\u062f \u0627\u0644\u0627\u0648\u0627\u0645\u0631",
        "\u0643\u0645 \u0628\u0644\u063a \u0627\u0644\u0627\u0646\u0641\u0627\u0642",
    )

    if any(term in text for term in references):
        return True

    # Match standalone English pronouns, not incidental substrings.
    return bool(
        re.search(r"\b(?:it|its|there|them|that|those|same)\b", text)
    )



def _date_follow_up_year(question: str) -> Optional[int]:
    """Extract a year from a narrowly defined date follow-up."""
    text = str(question or "").lower()

    text = text.translate(str.maketrans({
        "\u0623": "\u0627",
        "\u0625": "\u0627",
        "\u0622": "\u0627",
        "\u0649": "\u064a",
        "\u0629": "\u0647",
    }))

    text = re.sub(r"[\u064b-\u065f\u0670]", "", text)
    text = re.sub(r"[?!.,;:\u061f\u060c]+", " ", text)
    text = " ".join(text.split())

    patterns = (
        r"^(?:and\s+)?(?:what|how)\s+about\s+"
        r"(?:(?:the\s+)?year\s+)?(20\d{2})$",

        r"^and\s+(?:(?:the\s+)?year\s+)?(20\d{2})$",

        r"^(?:and\s+)?(?:in|for)\s+"
        r"(?:(?:the\s+)?year\s+)?(20\d{2})$",

        r"^\u0648?(?:\u0645\u0627\u0630\u0627|\u0645\u0627)\s+"
        r"\u0639\u0646\s+"
        r"(?:(?:\u0639\u0627\u0645|\u0633\u0646\u0647)\s+)?"
        r"(20\d{2})$",

        r"^\u0648?(?:\u0641\u064a|\u0639\u0646)\s+"
        r"(?:(?:\u0639\u0627\u0645|\u0633\u0646\u0647)\s+)?"
        r"(20\d{2})$",

        r"^\u0648(?:(?:\u0639\u0627\u0645|\u0633\u0646\u0647)\s+)?"
        r"(20\d{2})$",
    )

    for pattern in patterns:
        match = re.fullmatch(pattern, text)
        if match:
            return int(match.group(1))

    return None


def _resolve_date_follow_up_plan(
    question: str,
    messages: list[dict],
) -> Optional[dict]:
    """
    Resolve a year-only follow-up through a contiguous chain of
    successful orders-by-date exchanges.

    Walk backwards over earlier year-only follow-ups until the original
    independently classifiable date question is found.
    """
    if len(messages) < 2 or len(messages) % 2 != 0:
        return None

    year = _date_follow_up_year(question)
    if year is None:
        return None

    index = len(messages) - 2

    while index >= 0:
        previous_user = messages[index]
        previous_assistant = messages[index + 1]

        if (
            previous_user.get("role") != "user"
            or previous_assistant.get("role") != "assistant"
            or previous_assistant.get("intent") != "orders_by_date"
        ):
            return None

        previous_question = previous_user.get("content")
        if not isinstance(previous_question, str) or not previous_question.strip():
            return None

        # A prior year-only follow-up is not an independent baseline.
        # Continue backwards through the same uninterrupted date-query chain.
        if _date_follow_up_year(previous_question) is not None:
            index -= 2
            continue

        previous_plan, _ = plan_question(previous_question)

        if previous_plan.get("intent") != "orders_by_date":
            return None

        previous_start = previous_plan.get("start_date")
        previous_end = previous_plan.get("end_date")

        if previous_start and previous_end:
            return {
                "intent": "orders_by_date",
                "start_date": f"{year:04d}-01-01",
                "end_date": f"{year:04d}-12-31",
            }

        if previous_end:
            return {
                "intent": "orders_by_date",
                "end_date": f"{year:04d}-12-31",
            }

        if previous_start:
            return {
                "intent": "orders_by_date",
                "start_date": f"{year:04d}-01-01",
            }

        return None

    return None

def get_collection() -> Generator[Collection, None, None]:
    """Create and close one read-only application connection per request."""
    access = ProcurementDataAccess()

    try:
        access.connect()
        if access.collection is None:
            raise RuntimeError("MongoDB collection was not initialized.")
    except Exception as exc:
        access.close()
        raise HTTPException(
            status_code=503,
            detail="MongoDB connection failed. Check the local MongoDB service and configuration.",
        ) from exc

    # Keep endpoint exceptions outside the connection-error handler.
    try:
        yield access.collection
    finally:
        access.close()


def _quarter_answer_mode(question: str) -> str:
    """Select the requested quarter metric without changing its data context."""
    text = str(question or "").lower()

    text = text.translate(str.maketrans({
        "\u0623": "\u0627",
        "\u0625": "\u0627",
        "\u0622": "\u0627",
        "\u0649": "\u064a",
        "\u0629": "\u0647",
    }))

    text = re.sub(r"[\u064b-\u065f\u0670]", "", text)
    text = " ".join(text.split())

    spending_terms = (
        "spending",
        "spend",
        "expenditure",
        "amount spent",
        "total amount",
        "\u0627\u0644\u0627\u0646\u0641\u0627\u0642",
        "\u0627\u0646\u0641\u0627\u0642",
        "\u0627\u0644\u0635\u0631\u0641",
        "\u0627\u0644\u0645\u0628\u0644\u063a",
    )

    order_terms = (
        "order count",
        "number of orders",
        "how many orders",
        "count orders",
        "purchase orders",
        "purchase order",
        "orders",
        "\u0627\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621",
        "\u0627\u0645\u0631 \u0634\u0631\u0627\u0621",
        "\u0639\u062f\u062f \u0627\u0644\u0637\u0644\u0628\u0627\u062a",
        "\u0627\u0644\u0637\u0644\u0628\u0627\u062a",
    )

    line_item_terms = (
        "line items",
        "line item",
        "\u0639\u062f\u062f \u0627\u0644\u0628\u0646\u0648\u062f",
        "\u0627\u0644\u0628\u0646\u0648\u062f",
        "\u0628\u0646\u0648\u062f",
    )

    requested_modes = []

    if any(term in text for term in spending_terms):
        requested_modes.append("spending")

    if any(term in text for term in order_terms):
        requested_modes.append("orders")

    if any(term in text for term in line_item_terms):
        requested_modes.append("line_items")

    if len(requested_modes) == 1:
        return requested_modes[0]

    return "summary"


def _json_safe(value):
    if isinstance(value, Decimal128):
        return float(value.to_decimal())
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    return value


def _date_filter(start_date: Optional[date], end_date: Optional[date]) -> dict:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date must be on or before end_date.",
        )

    bounds = {}
    if start_date:
        bounds["$gte"] = datetime.combine(start_date, time.min)
    if end_date:
        bounds["$lt"] = datetime.combine(end_date + timedelta(days=1), time.min)

    return {DATE_FIELD: bounds} if bounds else {}


def _order_identity_key() -> dict:
    """Return the candidate composite procurement identity.

    Supplier Code is numeric. BSON NaN values are retained as a shared
    missing-value component rather than excluded from the identity.
    """
    return {
        "purchase_order_number": f"${ORDER_FIELD}",
        "supplier_code": f"${SUPPLIER_CODE_FIELD}",
        "department_name": f"${DEPARTMENT_FIELD}",
    }


def _line_item_detail_expression() -> dict:
    """Return a MongoDB expression identifying records with actual item detail."""
    conditions = []

    for field in LINE_ITEM_TEXT_FIELDS:
        field_ref = f"${field}"
        conditions.append({
            "$cond": [
                {"$eq": [{"$type": field_ref}, "string"]},
                {"$ne": [{"$trim": {"input": field_ref}}, ""]},
                False,
            ]
        })

    for field in LINE_ITEM_DECIMAL_FIELDS:
        field_ref = f"${field}"
        conditions.append({
            "$cond": [
                {"$eq": [{"$type": field_ref}, "decimal"]},
                {"$ne": [{"$toString": field_ref}, "NaN"]},
                False,
            ]
        })

    for field in LINE_ITEM_NUMERIC_CODE_FIELDS:
        field_ref = f"${field}"
        conditions.append({
            "$cond": [
                {"$isNumber": field_ref},
                {"$ne": [{"$toString": field_ref}, "NaN"]},
                False,
            ]
        })

    return {"$or": conditions}


def _line_item_count(
    collection: Collection,
    filters: Optional[dict] = None,
) -> int:
    """Count records containing at least one meaningful line-item detail."""
    query = dict(filters or {})
    query["$expr"] = _line_item_detail_expression()
    return collection.count_documents(query)


def _order_count(collection: Collection, filters: dict) -> int:
    pipeline = [
        {
            "$match": {
                **(filters or {}),
                ORDER_FIELD: {"$type": "string"},
                SUPPLIER_CODE_FIELD: {"$type": "number"},
                DEPARTMENT_FIELD: {"$type": "string"},
            }
        },
        {"$group": {"_id": _order_identity_key()}},
        {"$count": "total_orders"},
    ]
    result = list(collection.aggregate(pipeline, allowDiskUse=True))
    return int(result[0]["total_orders"]) if result else 0


def _spending_total(collection: Collection, filters: dict) -> float:
    pipeline = [
        {"$match": filters},
        {
            "$group": {
                "_id": None,
                "total_spending": {"$sum": f"${AMOUNT_FIELD}"},
            }
        },
    ]
    result = list(collection.aggregate(pipeline, allowDiskUse=True))
    if not result:
        return 0.0

    value = result[0].get("total_spending") or 0

    if isinstance(value, Decimal128):
        value = value.to_decimal()

    return float(value)


def _quarterly_spending(
    collection: Collection,
    filters: Optional[dict] = None,
) -> list[dict]:
    # Apply the selected creation-date range before grouping.
    pipeline = [
        {
            "$match": {
                DATE_FIELD: {
                    "$type": "date",
                    **(filters or {}).get(DATE_FIELD, {}),
                },
                ORDER_FIELD: {"$type": "string"},
                SUPPLIER_CODE_FIELD: {"$type": "number"},
                DEPARTMENT_FIELD: {"$type": "string"},
            }
        },
        {
            "$group": {
                "_id": {
                    "year": {"$year": f"${DATE_FIELD}"},
                    "quarter": {
                        "$ceil": {
                            "$divide": [{"$month": f"${DATE_FIELD}"}, 3]
                        }
                    },
                    "order": _order_identity_key(),
                },
                "order_spending": {"$sum": f"${AMOUNT_FIELD}"},
                "line_items": {
                    "$sum": {
                        "$cond": [_line_item_detail_expression(), 1, 0]
                    }
                },
            }
        },
        {
            "$group": {
                "_id": {
                    "year": "$_id.year",
                    "quarter": "$_id.quarter",
                },
                "total_spending": {"$sum": "$order_spending"},
                "order_count": {"$sum": 1},
                "line_items": {"$sum": "$line_items"},
            }
        },
        {"$sort": {"_id.year": 1, "_id.quarter": 1}},
        {
            "$project": {
                "_id": 0,
                "year": "$_id.year",
                "quarter": "$_id.quarter",
                "total_spending": 1,
                "order_count": 1,
                "line_items": 1,
            }
        },
    ]
    rows = list(collection.aggregate(pipeline, allowDiskUse=True))

    for row in rows:
        value = row.get("total_spending", 0)
        if isinstance(value, Decimal128):
            row["total_spending"] = value.to_decimal()

    return rows


def _top_categories(
    collection: Collection,
    limit: int,
    selected_category: Optional[str] = None,
    filters: Optional[dict] = None,
    sort_by: str = "line_items",
) -> list[dict]:
    sort_field = (
        sort_by
        if sort_by in ("line_items", "total_spending")
        else "line_items"
    )
    secondary_sort_field = (
        "line_items" if sort_field == "total_spending"
        else "total_spending"
    )

    switch_cases = []
    for field in CATEGORY_FIELDS:
        switch_cases.append({
            "case": {
                "$and": [
                    {"$eq": [{"$type": f"${field}"}, "string"]},
                    {"$ne": [f"${field}", ""]},
                ]
            },
            "then": f"${field}",
        })

    pipeline = [
        {
            "$match": {
                **(filters or {}),
                ORDER_FIELD: {"$type": "string"},
                SUPPLIER_CODE_FIELD: {"$type": "number"},
                DEPARTMENT_FIELD: {"$type": "string"},
            }
        },
        {"$set": {"_category": {"$switch": {
            "branches": switch_cases,
            "default": None,
        }}}},
        {"$match": {"_category": selected_category if selected_category is not None else {"$type": "string"}}},
        {
            "$group": {
                "_id": "$_category",
                "line_items": {"$sum": 1},
                "total_spending": {"$sum": f"${AMOUNT_FIELD}"},
                "orders": {"$addToSet": _order_identity_key()},
            }
        },
        {
            "$project": {
                "_id": 0,
                "category": "$_id",
                "line_items": 1,
                "total_spending": 1,
                "order_count": {"$size": "$orders"},
            }
        },
        {
            "$sort": {
                sort_field: -1,
                secondary_sort_field: -1,
                "category": 1,
            }
        },
        {"$limit": limit},
    ]
    return list(collection.aggregate(pipeline, allowDiskUse=True))


def _format_line_item_name(value: str) -> str:
    # Standardize display casing while preserving common short acronyms.
    acronyms = {
        "ew", "tra", "usb", "it", "hr", "usa", "uk",
        "api", "gpu", "cpu",
    }

    words = []
    for word in str(value or "").strip().split():
        if word.lower() in acronyms:
            words.append(word.upper())
        else:
            words.append(word[:1].upper() + word[1:].lower())

    return " ".join(words)


def _top_line_items(
    collection: Collection,
    limit: int,
    filters: Optional[dict] = None,
) -> list[dict]:
    # Rank procurement line-item records, not physical quantities.
    # Normalize case and surrounding whitespace before grouping.
    match_filters = {
        **(filters or {}),
        ITEM_NAME_FIELD: {"$type": "string"},
        ORDER_FIELD: {"$type": "string"},
        SUPPLIER_CODE_FIELD: {"$type": "number"},
        DEPARTMENT_FIELD: {"$type": "string"},
    }

    pipeline = [
        {"$match": match_filters},
        {
            "$set": {
                "_normalized_item_name": {
                    "$toLower": {
                        "$trim": {"input": f"${ITEM_NAME_FIELD}"}
                    }
                },
            }
        },
        {"$match": {"_normalized_item_name": {"$ne": ""}}},
        {
            "$group": {
                "_id": "$_normalized_item_name",
                "line_item_count": {"$sum": 1},
                "orders": {"$addToSet": _order_identity_key()},
            }
        },
        {
            "$project": {
                "_id": 0,
                "normalized_item_name": "$_id",
                "line_item_count": 1,
                "order_count": {"$size": "$orders"},
            }
        },
        {
            "$sort": {
                "line_item_count": -1,
                "order_count": -1,
                "normalized_item_name": 1,
            }
        },
        {"$limit": limit},
    ]

    rows = list(collection.aggregate(pipeline, allowDiskUse=True))

    if not rows:
        return []

    # Select the most frequent original spelling for only the ranked names.
    normalized_names = [
        row["normalized_item_name"] for row in rows
    ]

    variant_pipeline = [
        {"$match": match_filters},
        {
            "$set": {
                "_normalized_item_name": {
                    "$toLower": {
                        "$trim": {"input": f"${ITEM_NAME_FIELD}"}
                    }
                },
                "_display_item_name": {
                    "$trim": {"input": f"${ITEM_NAME_FIELD}"}
                },
            }
        },
        {
            "$match": {
                "_normalized_item_name": {"$in": normalized_names}
            }
        },
        {
            "$group": {
                "_id": {
                    "normalized": "$_normalized_item_name",
                    "display": "$_display_item_name",
                },
                "variant_records": {"$sum": 1},
            }
        },
        {
            "$sort": {
                "variant_records": -1,
                "_id.display": 1,
            }
        },
        {
            "$group": {
                "_id": "$_id.normalized",
                "display_name": {"$first": "$_id.display"},
            }
        },
    ]

    variants = list(
        collection.aggregate(variant_pipeline, allowDiskUse=True)
    )

    display_names = {
        row["_id"]: _format_line_item_name(row["display_name"])
        for row in variants
    }

    result = []
    for row in rows:
        normalized_name = row.pop("normalized_item_name")
        row["item_name"] = display_names.get(
            normalized_name,
            _format_line_item_name(normalized_name),
        )
        result.append(row)

    return result



def _insight_decimal(value):
    """Convert MongoDB numeric values to exact Python Decimal values."""
    if isinstance(value, Decimal128):
        return value.to_decimal()

    if isinstance(value, Decimal):
        return value

    if value is None:
        return Decimal("0")

    return Decimal(str(value))


def _financial_quality_summary(collection: Collection) -> dict:
    """Separate positive, negative, zero, and missing financial records."""

    amount = f"${AMOUNT_FIELD}"
    zero = Decimal128("0")

    is_decimal = {
        "$eq": [{"$type": amount}, "decimal"]
    }

    positive = {
        "$and": [
            is_decimal,
            {"$gt": [amount, zero]},
        ]
    }

    negative = {
        "$and": [
            is_decimal,
            {"$lt": [amount, zero]},
        ]
    }

    zero_amount = {
        "$and": [
            is_decimal,
            {"$eq": [amount, zero]},
        ]
    }

    pipeline = [
        {
            "$group": {
                "_id": None,
                "total_records": {"$sum": 1},
                "priced_records": {
                    "$sum": {"$cond": [is_decimal, 1, 0]}
                },
                "missing_amount_records": {
                    "$sum": {"$cond": [is_decimal, 0, 1]}
                },
                "positive_records": {
                    "$sum": {"$cond": [positive, 1, 0]}
                },
                "negative_records": {
                    "$sum": {"$cond": [negative, 1, 0]}
                },
                "zero_records": {
                    "$sum": {"$cond": [zero_amount, 1, 0]}
                },
                "positive_spending": {
                    "$sum": {"$cond": [positive, amount, zero]}
                },
                "negative_amounts_total": {
                    "$sum": {"$cond": [negative, amount, zero]}
                },
                "net_recorded_amount": {
                    "$sum": {"$cond": [is_decimal, amount, zero]}
                },
                "earliest_creation_date": {
                    "$min": f"${DATE_FIELD}"
                },
                "latest_creation_date": {
                    "$max": f"${DATE_FIELD}"
                },
            }
        }
    ]

    rows = list(collection.aggregate(pipeline, allowDiskUse=True))

    defaults = {
        "total_records": 0,
        "priced_records": 0,
        "missing_amount_records": 0,
        "positive_records": 0,
        "negative_records": 0,
        "zero_records": 0,
        "positive_spending": Decimal("0"),
        "negative_amounts_total": Decimal("0"),
        "net_recorded_amount": Decimal("0"),
        "earliest_creation_date": None,
        "latest_creation_date": None,
    }

    if not rows:
        return defaults

    result = rows[0]
    result.pop("_id", None)

    for field in (
        "positive_spending",
        "negative_amounts_total",
        "net_recorded_amount",
    ):
        result[field] = _insight_decimal(result.get(field))

    for field in (
        "total_records",
        "priced_records",
        "missing_amount_records",
        "positive_records",
        "negative_records",
        "zero_records",
    ):
        result[field] = int(result.get(field, 0))

    return result


def _supplier_insights(
    collection: Collection,
    limit: int = 10,
) -> dict:
    """Rank suppliers by positive recorded amounts using validated codes.

    Supplier Code is the grouping identity. Supplier Name is a display label.
    Non-integer, non-finite, or missing codes are excluded.
    """

    amount = f"${AMOUNT_FIELD}"
    zero = Decimal128("0")

    is_decimal = {
        "$eq": [{"$type": amount}, "decimal"]
    }

    supplier_name = {
        "$trim": {"input": "$Supplier Name"}
    }

    amount_value = {
        "$cond": [is_decimal, amount, zero]
    }

    pipeline = [
        {
            "$match": {
                SUPPLIER_CODE_FIELD: {"$type": "number"},
                "Supplier Name": {"$type": "string"},
                ORDER_FIELD: {"$type": "string"},
                DEPARTMENT_FIELD: {"$type": "string"},
            }
        },
        {
            "$set": {
                "_supplier_code_key": {
                    "$convert": {
                        "input": f"${SUPPLIER_CODE_FIELD}",
                        "to": "long",
                        "onError": None,
                        "onNull": None,
                    }
                },
                "_supplier_name": supplier_name,
                "_amount_value": amount_value,
            }
        },
        {
            "$match": {
                "_supplier_code_key": {"$ne": None},
                "_supplier_name": {"$ne": ""},
                "$expr": {
                    "$eq": [
                        f"${SUPPLIER_CODE_FIELD}",
                        {"$toDouble": "$_supplier_code_key"},
                    ]
                },
            }
        },
        {
            "$group": {
                "_id": {
                    "supplier_code": "$_supplier_code_key",
                    "purchase_order_number": f"${ORDER_FIELD}",
                    "department_name": f"${DEPARTMENT_FIELD}",
                },
                "supplier_name": {"$min": "$_supplier_name"},
                "record_count": {"$sum": 1},
                "line_items": {
                    "$sum": {
                        "$cond": [
                            _line_item_detail_expression(),
                            1,
                            0,
                        ]
                    }
                },
                "positive_spending": {
                    "$sum": {
                        "$cond": [
                            {"$gt": ["$_amount_value", zero]},
                            "$_amount_value",
                            zero,
                        ]
                    }
                },
                "negative_amounts_total": {
                    "$sum": {
                        "$cond": [
                            {"$lt": ["$_amount_value", zero]},
                            "$_amount_value",
                            zero,
                        ]
                    }
                },
                "net_recorded_amount": {
                    "$sum": "$_amount_value"
                },
            }
        },
        {
            "$group": {
                "_id": "$_id.supplier_code",
                "supplier_name": {"$first": "$supplier_name"},
                "record_count": {"$sum": "$record_count"},
                "order_count": {"$sum": 1},
                "line_items": {"$sum": "$line_items"},
                "positive_spending": {"$sum": "$positive_spending"},
                "negative_amounts_total": {
                    "$sum": "$negative_amounts_total"
                },
                "net_recorded_amount": {
                    "$sum": "$net_recorded_amount"
                },
            }
        },
        {
            "$facet": {
                "top_suppliers": [
                    {
                        "$sort": {
                            "positive_spending": -1,
                            "net_recorded_amount": -1,
                            "_id": 1,
                        }
                    },
                    {"$limit": limit},
                    {
                        "$project": {
                            "_id": 0,
                            "supplier_code": "$_id",
                            "supplier_name": 1,
                            "record_count": 1,
                            "order_count": 1,
                            "line_items": 1,
                            "positive_spending": 1,
                            "negative_amounts_total": 1,
                            "net_recorded_amount": 1,
                        }
                    },
                ],
                "summary": [
                    {
                        "$group": {
                            "_id": None,
                            "supplier_count": {"$sum": 1},
                            "valid_supplier_records": {
                                "$sum": "$record_count"
                            },
                            "valid_supplier_orders": {
                                "$sum": "$order_count"
                            },
                            "positive_spending": {
                                "$sum": "$positive_spending"
                            },
                            "negative_amounts_total": {
                                "$sum": "$negative_amounts_total"
                            },
                            "net_recorded_amount": {
                                "$sum": "$net_recorded_amount"
                            },
                        }
                    }
                ],
            }
        },
    ]

    results = list(collection.aggregate(pipeline, allowDiskUse=True))
    result = results[0] if results else {}

    top_suppliers = result.get("top_suppliers") or []
    summary_rows = result.get("summary") or []

    summary = summary_rows[0] if summary_rows else {
        "supplier_count": 0,
        "valid_supplier_records": 0,
        "valid_supplier_orders": 0,
        "positive_spending": Decimal("0"),
        "negative_amounts_total": Decimal("0"),
        "net_recorded_amount": Decimal("0"),
    }

    for row in top_suppliers:
        for field in (
            "positive_spending",
            "negative_amounts_total",
            "net_recorded_amount",
        ):
            row[field] = _insight_decimal(row.get(field))

        for field in (
            "supplier_code",
            "record_count",
            "order_count",
            "line_items",
        ):
            row[field] = int(row.get(field, 0))

    for field in (
        "positive_spending",
        "negative_amounts_total",
        "net_recorded_amount",
    ):
        summary[field] = _insight_decimal(summary.get(field))

    for field in (
        "supplier_count",
        "valid_supplier_records",
        "valid_supplier_orders",
    ):
        summary[field] = int(summary.get(field, 0))

    total_positive = summary["positive_spending"]

    top_positive = sum(
        (row["positive_spending"] for row in top_suppliers),
        Decimal("0"),
    )

    share_pct = (
        round(
            float(top_positive / total_positive * Decimal("100")),
            2,
        )
        if total_positive > 0
        else None
    )

    return {
        **summary,
        "top_10_positive_spending_share_pct": share_pct,
        "top_suppliers": top_suppliers,
    }


def _department_insights(
    collection: Collection,
    limit: int = 5,
) -> list[dict]:
    """Rank departments by positive recorded amounts."""

    amount = f"${AMOUNT_FIELD}"
    zero = Decimal128("0")

    is_decimal = {
        "$eq": [{"$type": amount}, "decimal"]
    }

    amount_value = {
        "$cond": [is_decimal, amount, zero]
    }

    pipeline = [
        {
            "$match": {
                ORDER_FIELD: {"$type": "string"},
                SUPPLIER_CODE_FIELD: {"$type": "number"},
                DEPARTMENT_FIELD: {"$type": "string"},
            }
        },
        {
            "$set": {
                "_department_name": {
                    "$trim": {"input": f"${DEPARTMENT_FIELD}"}
                },
                "_amount_value": amount_value,
            }
        },
        {
            "$match": {
                "_department_name": {
                    "$type": "string",
                    "$ne": "",
                }
            }
        },
        {
            "$group": {
                "_id": {
                    "department": "$_department_name",
                    "order": _order_identity_key(),
                },
                "record_count": {"$sum": 1},
                "line_items": {
                    "$sum": {
                        "$cond": [
                            _line_item_detail_expression(),
                            1,
                            0,
                        ]
                    }
                },
                "positive_spending": {
                    "$sum": {
                        "$cond": [
                            {"$gt": ["$_amount_value", zero]},
                            "$_amount_value",
                            zero,
                        ]
                    }
                },
                "negative_amounts_total": {
                    "$sum": {
                        "$cond": [
                            {"$lt": ["$_amount_value", zero]},
                            "$_amount_value",
                            zero,
                        ]
                    }
                },
                "net_recorded_amount": {
                    "$sum": "$_amount_value"
                },
            }
        },
        {
            "$group": {
                "_id": "$_id.department",
                "record_count": {"$sum": "$record_count"},
                "order_count": {"$sum": 1},
                "line_items": {"$sum": "$line_items"},
                "positive_spending": {"$sum": "$positive_spending"},
                "negative_amounts_total": {
                    "$sum": "$negative_amounts_total"
                },
                "net_recorded_amount": {
                    "$sum": "$net_recorded_amount"
                },
            }
        },
        {
            "$sort": {
                "positive_spending": -1,
                "net_recorded_amount": -1,
                "_id": 1,
            }
        },
        {"$limit": limit},
        {
            "$project": {
                "_id": 0,
                "department": "$_id",
                "record_count": 1,
                "order_count": 1,
                "line_items": 1,
                "positive_spending": 1,
                "negative_amounts_total": 1,
                "net_recorded_amount": 1,
            }
        },
    ]

    rows = list(collection.aggregate(pipeline, allowDiskUse=True))

    for row in rows:
        for field in (
            "positive_spending",
            "negative_amounts_total",
            "net_recorded_amount",
        ):
            row[field] = _insight_decimal(row.get(field))

        for field in ("record_count", "order_count", "line_items"):
            row[field] = int(row.get(field, 0))

    return rows


def _quarterly_insight_trend(rows: list[dict]) -> list[dict]:
    """Add sequential quarterly amount and percentage changes.

    Percentage changes are relative to the absolute preceding net amount.
    The percentage is omitted when the preceding amount is zero.
    """

    result = []
    previous = None

    for source in rows:
        row = dict(source)
        current = _insight_decimal(row.get("total_spending"))

        row["total_spending"] = current

        if previous is None:
            row["change_amount"] = None
            row["change_pct"] = None
        else:
            change = current - previous
            row["change_amount"] = change
            row["change_pct"] = (
                round(
                    float(change / abs(previous) * Decimal("100")),
                    2,
                )
                if previous != 0
                else None
            )

        result.append(row)
        previous = current

    return result


def _procurement_insights(collection: Collection) -> dict:
    """Build a deterministic procurement insights report."""

    financial = _financial_quality_summary(collection)

    supplier = _supplier_insights(
        collection,
        limit=10,
    )

    departments = _department_insights(
        collection,
        limit=5,
    )

    categories = _top_categories(
        collection,
        5,
        sort_by="total_spending",
    )

    for row in categories:
        row["total_spending"] = _insight_decimal(
            row.get("total_spending")
        )

    quarterly = _quarterly_insight_trend(
        _quarterly_spending(collection)
    )

    highest_quarter = max(
        quarterly,
        key=lambda row: row["total_spending"],
        default=None,
    )

    changed_quarters = [
        row for row in quarterly
        if row.get("change_amount") is not None
    ]

    largest_increase = max(
        changed_quarters,
        key=lambda row: row["change_amount"],
        default=None,
    )

    largest_decrease = min(
        changed_quarters,
        key=lambda row: row["change_amount"],
        default=None,
    )

    supplier_records = supplier["valid_supplier_records"]

    return {
        "summary": {
            "total_records": financial["total_records"],
            "total_orders": _order_count(collection, {}),
            "total_line_items": _line_item_count(collection, {}),
            "positive_spending": financial["positive_spending"],
            "negative_amounts_total": financial["negative_amounts_total"],
            "net_recorded_amount": financial["net_recorded_amount"],
            "earliest_creation_date": financial["earliest_creation_date"],
            "latest_creation_date": financial["latest_creation_date"],
        },
        "supplier_analysis": {
            "supplier_count": supplier["supplier_count"],
            "valid_supplier_records": supplier_records,
            "records_excluded_from_supplier_analysis": max(
                financial["total_records"] - supplier_records,
                0,
            ),
            "positive_spending": supplier["positive_spending"],
            "negative_amounts_total": supplier["negative_amounts_total"],
            "net_recorded_amount": supplier["net_recorded_amount"],
            "top_10_positive_spending_share_pct": (
                supplier["top_10_positive_spending_share_pct"]
            ),
            "top_suppliers": supplier["top_suppliers"],
        },
        "top_departments": departments,
        "top_categories": categories,
        "quarterly_trend": quarterly,
        "highlights": {
            "highest_net_recorded_quarter": highest_quarter,
            "largest_quarterly_increase": largest_increase,
            "largest_quarterly_decrease": largest_decrease,
        },
        "data_quality": {
            "priced_records": financial["priced_records"],
            "missing_amount_records": financial["missing_amount_records"],
            "positive_records": financial["positive_records"],
            "negative_records": financial["negative_records"],
            "zero_records": financial["zero_records"],
        },
        "methodology": {
            "date_field": DATE_FIELD,
            "order_identity_fields": list(ORDER_IDENTITY_FIELDS),
            "supplier_identity_field": SUPPLIER_CODE_FIELD,
            "supplier_ranking_metric": "positive_recorded_amount",
            "department_ranking_metric": "positive_recorded_amount",
            "category_ranking_metric": "net_recorded_amount",
            "quarterly_metric": "net_recorded_amount",
            "supplier_share_denominator": (
                "Positive recorded amounts of suppliers with valid codes "
                "and non-empty text names."
            ),
            "missing_amount_policy": (
                "Excluded from financial sums and counted separately."
            ),
            "negative_amount_policy": (
                "Reported separately and included in net recorded amount. "
                "No business meaning is inferred."
            ),
        },
    }



def _build_explainability(
    question: str,
    intent: str,
    planner_source: str,
    plan: dict,
    data: dict,
    context: Optional[ExplorerContext],
    context_source: str,
    plan_origin: str,
) -> dict:
    """Build a verifiable explanation from the effective plan and query result."""
    date_intents = {
        "orders_by_date", "top_line_items", "quarter_details",
        "highest_spending_quarter", "procurement_insights",
    }
    amount_intents = {
        "overview", "procurement_insights", "highest_spending_quarter",
        "quarter_details", "top_categories", "category_details",
    }
    category_intents = {"top_categories", "category_details"}
    identity_intents = {
        "overview", "orders_by_date", "highest_spending_quarter",
        "quarter_details", "top_categories", "top_line_items",
        "category_details", "procurement_insights",
    }

    def add_evidence(metric, value, unit, source_path, **details):
        if value is None:
            return
        item = {
            "metric": metric,
            "value": _json_safe(value),
            "unit": unit,
            "source_path": source_path,
        }
        if details:
            item["details"] = _json_safe(details)
        evidence.append(item)

    date_filtered_intents = {"orders_by_date", "top_line_items"}
    start_date = (
        data.get("start_date", plan.get("start_date"))
        if intent in date_filtered_intents else None
    )
    end_date = (
        data.get("end_date", plan.get("end_date"))
        if intent in date_filtered_intents else None
    )

    date_range = None
    if intent in date_filtered_intents and (
        start_date is not None or end_date is not None
    ):
        date_range = {
            "start": _json_safe(start_date),
            "end": _json_safe(end_date),
            "field": DATE_FIELD,
            "end_inclusive": True,
        }

    selected_context = (
        context.model_dump(exclude_none=True) if context is not None else None
    )

    date_scope = None
    if date_range is not None:
        date_scope = {"type": "date_range_filter", **date_range}
    elif intent == "quarter_details":
        selected_quarter = data.get("selected_quarter") or {}
        date_scope = {
            "type": "selected_calendar_quarter",
            "year": selected_quarter.get("year"),
            "quarter": selected_quarter.get("quarter"),
            "field": DATE_FIELD,
        }
    elif intent == "highest_spending_quarter":
        date_scope = {
            "type": "all_available_calendar_quarters",
            "field": DATE_FIELD,
            "quarters_compared": len(data.get("quarters", [])),
        }
    elif intent == "procurement_insights":
        summary = data.get("summary", {})
        date_scope = {
            "type": "all_available_creation_dates",
            "field": DATE_FIELD,
            "earliest": summary.get("earliest_creation_date"),
            "latest": summary.get("latest_creation_date"),
        }
    elif intent in date_intents:
        date_scope = {
            "type": "all_available_creation_dates",
            "field": DATE_FIELD,
        }

    applied_filters = {}
    if date_range is not None:
        applied_filters["date_range"] = date_range
    if intent == "category_details":
        applied_filters["category"] = (
            selected_context.get("category")
            if selected_context and selected_context.get("type") == "category"
            else plan.get("category")
        )
    if intent == "top_categories":
        applied_filters["sort_by"] = data.get(
            "sort_by", plan.get("sort_by", "line_items")
        )
    if selected_context is not None:
        applied_filters["selected_context"] = selected_context

    evidence = []
    recommendations = []
    limitations = []

    method_codes = {
        "overview": "dataset_overview",
        "procurement_insights": "multi_dimension_procurement_report",
        "orders_by_date": "date_filtered_distinct_identity_count",
        "highest_spending_quarter": "quarterly_spending_comparison",
        "quarter_details": "selected_quarter_aggregation",
        "top_categories": "category_grouping_and_ranking",
        "top_line_items": "normalized_item_name_record_ranking",
        "category_details": "selected_category_aggregation",
    }
    primary_metrics = {
        "overview": "total_recorded_spending_and_dataset_counts",
        "procurement_insights": "financial_quality_and_procurement_patterns",
        "orders_by_date": "distinct_procurement_identity_count",
        "highest_spending_quarter": "total_recorded_spending",
        "quarter_details": "quarterly_spending_or_activity",
        "top_categories": data.get("sort_by", "line_items"),
        "top_line_items": "line_item_record_count",
        "category_details": "category_line_items_and_recorded_spending",
    }

    if intent == "overview":
        add_evidence("procurement_records", data.get("total_records"),
                     "records", "total_records")
        add_evidence("line_items", data.get("total_line_items"),
                     "line_items", "total_line_items")
        add_evidence("distinct_procurement_identities", data.get("total_orders"),
                     "identities", "total_orders")
        add_evidence("total_recorded_spending", data.get("total_spending"),
                     "currency_amount", "total_spending")

    elif intent == "orders_by_date":
        add_evidence("procurement_records", data.get("record_count"),
                     "records", "record_count")
        add_evidence("distinct_procurement_identities", data.get("order_count"),
                     "identities", "order_count")
        add_evidence("line_items", data.get("line_item_count"),
                     "line_items", "line_item_count")

    elif intent in {"highest_spending_quarter", "quarter_details"}:
        quarter = (
            data.get("highest_spending_quarter")
            if intent == "highest_spending_quarter"
            else data.get("selected_quarter")
        )
        if quarter:
            label = f"Q{quarter['quarter']} {quarter['year']}"
            add_evidence("quarter", label, "quarter", "quarter")
            add_evidence("total_recorded_spending", quarter.get("total_spending"),
                         "currency_amount", "quarter.total_spending")
            add_evidence("distinct_procurement_identities", quarter.get("order_count"),
                         "identities", "quarter.order_count")
            add_evidence("line_items", quarter.get("line_items"),
                         "line_items", "quarter.line_items")
        if intent == "highest_spending_quarter":
            add_evidence("quarters_compared", len(data.get("quarters", [])),
                         "quarters", "quarters")

    elif intent == "top_categories":
        rows = data.get("top_categories", [])
        add_evidence("categories_returned", len(rows), "categories",
                     "top_categories")
        for rank, row in enumerate(rows, start=1):
            add_evidence(
                "ranked_category",
                row.get("category"),
                "category",
                f"top_categories[{rank - 1}]",
                rank=rank,
                line_items=row.get("line_items"),
                order_count=row.get("order_count"),
                total_spending=row.get("total_spending"),
            )

    elif intent == "category_details":
        row = data.get("selected_category") or {}
        add_evidence("category", row.get("category"), "category",
                     "selected_category.category")
        add_evidence("line_items", row.get("line_items"), "line_items",
                     "selected_category.line_items")
        add_evidence("distinct_procurement_identities", row.get("order_count"),
                     "identities", "selected_category.order_count")
        add_evidence("total_recorded_spending", row.get("total_spending"),
                     "currency_amount", "selected_category.total_spending")

    elif intent == "top_line_items":
        rows = data.get("top_line_items", [])
        add_evidence("items_returned", len(rows), "items", "top_line_items")
        for rank, row in enumerate(rows, start=1):
            add_evidence(
                "ranked_line_item",
                row.get("item_name"),
                "item",
                f"top_line_items[{rank - 1}]",
                rank=rank,
                line_item_record_count=row.get("line_item_count"),
                order_count=row.get("order_count"),
            )

    elif intent == "procurement_insights":
        summary = data.get("summary", {})
        quality = data.get("data_quality", {})
        suppliers = data.get("supplier_analysis", {})
        highlights = data.get("highlights", {})

        for key, metric, unit in (
            ("total_records", "procurement_records", "records"),
            ("total_orders", "distinct_procurement_identities", "identities"),
            ("total_line_items", "line_items", "line_items"),
            ("positive_spending", "positive_recorded_amounts", "currency_amount"),
            ("negative_amounts_total", "negative_recorded_amounts", "currency_amount"),
            ("net_recorded_amount", "net_recorded_amount", "currency_amount"),
        ):
            add_evidence(metric, summary.get(key), unit, f"summary.{key}")

        for key, metric in (
            ("priced_records", "priced_records"),
            ("missing_amount_records", "missing_amount_records"),
            ("positive_records", "positive_records"),
            ("negative_records", "negative_records"),
            ("zero_records", "zero_amount_records"),
        ):
            add_evidence(metric, quality.get(key), "records",
                         f"data_quality.{key}")

        add_evidence(
            "supplier_count", suppliers.get("supplier_count"),
            "suppliers", "supplier_analysis.supplier_count"
        )
        concentration = suppliers.get("top_10_positive_spending_share_pct")
        add_evidence(
            "top_10_supplier_positive_spending_share",
            concentration, "percent",
            "supplier_analysis.top_10_positive_spending_share_pct",
            denominator="eligible suppliers' positive recorded spending",
        )

        for key, metric in (
            ("highest_net_recorded_quarter", "highest_net_recorded_quarter"),
            ("largest_quarterly_increase", "largest_quarterly_increase"),
            ("largest_quarterly_decrease", "largest_quarterly_decrease"),
        ):
            row = highlights.get(key)
            if row:
                add_evidence(metric, {
                    "year": row.get("year"),
                    "quarter": row.get("quarter"),
                    "total_spending": row.get("total_spending"),
                    "change_amount": row.get("change_amount"),
                    "change_pct": row.get("change_pct"),
                }, "quarterly_result", f"highlights.{key}")

        missing_count = quality.get("missing_amount_records", 0) or 0
        negative_count = quality.get("negative_records", 0) or 0

        if missing_count > 0:
            recommendations.append({
                "code": "review_records_with_missing_amounts",
                "evidence_metrics": ["missing_amount_records"],
            })
        if negative_count > 0:
            recommendations.append({
                "code": "review_negative_amount_records_in_business_context",
                "evidence_metrics": ["negative_records", "negative_recorded_amounts"],
            })
        if concentration is not None:
            recommendations.append({
                "code": "interpret_supplier_concentration_with_market_context",
                "evidence_metrics": ["top_10_supplier_positive_spending_share"],
            })

        limitations.extend([
            "negative_amounts_do_not_establish_misconduct_or_error",
            "supplier_concentration_is_descriptive_not_a_risk_finding",
            "no_external_price_benchmark_or_savings_estimate_used",
        ])

    if intent in date_intents:
        limitations.extend([
            "creation_date_is_the_time_dimension",
            "purchase_date_is_not_used_due_to_known_data_quality_issues",
        ])

    if intent == "top_line_items":
        limitations.append("line_item_record_count_is_not_physical_quantity")

    if intent in {"overview", "top_categories", "category_details",
                  "highest_spending_quarter", "quarter_details"}:
        limitations.append("recorded_spending_is_not_a_savings_estimate")

    if not evidence or (
        intent == "highest_spending_quarter"
        and not data.get("highest_spending_quarter")
    ) or (
        intent == "top_categories"
        and not data.get("top_categories")
    ) or (
        intent == "top_line_items"
        and not data.get("top_line_items")
    ):
        limitations.append("no_matching_result_rows")

    analysis_plan = {
        "effective_intent": intent,
        "planner_source": planner_source,
        "plan_origin": plan_origin,
        "date_range": date_range,
        "date_scope": date_scope,
        "applied_filters": applied_filters,
    }
    if intent == "top_categories":
        analysis_plan["sort_by"] = data.get("sort_by", "line_items")
        analysis_plan["limit"] = 10
    elif intent == "top_line_items":
        analysis_plan["limit"] = 10
        analysis_plan["ranking_metric"] = "line_item_record_count"
    elif intent == "procurement_insights":
        analysis_plan["limits"] = {
            "top_suppliers": 10,
            "top_departments": 5,
            "top_categories": 5,
        }

    provenance = {
        "source_type": "mongodb_collection",
        "database": DATABASE_NAME,
        "collection": COLLECTION_NAME,
        "date_field": DATE_FIELD if intent in date_intents else None,
        "amount_field": AMOUNT_FIELD if intent in amount_intents else None,
        "order_identity_fields": (
            list(ORDER_IDENTITY_FIELDS) if intent in identity_intents else []
        ),
        "category_field_priority": (
            list(CATEGORY_FIELDS) if intent in category_intents else []
        ),
        "item_name_field": ITEM_NAME_FIELD if intent == "top_line_items" else None,
    }

    return {
        "version": "1.0",
        "question_interpretation": {
            "question": question,
            "effective_intent": intent,
            "context_applied": context is not None,
            "context_source": context_source,
        },
        "analysis_plan": analysis_plan,
        "data_provenance": provenance,
        "evidence": evidence,
        "result_explanation": {
            "method_code": method_codes.get(intent, "deterministic_analytics"),
            "primary_metric": primary_metrics.get(intent, "returned_analytics"),
            "order_identity_fields": (
                list(ORDER_IDENTITY_FIELDS) if intent in identity_intents else []
            ),
        },
        "recommendations": recommendations,
        "limitations": list(dict.fromkeys(limitations)),
    }


@app.get("/")
def root():
    return {
        "name": "RUSHD AI",
        "description": "Government Procurement Intelligence API",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health(collection: Collection = Depends(get_collection)):
    return {
        "status": "ok",
        "database": DATABASE_NAME,
        "collection": COLLECTION_NAME,
        "records": collection.count_documents({}),
    }


@app.get("/api/overview")
def overview(collection: Collection = Depends(get_collection)):
    total_records = collection.count_documents({})
    return {
        "total_records": total_records,
        "total_line_items": _line_item_count(collection, {}),
        "total_orders": _order_count(collection, {}),
        "total_spending": _spending_total(collection, {}),
        "date_field": DATE_FIELD,
        "order_identity_fields": list(ORDER_IDENTITY_FIELDS),
        "amount_field": AMOUNT_FIELD,
        "date_note": (
            "Time-based analytics use Creation_Date_BSON. "
            "Purchase_Date_BSON has known data-quality anomalies."
        ),
    }


@app.get("/api/analytics/orders")
def orders_by_date(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    collection: Collection = Depends(get_collection),
):
    filters = _date_filter(start_date, end_date)
    return {
        "start_date": start_date,
        "end_date": end_date,
        "date_field": DATE_FIELD,
        "order_identity_fields": list(ORDER_IDENTITY_FIELDS),
        "record_count": collection.count_documents(filters),
        "order_count": _order_count(collection, filters),
        "line_item_count": _line_item_count(collection, filters),
    }


@app.get("/api/analytics/spending-by-quarter")
def spending_by_quarter(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    collection: Collection = Depends(get_collection),
):
    filters = _date_filter(start_date, end_date)

    rows = _quarterly_spending(collection, filters)

    highest = max(
        rows,
        key=lambda row: row["total_spending"],
        default=None,
    )

    return {
        "start_date": start_date,
        "end_date": end_date,
        "date_field": DATE_FIELD,
        "order_identity_fields": list(ORDER_IDENTITY_FIELDS),
        "quarters": _json_safe(rows),
        "highest_spending_quarter": _json_safe(highest),
    }


@app.get("/api/analytics/top-categories")
def top_categories(
    limit: int = Query(default=10, ge=1, le=50),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    collection: Collection = Depends(get_collection),
):
    filters = _date_filter(start_date, end_date)

    return {
        "start_date": start_date,
        "end_date": end_date,
        "date_field": DATE_FIELD,
        "category_source_priority": list(CATEGORY_FIELDS),
        "order_identity_fields": list(ORDER_IDENTITY_FIELDS),
        "metric": "line_items and distinct procurement identities",
        "categories": _json_safe(
            _top_categories(collection, limit, filters=filters)
        ),
    }


@app.get("/api/analytics/top-line-items")
def top_line_items(
    limit: int = Query(default=10, ge=1, le=50),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    collection: Collection = Depends(get_collection),
):
    filters = _date_filter(start_date, end_date)

    return {
        "start_date": start_date,
        "end_date": end_date,
        "date_field": DATE_FIELD,
        "item_name_field": ITEM_NAME_FIELD,
        "order_identity_fields": list(ORDER_IDENTITY_FIELDS),
        "metric": (
            "procurement line-item record count, not physical quantity; "
            "distinct procurement identity count is provided separately"
        ),
        "top_line_items": _json_safe(
            _top_line_items(collection, limit, filters=filters)
        ),
    }


@app.post("/api/ask")
def ask(request: AskRequest, collection: Collection = Depends(get_collection)):
    # Read the retained conversation before classifying a possible follow-up.
    previous_messages = (
        conversation_store.get_messages(request.conversation_id)
        if request.conversation_id is not None
        else []
    )

    # Existing analytical context remains independent from message history.
    previous_context, _ = conversation_store.peek(request.conversation_id)

    plan, planner_source = plan_question(request.question)
    plan_origin = "planner"

    # A year-only follow-up can inherit only the immediately preceding
    # successful orders-by-date question.
    if plan.get("intent") == "unknown":
        follow_up_plan = _resolve_date_follow_up_plan(
            request.question,
            previous_messages,
        )

        if follow_up_plan is not None:
            plan = follow_up_plan
            planner_source = "rules"
            plan_origin = "date_follow_up_rules"

    intent = plan["intent"]

    references_context = _references_selected_context(request.question)

    # A dashboard selection takes priority over previously remembered context.
    context = request.context
    context_from_memory = False

    # Restore memory only when the new question clearly refers to it.
    if (
        context is None
        and previous_context is not None
        and references_context
    ):
        context = ExplorerContext.model_validate(previous_context)
        context_from_memory = True

    use_context = (
        context is not None
        and (
            (
                request.context is not None
                and (
                    intent == "unknown"
                    or references_context
                )
            )
            or (
                context_from_memory
                and references_context
            )
        )
    )

    next_context = None
    clear_context = False

    context_source = (
        "dashboard_selection" if request.context is not None
        else "conversation_memory" if context_from_memory
        else "none"
    )

    if use_context:
        plan_origin = "context_override"
        next_context = context.model_dump(exclude_none=True)

        if context.type == "quarter":
            rows = _quarterly_spending(collection)

            selected = next(
                (
                    row for row in rows
                    if int(row["year"]) == context.year
                    and int(row["quarter"]) == context.quarter
                ),
                None,
            )

            if selected is None:
                raise HTTPException(
                    status_code=404,
                    detail="The selected quarter was not found in the dataset.",
                )

            spending = selected.get("total_spending") or 0

            if isinstance(spending, Decimal128):
                spending = spending.to_decimal()

            spending = float(spending)

            selected = {
                **selected,
                "total_spending": spending,
            }

            data = {"selected_quarter": selected}
            intent = "quarter_details"

            quarter_label = (
                f"Q{int(selected['quarter'])} {selected['year']}"
            )

            order_count = int(selected["order_count"])
            line_items = int(selected["line_items"])

            answer_mode = _quarter_answer_mode(request.question)

            if answer_mode == "spending":
                answer = (
                    f"The recorded spending in {quarter_label} was "
                    f"{spending:,.2f}."
                )

            elif answer_mode == "orders":
                answer = (
                    f"There were {order_count:,} distinct procurement identities and "
                    f"{line_items:,} line items in {quarter_label}."
                )

            elif answer_mode == "line_items":
                answer = (
                    f"There were {line_items:,} line items in "
                    f"{quarter_label}."
                )

            else:
                answer = (
                    f"The selected quarter is {quarter_label}, with "
                    f"recorded spending of {spending:,.2f}, across "
                    f"{order_count:,} distinct procurement identities and "
                    f"{line_items:,} line items."
                )

        else:
            rows = _top_categories(
                collection,
                1,
                selected_category=context.category,
            )

            if not rows:
                raise HTTPException(
                    status_code=404,
                    detail="The selected category was not found in the dataset.",
                )

            selected = rows[0]

            spending = selected.get("total_spending") or 0

            if isinstance(spending, Decimal128):
                spending = spending.to_decimal()

            spending = float(spending)

            selected = {
                **selected,
                "total_spending": spending,
            }

            data = {"selected_category": selected}
            intent = "category_details"

            answer = (
                f"The selected category '{selected['category']}' has "
                f"{int(selected['line_items']):,} line items across "
                f"{int(selected['order_count']):,} distinct procurement identities, "
                f"with recorded spending of {spending:,.2f}."
            )

    elif intent == "procurement_insights":
        data = _procurement_insights(collection)
        total_records = data["summary"]["total_records"]

        answer = (
            "A deterministic procurement insights report was calculated "
            f"from {total_records:,} source records. "
            "The report separates positive amounts, negative amounts, "
            "and missing financial values."
        )

        clear_context = True

    elif intent == "overview":
        data = {
            "total_records": collection.count_documents({}),
            "total_line_items": _line_item_count(collection, {}),
            "total_orders": _order_count(collection, {}),
            "total_spending": _spending_total(collection, {}),
        }

        answer = (
            f"The dataset contains {data['total_records']:,} procurement records, "
            f"including {data['total_line_items']:,} procurement line items, "
            f"{data['total_orders']:,} distinct procurement identities, and "
            f"total recorded spending of {data['total_spending']:,.2f}."
        )

        clear_context = True

    elif intent == "orders_by_date":
        start = (
            date.fromisoformat(plan["start_date"])
            if plan.get("start_date") else None
        )

        end = (
            date.fromisoformat(plan["end_date"])
            if plan.get("end_date") else None
        )

        filters = _date_filter(start, end)
        count = _order_count(collection, filters)

        period = (
            f" from {start.isoformat()} through {end.isoformat()}"
            if start and end else ""
        )

        data = {
            "start_date": start,
            "end_date": end,
            "record_count": collection.count_documents(filters),
            "order_count": count,
            "line_item_count": _line_item_count(collection, filters),
        }

        answer = (
            f"There are {count:,} distinct procurement identities{period}, "
            f"across {data['record_count']:,} procurement records including "
            f"{data['line_item_count']:,} line items."
        )

        clear_context = True

    elif intent == "highest_spending_quarter":
        rows = _quarterly_spending(collection)

        highest = max(
            rows,
            key=lambda row: row["total_spending"],
            default=None,
        )

        data = {
            "highest_spending_quarter": highest,
            "quarters": rows,
        }

        if highest:
            answer = (
                f"The highest-spending quarter is Q{int(highest['quarter'])} "
                f"{highest['year']}, with recorded spending of "
                f"{highest['total_spending']:,.2f}."
            )

            # Remember the highest quarter as the active conversation context.
            next_context = {
                "type": "quarter",
                "year": int(highest["year"]),
                "quarter": int(highest["quarter"]),
            }

        else:
            answer = "No dated spending records were found."
            clear_context = True

    elif intent == "top_categories":
        sort_by = plan.get("sort_by", "line_items")
        if sort_by not in ("total_spending", "line_items"):
            sort_by = "line_items"

        rows = _top_categories(
            collection,
            10,
            sort_by=sort_by,
        )

        data = {
            "top_categories": rows,
            "sort_by": sort_by,
        }

        if sort_by == "total_spending":
            answer = (
                "The top categories are ranked by total procurement "
                "spending. See the returned data for category totals."
            )
        else:
            answer = (
                "The top categories are ranked by procurement line-item "
                "count. See the returned data for category totals and spending."
            )

        # A ranked list does not identify one unambiguous active category.
        clear_context = True

    elif intent == "top_line_items":
        start = (
            date.fromisoformat(plan["start_date"])
            if plan.get("start_date") else None
        )

        end = (
            date.fromisoformat(plan["end_date"])
            if plan.get("end_date") else None
        )

        filters = _date_filter(start, end)
        rows = _top_line_items(collection, 10, filters=filters)

        data = {
            "top_line_items": rows,
            "start_date": start,
            "end_date": end,
            "metric": "line_item_record_count",
        }

        if rows:
            answer = (
                "The most frequently appearing procurement line items "
                "are ranked by line-item record count, not physical "
                "purchase quantity. Distinct procurement identity counts are "
                "provided for context."
            )
        else:
            answer = "No matching procurement item names were found."

        # A ranked item list does not select one unique item context.
        clear_context = True

    elif intent == "category_details":
        category_name = plan.get("category")

        if not category_name:
            raise HTTPException(
                status_code=422,
                detail="A category name is required for category details.",
            )

        rows = _top_categories(
            collection,
            1,
            selected_category=category_name,
        )

        if not rows:
            raise HTTPException(
                status_code=404,
                detail="The requested category was not found in the dataset.",
            )

        selected = rows[0]

        spending = selected.get("total_spending") or 0

        if isinstance(spending, Decimal128):
            spending = spending.to_decimal()

        spending = float(spending)

        selected = {
            **selected,
            "total_spending": spending,
        }

        data = {"selected_category": selected}

        next_context = {
            "type": "category",
            "category": selected["category"],
        }

        answer = (
            f"The selected category '{selected['category']}' has "
            f"{int(selected['line_items']):,} line items across "
            f"{int(selected['order_count']):,} distinct procurement identities, "
            f"with recorded spending of {spending:,.2f}."
        )

    else:
        raise HTTPException(
            status_code=422,
            detail=(
                "I could not classify the question. Ask about order counts "
                "by date, the highest-spending quarter, top categories, "
                "a procurement overview, or procurement insights."
            ),
        )

    explainability = _build_explainability(
        question=request.question,
        intent=intent,
        planner_source=planner_source,
        plan=plan,
        data=data,
        context=context if use_context else None,
        context_source=context_source if use_context else "none",
        plan_origin=plan_origin,
    )

    # Create/update the session only after the answer and explanation succeed.
    conversation_id, turn_count, conversation_reset = (
        conversation_store.record_exchange(
            conversation_id=request.conversation_id,
            question=request.question,
            answer=answer,
            intent=intent,
            active_context=next_context,
            clear_context=clear_context,
            explainability=explainability,
        )
    )

    messages = conversation_store.get_messages(conversation_id)

    return {
        "question": request.question,
        "intent": intent,
        "planner": planner_source,
        "answer": answer,
        "data": _json_safe(data),
        "explainability": _json_safe(explainability),
        "time_dimension": DATE_FIELD,
        "conversation_id": conversation_id,
        "conversation_reset": conversation_reset,
        "turn_count": turn_count,
        "messages": messages,
    }


@app.get("/api/conversations/{conversation_id}")
def get_conversation_history(conversation_id: UUID):
    """Return retained messages for a conversation."""
    return {
        "conversation_id": str(conversation_id),
        "messages": conversation_store.get_messages(conversation_id),
    }
