from datetime import datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from backend.api import main
from backend.api.conversation_memory import ConversationStore


class FakeCollection:
    def __init__(self):
        self.last_count_filter = None

    def count_documents(self, filters):
        self.last_count_filter = filters
        if filters:
            return 456
        return 346018

    def aggregate(self, *args, **kwargs):
        raise AssertionError("Unexpected database aggregation in this test.")


@pytest.fixture
def api_client():
    collection = FakeCollection()
    main.app.dependency_overrides[main.get_collection] = lambda: collection

    with TestClient(main.app) as client:
        yield client, collection

    main.app.dependency_overrides.clear()


def test_root_endpoint(api_client):
    client, _ = api_client

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "RUSHD AI"
    assert response.json()["docs"] == "/docs"


def test_health_endpoint(api_client):
    client, _ = api_client

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["records"] == 346018


class CapturingAggregateCollection:
    def __init__(self, result=None):
        self.pipeline = None
        self.options = None
        self.result = result or []

    def aggregate(self, pipeline, **kwargs):
        self.pipeline = pipeline
        self.options = kwargs
        return self.result


def expected_order_identity_expression():
    return {
        "purchase_order_number": "$Purchase Order Number",
        "supplier_code": "$Supplier Code",
        "department_name": "$Department Name",
    }


def test_order_count_uses_composite_identity_and_keeps_nan_supplier_domain():
    collection = CapturingAggregateCollection(
        [{"total_orders": 204157}]
    )
    filters = {
        "Creation_Date_BSON": {
            "$gte": datetime(2012, 1, 1),
        }
    }

    count = main._order_count(collection, filters)

    assert count == 204157
    assert collection.options == {"allowDiskUse": True}
    assert collection.pipeline[0]["$match"] == {
        **filters,
        "Purchase Order Number": {"$type": "string"},
        "Supplier Code": {"$type": "number"},
        "Department Name": {"$type": "string"},
    }
    assert collection.pipeline[1] == {
        "$group": {"_id": expected_order_identity_expression()}
    }
    assert collection.pipeline[2] == {"$count": "total_orders"}


def test_line_item_count_uses_any_available_detail_and_respects_filters():
    collection = FakeCollection()
    filters = {
        "Creation_Date_BSON": {
            "$gte": datetime(2012, 1, 1),
        }
    }

    count = main._line_item_count(collection, filters)

    assert count == 456
    assert collection.last_count_filter == {
        **filters,
        "$expr": main._line_item_detail_expression(),
    }


def test_quarterly_spending_groups_by_composite_identity():
    collection = CapturingAggregateCollection()

    main._quarterly_spending(collection)

    match = collection.pipeline[0]["$match"]
    assert match["Purchase Order Number"] == {"$type": "string"}
    assert match["Supplier Code"] == {"$type": "number"}
    assert match["Department Name"] == {"$type": "string"}

    group = collection.pipeline[1]["$group"]
    assert group["_id"]["order"] == expected_order_identity_expression()
    assert group["line_items"] == {
        "$sum": {
            "$cond": [main._line_item_detail_expression(), 1, 0]
        }
    }


def test_top_categories_counts_composite_identities():
    collection = CapturingAggregateCollection()

    main._top_categories(collection, limit=5)

    match = collection.pipeline[0]["$match"]
    assert match["Purchase Order Number"] == {"$type": "string"}
    assert match["Supplier Code"] == {"$type": "number"}
    assert match["Department Name"] == {"$type": "string"}

    group = collection.pipeline[3]["$group"]
    assert group["orders"] == {
        "$addToSet": expected_order_identity_expression()
    }


@pytest.mark.parametrize(
    ("sort_by", "expected_sort"),
    [
        (
            "line_items",
            {
                "line_items": -1,
                "total_spending": -1,
                "category": 1,
            },
        ),
        (
            "total_spending",
            {
                "total_spending": -1,
                "line_items": -1,
                "category": 1,
            },
        ),
    ],
)
def test_top_categories_uses_requested_sort_metric(sort_by, expected_sort):
    collection = CapturingAggregateCollection()

    main._top_categories(
        collection,
        limit=5,
        sort_by=sort_by,
    )

    assert collection.pipeline[5]["$sort"] == expected_sort


