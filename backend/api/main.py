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
ITEM_NAME_FIELD = "Item Name"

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
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173", "http://127.0.0.1:4173"],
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


def _order_count(collection: Collection, filters: dict) -> int:
    pipeline = [
        {"$match": {ORDER_FIELD: {"$type": "string"}, **filters}},
        {"$group": {"_id": f"${ORDER_FIELD}"}},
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
                }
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
                    "order": f"${ORDER_FIELD}",
                },
                "order_spending": {"$sum": f"${AMOUNT_FIELD}"},
                "line_items": {"$sum": 1},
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
) -> list[dict]:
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
        *([{"$match": filters}] if filters else []),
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
                "orders": {"$addToSet": f"${ORDER_FIELD}"},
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
        {"$sort": {"line_items": -1}},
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
                "orders": {"$addToSet": f"${ORDER_FIELD}"},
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
        {
            "$match": {
                ITEM_NAME_FIELD: {"$type": "string"},
            }
        },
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
        "total_orders": _order_count(collection, {}),
        "total_spending": _spending_total(collection, {}),
        "date_field": DATE_FIELD,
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
        "order_count": _order_count(collection, filters),
        "line_item_count": collection.count_documents(filters),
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
        "metric": "line_items and distinct purchase orders",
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
        "metric": (
            "procurement line-item record count, not physical quantity; "
            "distinct purchase order count is provided separately"
        ),
        "top_line_items": _json_safe(
            _top_line_items(collection, limit, filters=filters)
        ),
    }


@app.post("/api/ask")
def ask(request: AskRequest, collection: Collection = Depends(get_collection)):
    # Open an existing conversation or create a new one.
    conversation_id, previous_context, conversation_reset = (
        conversation_store.open(request.conversation_id)
    )

    plan, planner_source = plan_question(request.question)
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

    if use_context:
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
                    f"There were {order_count:,} purchase orders and "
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
                    f"{order_count:,} purchase orders and "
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
                f"{int(selected['order_count']):,} distinct purchase orders, "
                f"with recorded spending of {spending:,.2f}."
            )

    elif intent == "overview":
        data = {
            "total_records": collection.count_documents({}),
            "total_orders": _order_count(collection, {}),
            "total_spending": _spending_total(collection, {}),
        }

        answer = (
            f"The dataset contains {data['total_records']:,} line items, "
            f"{data['total_orders']:,} distinct purchase orders, and "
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
            "order_count": count,
            "line_item_count": collection.count_documents(filters),
        }

        answer = f"There are {count:,} distinct purchase orders{period}."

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
        rows = _top_categories(collection, 10)

        data = {"top_categories": rows}

        answer = (
            "The top categories are ranked by procurement line-item count. "
            "See the returned data for category totals and spending."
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
                "purchase quantity. Distinct purchase order counts are "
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
            f"{int(selected['order_count']):,} distinct purchase orders, "
            f"with recorded spending of {spending:,.2f}."
        )

    else:
        raise HTTPException(
            status_code=422,
            detail=(
                "I could not classify the question. Ask about order counts "
                "by date, the highest-spending quarter, top categories, "
                "or a procurement overview."
            ),
        )

    # Save only successful exchanges.
    turn_count = conversation_store.record(
        conversation_id=conversation_id,
        question=request.question,
        answer=answer,
        intent=intent,
        active_context=next_context,
        clear_context=clear_context,
    )

    messages = conversation_store.get_messages(conversation_id)

    return {
        "question": request.question,
        "intent": intent,
        "planner": planner_source,
        "answer": answer,
        "data": _json_safe(data),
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