def test_overview_endpoint(api_client, monkeypatch):
    client, _ = api_client
    monkeypatch.setattr(main, "_order_count", lambda collection, filters: 204157)
    monkeypatch.setattr(main, "_spending_total", lambda collection, filters: 151243580498.20)
    monkeypatch.setattr(
        main,
        "_line_item_count",
        lambda collection, filters=None: 345988,
    )

    response = client.get("/api/overview")

    assert response.status_code == 200
    data = response.json()
    assert data["total_records"] == 346018
    assert data["total_line_items"] == 345988
    assert data["total_orders"] == 204157
    assert data["total_spending"] == pytest.approx(151243580498.20)
    assert data["date_field"] == "Creation_Date_BSON"


def test_orders_endpoint_applies_inclusive_date_range(api_client, monkeypatch):
    client, collection = api_client
    monkeypatch.setattr(main, "_order_count", lambda collection, filters: 1234)
    monkeypatch.setattr(
        main,
        "_line_item_count",
        lambda collection, filters=None: 420,
    )

    response = client.get(
        "/api/analytics/orders",
        params={
            "start_date": "2012-01-01",
            "end_date": "2012-01-31",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["record_count"] == 456
    assert data["order_count"] == 1234
    assert data["line_item_count"] == 420
    assert data["start_date"] == "2012-01-01"
    assert data["end_date"] == "2012-01-31"

    assert collection.last_count_filter == {
        "Creation_Date_BSON": {
            "$gte": datetime(2012, 1, 1),
            "$lt": datetime(2012, 2, 1),
        }
    }


def test_orders_endpoint_rejects_reversed_date_range(api_client):
    client, _ = api_client

    response = client.get(
        "/api/analytics/orders",
        params={
            "start_date": "2015-12-31",
            "end_date": "2012-01-01",
        },
    )

    assert response.status_code == 422


def test_orders_endpoint_rejects_invalid_date(api_client):
    client, _ = api_client

    response = client.get(
        "/api/analytics/orders",
        params={"start_date": "not-a-date"},
    )

    assert response.status_code == 422


def test_quarterly_endpoint_returns_highest_quarter(api_client, monkeypatch):
    client, _ = api_client
    rows = [
        {
            "year": 2014,
            "quarter": 3,
            "total_spending": 1000.0,
            "order_count": 10,
            "line_items": 20,
        },
        {
            "year": 2015,
            "quarter": 2,
            "total_spending": 2500.0,
            "order_count": 15,
            "line_items": 30,
        },
    ]
    monkeypatch.setattr(main, "_quarterly_spending", lambda collection, filters=None: rows)

    response = client.get("/api/analytics/spending-by-quarter")

    assert response.status_code == 200
    data = response.json()
    assert len(data["quarters"]) == 2
    assert data["highest_spending_quarter"]["year"] == 2015
    assert data["highest_spending_quarter"]["quarter"] == 2


def test_top_categories_endpoint(api_client, monkeypatch):
    client, _ = api_client
    categories = [
        {
            "category": "Office supplies",
            "line_items": 120,
            "total_spending": 5000.0,
            "order_count": 40,
        }
    ]
    monkeypatch.setattr(
        main, "_top_categories", lambda collection, limit, selected_category=None, filters=None: categories[:limit]
    )

    response = client.get("/api/analytics/top-categories", params={"limit": 5})

    assert response.status_code == 200
    data = response.json()
    assert data["metric"] == "line_items and distinct procurement identities"
    assert data["categories"][0]["category"] == "Office supplies"


def test_top_categories_rejects_limit_above_maximum(api_client):
    client, _ = api_client

    response = client.get("/api/analytics/top-categories", params={"limit": 51})

    assert response.status_code == 422


def test_ask_top_categories_ranks_by_total_spending(api_client, monkeypatch):
    client, _ = api_client

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: (
            {
                "intent": "top_categories",
                "sort_by": "total_spending",
            },
            "test",
        ),
    )

    calls = {}

    def fake_top_categories(
        collection,
        limit,
        selected_category=None,
        filters=None,
        sort_by="line_items",
    ):
        calls["limit"] = limit
        calls["sort_by"] = sort_by
        return [
            {
                "category": "Public health administration",
                "line_items": 4204,
                "total_spending": 105943673912.85,
                "order_count": 2486,
            },
            {
                "category": "Gasoline or Petrol",
                "line_items": 12776,
                "total_spending": 179649790.26,
                "order_count": 1101,
            },
        ]

    monkeypatch.setattr(main, "_top_categories", fake_top_categories)

    response = client.post(
        "/api/ask",
        json={"question": "Top categories by total spending"},
    )

    assert response.status_code == 200
    payload = response.json()

    assert calls["limit"] == 10
    assert calls["sort_by"] == "total_spending"
    assert payload["data"]["sort_by"] == "total_spending"
    assert (
        payload["data"]["top_categories"][0]["category"]
        == "Public health administration"
    )
    assert "ranked by total procurement spending" in payload["answer"]


def test_ask_top_categories_keeps_line_item_default(api_client, monkeypatch):
    client, _ = api_client

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: (
            {"intent": "top_categories"},
            "test",
        ),
    )

    calls = {}

    def fake_top_categories(
        collection,
        limit,
        selected_category=None,
        filters=None,
        sort_by="line_items",
    ):
        calls["sort_by"] = sort_by
        return []

    monkeypatch.setattr(main, "_top_categories", fake_top_categories)

    response = client.post(
        "/api/ask",
        json={"question": "Show top procurement categories"},
    )

    assert response.status_code == 200
    payload = response.json()

    assert calls["sort_by"] == "line_items"
    assert payload["data"]["sort_by"] == "line_items"
    assert "ranked by procurement line-item count" in payload["answer"]


def test_ask_overview_returns_answer(api_client, monkeypatch):
    client, _ = api_client
    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: ({"intent": "overview"}, "test"),
    )
    monkeypatch.setattr(main, "_order_count", lambda collection, filters: 204157)
    monkeypatch.setattr(main, "_line_item_count", lambda collection, filters=None: 345988)
    monkeypatch.setattr(main, "_spending_total", lambda collection, filters: 12345.5)

    response = client.post(
        "/api/ask",
        json={"question": "Show procurement overview"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "overview"
    assert data["planner"] == "test"
    assert data["data"]["total_records"] == 346018
    assert data["data"]["total_line_items"] == 345988
    assert data["data"]["total_orders"] == 204157
    assert "346,018 procurement records" in data["answer"]
    assert "345,988 procurement line items" in data["answer"]
    assert "12,345.50" in data["answer"]


def test_ask_explainability_is_returned_and_restored(api_client, monkeypatch):
    client, _ = api_client

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: ({"intent": "overview"}, "test"),
    )
    monkeypatch.setattr(main, "_order_count", lambda collection, filters: 204157)
    monkeypatch.setattr(main, "_line_item_count", lambda collection, filters=None: 345988)
    monkeypatch.setattr(main, "_spending_total", lambda collection, filters: 12345.5)

    response = client.post(
        "/api/ask",
        json={"question": "Show procurement overview"},
    )

    assert response.status_code == 200
    payload = response.json()
    explanation = payload["explainability"]

    assert explanation["version"] == "1.0"
    assert explanation["question_interpretation"]["effective_intent"] == "overview"
    assert explanation["analysis_plan"]["effective_intent"] == "overview"
    assert explanation["analysis_plan"]["plan_origin"] == "planner"
    assert explanation["data_provenance"]["source_type"] == "mongodb_collection"

    evidence = {
        item["metric"]: item["value"]
        for item in explanation["evidence"]
    }
    assert evidence["procurement_records"] == 346018
    assert evidence["line_items"] == 345988
    assert evidence["distinct_procurement_identities"] == 204157
    assert evidence["total_recorded_spending"] == 12345.5

    assert payload["messages"][-1]["explainability"] == explanation

    history = client.get(
        f"/api/conversations/{payload['conversation_id']}"
    )
    assert history.status_code == 200
    assert history.json()["messages"][-1]["explainability"] == explanation



def test_ask_remembers_highest_spending_quarter_for_follow_up(
    api_client,
    monkeypatch,
):
    client, _ = api_client

    plans = iter([
        ({"intent": "highest_spending_quarter"}, "test"),
        (
            {
                "intent": "unknown",
                "start_date": "2020-01-01",
                "end_date": "2020-12-31",
            },
            "test",
        ),
    ])

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: next(plans),
    )

    rows = [
        {
            "year": 2014,
            "quarter": 1,
            "total_spending": 100.0,
            "order_count": 3,
            "line_items": 7,
        },
        {
            "year": 2014,
            "quarter": 2,
            "total_spending": 200.0,
            "order_count": 5,
            "line_items": 9,
        },
    ]

    monkeypatch.setattr(
        main,
        "_quarterly_spending",
        lambda collection, filters=None: rows,
    )

    first = client.post(
        "/api/ask",
        json={"question": "What is the highest-spending quarter?"},
    )

    assert first.status_code == 200

    first_data = first.json()

    assert first_data["intent"] == "highest_spending_quarter"
    assert first_data["turn_count"] == 1
    assert first_data["data"]["highest_spending_quarter"]["quarter"] == 2

    first_plan = first_data["explainability"]["analysis_plan"]
    assert first_plan["date_range"] is None
    assert first_plan["date_scope"]["type"] == "all_available_calendar_quarters"

    conversation_id = first_data["conversation_id"]

    second = client.post(
        "/api/ask",
        json={
            "question": "How many orders were there?",
            "conversation_id": conversation_id,
        },
    )

    assert second.status_code == 200

    second_data = second.json()

    assert second_data["conversation_id"] == conversation_id
    assert second_data["conversation_reset"] is False
    assert second_data["intent"] == "quarter_details"
    assert second_data["turn_count"] == 2

    selected = second_data["data"]["selected_quarter"]

    assert selected["year"] == 2014
    assert selected["quarter"] == 2
    assert selected["order_count"] == 5
    assert "5 distinct procurement identities" in second_data["answer"]

    followup_explanation = second_data["explainability"]
    followup_plan = followup_explanation["analysis_plan"]

    assert followup_explanation["question_interpretation"]["context_applied"] is True
    assert followup_explanation["question_interpretation"]["context_source"] == "conversation_memory"
    assert followup_plan["date_range"] is None
    assert "date_range" not in followup_plan["applied_filters"]
    assert followup_plan["date_scope"] == {
        "type": "selected_calendar_quarter",
        "year": 2014,
        "quarter": 2,
        "field": main.DATE_FIELD,
    }

    assert len(second_data["messages"]) == 4
    assert second_data["messages"][0]["role"] == "user"
    assert second_data["messages"][1]["role"] == "assistant"
    assert second_data["messages"][2]["role"] == "user"
    assert second_data["messages"][3]["role"] == "assistant"

    history = client.get(
        f"/api/conversations/{conversation_id}"
    )

    assert history.status_code == 200
    assert history.json()["conversation_id"] == conversation_id
    assert len(history.json()["messages"]) == 4


def test_ask_does_not_apply_memory_to_unrelated_unknown_question(
    api_client,
    monkeypatch,
):
    client, _ = api_client

    plans = iter([
        ({"intent": "highest_spending_quarter"}, "test"),
        ({"intent": "unknown"}, "test"),
    ])

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: next(plans),
    )

    rows = [
        {
            "year": 2014,
            "quarter": 2,
            "total_spending": 200.0,
            "order_count": 5,
            "line_items": 9,
        },
    ]

    monkeypatch.setattr(
        main,
        "_quarterly_spending",
        lambda collection, filters=None: rows,
    )

    first = client.post(
        "/api/ask",
        json={"question": "What is the highest-spending quarter?"},
    )

    assert first.status_code == 200

    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/api/ask",
        json={
            "question": "Tell me a joke.",
            "conversation_id": conversation_id,
        },
    )

    assert second.status_code == 422


def test_ask_category_details_returns_metrics_and_remembers_category(
    api_client,
    monkeypatch,
):
    client, _ = api_client

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: (
            {
                "intent": "category_details",
                "category": "Gasoline or Petrol",
            },
            "test",
        ),
    )

    calls = {}

    def fake_top_categories(
        collection,
        limit,
        selected_category=None,
        filters=None,
    ):
        calls["limit"] = limit
        calls["selected_category"] = selected_category

        return [
            {
                "category": "Gasoline or Petrol",
                "line_items": 12776,
                "order_count": 1101,
                "total_spending": 179649790.26,
            }
        ]

    monkeypatch.setattr(
        main,
        "_top_categories",
        fake_top_categories,
    )

    response = client.post(
        "/api/ask",
        json={
            "question": "Show details for category Gasoline or Petrol"
        },
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["intent"] == "category_details"
    assert calls["limit"] == 1
    assert calls["selected_category"] == "Gasoline or Petrol"

    selected = payload["data"]["selected_category"]

    assert selected["category"] == "Gasoline or Petrol"
    assert selected["line_items"] == 12776
    assert selected["order_count"] == 1101
    assert selected["total_spending"] == 179649790.26

    conversation_id = payload["conversation_id"]

    _, stored_context, reset = main.conversation_store.open(
        conversation_id
    )

    assert reset is False
    assert stored_context == {
        "type": "category",
        "category": "Gasoline or Petrol",
    }




def test_ask_restores_category_context_for_follow_up(api_client, monkeypatch):
    client, _ = api_client

    plans = iter([
        ({"intent": "category_details", "category": "Office supplies"}, "test"),
        ({"intent": "unknown"}, "test"),
    ])

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: next(plans),
    )

    calls = []

    def fake_top_categories(
        collection,
        limit,
        selected_category=None,
        filters=None,
    ):
        calls.append(selected_category)
        return [{
            "category": selected_category,
            "line_items": 120,
            "order_count": 40,
            "total_spending": 5000.0,
        }]

    monkeypatch.setattr(main, "_top_categories", fake_top_categories)

    first = client.post(
        "/api/ask",
        json={"question": "Show details for Office supplies"},
    )
    assert first.status_code == 200

    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/api/ask",
        json={
            "question": "How many orders were there in this category?",
            "conversation_id": conversation_id,
        },
    )

    assert second.status_code == 200
    payload = second.json()

    assert payload["intent"] == "category_details"
    assert payload["conversation_id"] == conversation_id
    assert payload["data"]["selected_category"]["category"] == "Office supplies"
    assert payload["data"]["selected_category"]["order_count"] == 40
    assert calls == ["Office supplies", "Office supplies"]


def test_dashboard_category_selection_overrides_remembered_quarter(
    api_client,
    monkeypatch,
):
    client, _ = api_client

    plans = iter([
        ({"intent": "highest_spending_quarter"}, "test"),
        ({"intent": "unknown"}, "test"),
    ])

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: next(plans),
    )

    quarter_calls = []

    def fake_quarterly_spending(collection, filters=None):
        quarter_calls.append(True)
        return [{
            "year": 2014,
            "quarter": 2,
            "total_spending": 200.0,
            "order_count": 5,
            "line_items": 9,
        }]

    monkeypatch.setattr(
        main,
        "_quarterly_spending",
        fake_quarterly_spending,
    )

    category_calls = []

    def fake_top_categories(
        collection,
        limit,
        selected_category=None,
        filters=None,
    ):
        category_calls.append(selected_category)
        return [{
            "category": selected_category,
            "line_items": 75,
            "order_count": 25,
            "total_spending": 3000.0,
        }]

    monkeypatch.setattr(main, "_top_categories", fake_top_categories)

    first = client.post(
        "/api/ask",
        json={"question": "What is the highest-spending quarter?"},
    )
    assert first.status_code == 200

    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/api/ask",
        json={
            "question": "How many orders are there in this category?",
            "conversation_id": conversation_id,
            "context": {
                "type": "category",
                "category": "Office supplies",
            },
        },
    )

    assert second.status_code == 200
    payload = second.json()

    assert payload["intent"] == "category_details"
    assert payload["data"]["selected_category"]["category"] == "Office supplies"
    assert payload["data"]["selected_category"]["order_count"] == 25
    assert len(quarter_calls) == 1
    assert category_calls == ["Office supplies"]


def test_top_line_items_does_not_reuse_or_retain_previous_quarter_context(
    api_client,
    monkeypatch,
):
    client, _ = api_client

    plans = iter([
        ({"intent": "highest_spending_quarter"}, "test"),
        ({"intent": "top_line_items"}, "test"),
    ])

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: next(plans),
    )

    monkeypatch.setattr(
        main,
        "_quarterly_spending",
        lambda collection, filters=None: [{
            "year": 2014,
            "quarter": 2,
            "total_spending": 200.0,
            "order_count": 5,
            "line_items": 9,
        }],
    )

    item_calls = []

    def fake_top_line_items(collection, limit, filters=None):
        item_calls.append({"limit": limit, "filters": filters})
        return [{
            "item_name": "Medical Supplies",
            "line_item_count": 15,
            "order_count": 8,
        }]

    monkeypatch.setattr(main, "_top_line_items", fake_top_line_items)

    first = client.post(
        "/api/ask",
        json={"question": "What is the highest-spending quarter?"},
    )
    assert first.status_code == 200

    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/api/ask",
        json={
            "question": "What are the most frequent procurement items?",
            "conversation_id": conversation_id,
        },
    )

    assert second.status_code == 200
    payload = second.json()

    assert payload["intent"] == "top_line_items"
    assert payload["data"]["top_line_items"][0]["item_name"] == "Medical Supplies"
    assert item_calls == [{"limit": 10, "filters": {}}]

    _, stored_context, reset = main.conversation_store.open(conversation_id)

    assert reset is False
    assert stored_context is None


def test_ask_rejects_unclassified_question(api_client, monkeypatch):
    client, _ = api_client
    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: ({"intent": "unknown"}, "test"),
    )

    response = client.post(
        "/api/ask",
        json={"question": "Tell me a joke"},
    )

    assert response.status_code == 422


def test_rejected_questions_do_not_create_or_evict_conversations(
    api_client,
    monkeypatch,
):
    client, _ = api_client

    store = ConversationStore(max_sessions=2)
    monkeypatch.setattr(main, "conversation_store", store)

    existing_id, _, _ = store.open()

    existing_context = {
        "type": "quarter",
        "year": 2015,
        "quarter": 2,
    }

    store.record(
        existing_id,
        "Which quarter had the highest spending?",
        "Q2 2015.",
        "highest_spending_quarter",
        active_context=existing_context,
    )

    original_messages = store.get_messages(existing_id)

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: ({"intent": "unknown"}, "test"),
    )

    invalid_payloads = [
        {"question": "Tell me a joke"},
        {"question": "Tell me another joke"},
        {
            "question": "Explain something unrelated",
            "conversation_id": "00000000-0000-0000-0000-000000000099",
        },
        {"question": "Give me an unsupported answer"},
        {"question": "Try another unsupported question"},
    ]

    for payload in invalid_payloads:
        response = client.post("/api/ask", json=payload)
        assert response.status_code == 422

    assert store.session_count() == 1
    assert store.get_messages(existing_id) == original_messages
    assert store.peek(existing_id) == (existing_context, False)


def test_ask_rejects_too_short_question(api_client):
    client, _ = api_client

    response = client.post("/api/ask", json={"question": "Hi"})

    assert response.status_code == 422


def test_financial_quality_summary_separates_amount_types():
    from bson import Decimal128

    collection = CapturingAggregateCollection([
        {
            "_id": None,
            "total_records": 4,
            "priced_records": 3,
            "missing_amount_records": 1,
            "positive_records": 1,
            "negative_records": 1,
            "zero_records": 1,
            "positive_spending": Decimal128("125.50"),
            "negative_amounts_total": Decimal128("-25.50"),
            "net_recorded_amount": Decimal128("100.00"),
            "earliest_creation_date": datetime(2012, 7, 2),
            "latest_creation_date": datetime(2015, 6, 30),
        }
    ])

    result = main._financial_quality_summary(collection)

    assert collection.options == {"allowDiskUse": True}
    assert result["total_records"] == 4
    assert result["priced_records"] == 3
    assert result["missing_amount_records"] == 1
    assert result["positive_records"] == 1
    assert result["negative_records"] == 1
    assert result["zero_records"] == 1
    assert result["positive_spending"] == Decimal("125.50")
    assert result["negative_amounts_total"] == Decimal("-25.50")
    assert result["net_recorded_amount"] == Decimal("100.00")


def test_supplier_insights_groups_by_validated_supplier_code():
    from bson import Decimal128

    collection = CapturingAggregateCollection([
        {
            "top_suppliers": [
                {
                    "supplier_code": 101,
                    "supplier_name": "Supplier A",
                    "record_count": 5,
                    "order_count": 2,
                    "line_items": 5,
                    "positive_spending": Decimal128("800.00"),
                    "negative_amounts_total": Decimal128("-10.00"),
                    "net_recorded_amount": Decimal128("790.00"),
                },
                {
                    "supplier_code": 102,
                    "supplier_name": "Supplier B",
                    "record_count": 5,
                    "order_count": 2,
                    "line_items": 5,
                    "positive_spending": Decimal128("200.00"),
                    "negative_amounts_total": Decimal128("-10.00"),
                    "net_recorded_amount": Decimal128("190.00"),
                },
            ],
            "summary": [
                {
                    "supplier_count": 2,
                    "valid_supplier_records": 10,
                    "valid_supplier_orders": 4,
                    "positive_spending": Decimal128("1000.00"),
                    "negative_amounts_total": Decimal128("-20.00"),
                    "net_recorded_amount": Decimal128("980.00"),
                }
            ],
        }
    ])

    result = main._supplier_insights(collection)

    assert collection.options == {"allowDiskUse": True}
    assert collection.pipeline[0]["$match"]["Supplier Code"] == {
        "$type": "number"
    }
    assert collection.pipeline[1]["$set"]["_supplier_code_key"]["$convert"]["to"] == "long"
    assert collection.pipeline[-1].get("$facet") is not None

    assert result["supplier_count"] == 2
    assert result["valid_supplier_records"] == 10
    assert result["top_10_positive_spending_share_pct"] == 100.0
    assert result["top_suppliers"][0]["supplier_code"] == 101
    assert result["top_suppliers"][0]["supplier_name"] == "Supplier A"
    assert result["positive_spending"] == Decimal("1000.00")


def test_department_insights_uses_composite_order_identity():
    from bson import Decimal128

    collection = CapturingAggregateCollection([
        {
            "department": "Department A",
            "record_count": 5,
            "order_count": 2,
            "line_items": 5,
            "positive_spending": Decimal128("250.00"),
            "negative_amounts_total": Decimal128("-5.00"),
            "net_recorded_amount": Decimal128("245.00"),
        }
    ])

    rows = main._department_insights(collection)

    assert collection.options == {"allowDiskUse": True}
    assert collection.pipeline[3]["$group"]["_id"]["order"] == (
        expected_order_identity_expression()
    )
    assert rows[0]["department"] == "Department A"
    assert rows[0]["order_count"] == 2
    assert rows[0]["positive_spending"] == Decimal("250.00")


def test_quarterly_insight_trend_calculates_sequential_changes():
    rows = [
        {"year": 2014, "quarter": 1, "total_spending": Decimal("100")},
        {"year": 2014, "quarter": 2, "total_spending": Decimal("125")},
        {"year": 2014, "quarter": 3, "total_spending": Decimal("75")},
        {"year": 2014, "quarter": 4, "total_spending": Decimal("0")},
        {"year": 2015, "quarter": 1, "total_spending": Decimal("10")},
    ]

    result = main._quarterly_insight_trend(rows)

    assert result[0]["change_amount"] is None
    assert result[0]["change_pct"] is None

    assert result[1]["change_amount"] == Decimal("25")
    assert result[1]["change_pct"] == 25.0

    assert result[2]["change_amount"] == Decimal("-50")
    assert result[2]["change_pct"] == -40.0

    assert result[3]["change_amount"] == Decimal("-75")
    assert result[3]["change_pct"] == -100.0

    assert result[4]["change_amount"] == Decimal("10")
    assert result[4]["change_pct"] is None


def test_ask_procurement_insights_returns_report_and_records_exchange(
    api_client,
    monkeypatch,
):
    client, _ = api_client

    report = {
        "summary": {
            "total_records": 346018,
            "total_orders": 204157,
            "total_line_items": 345988,
            "positive_spending": 151415356529.76,
            "negative_amounts_total": -171776031.56,
            "net_recorded_amount": 151243580498.20,
        },
        "supplier_analysis": {
            "supplier_count": 25239,
            "top_10_positive_spending_share_pct": 35.5,
            "top_suppliers": [],
        },
        "top_departments": [],
        "top_categories": [],
        "quarterly_trend": [],
        "highlights": {},
        "data_quality": {},
        "methodology": {},
    }

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: (
            {"intent": "procurement_insights"},
            "rules",
        ),
    )

    monkeypatch.setattr(
        main,
        "_procurement_insights",
        lambda collection: report,
    )

    response = client.post(
        "/api/ask",
        json={
            "question": "What patterns stand out in our purchasing data?"
        },
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["intent"] == "procurement_insights"
    assert payload["planner"] == "rules"
    assert payload["data"] == report
    assert payload["conversation_id"]
    assert payload["turn_count"] == 1
    assert "346,018" in payload["answer"]
