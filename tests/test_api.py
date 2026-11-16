from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from backend.api import main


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


def test_overview_endpoint(api_client, monkeypatch):
    client, _ = api_client
    monkeypatch.setattr(main, "_order_count", lambda collection, filters: 200533)
    monkeypatch.setattr(main, "_spending_total", lambda collection, filters: 151243580498.20)

    response = client.get("/api/overview")

    assert response.status_code == 200
    data = response.json()
    assert data["total_records"] == 346018
    assert data["total_orders"] == 200533
    assert data["total_spending"] == pytest.approx(151243580498.20)
    assert data["date_field"] == "Creation_Date_BSON"


def test_orders_endpoint_applies_inclusive_date_range(api_client, monkeypatch):
    client, collection = api_client
    monkeypatch.setattr(main, "_order_count", lambda collection, filters: 1234)

    response = client.get(
        "/api/analytics/orders",
        params={
            "start_date": "2012-01-01",
            "end_date": "2012-01-31",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["order_count"] == 1234
    assert data["line_item_count"] == 456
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
    assert data["metric"] == "line_items and distinct purchase orders"
    assert data["categories"][0]["category"] == "Office supplies"


def test_top_categories_rejects_limit_above_maximum(api_client):
    client, _ = api_client

    response = client.get("/api/analytics/top-categories", params={"limit": 51})

    assert response.status_code == 422


def test_ask_overview_returns_answer(api_client, monkeypatch):
    client, _ = api_client
    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: ({"intent": "overview"}, "test"),
    )
    monkeypatch.setattr(main, "_order_count", lambda collection, filters: 200533)
    monkeypatch.setattr(main, "_spending_total", lambda collection, filters: 12345.5)

    response = client.post(
        "/api/ask",
        json={"question": "Show procurement overview"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "overview"
    assert data["planner"] == "test"
    assert data["data"]["total_orders"] == 200533
    assert "12,345.50" in data["answer"]



def test_ask_remembers_highest_spending_quarter_for_follow_up(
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
    assert "5 purchase orders" in second_data["answer"]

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


def test_ask_rejects_too_short_question(api_client):
    client, _ = api_client

    response = client.post("/api/ask", json={"question": "Hi"})

    assert response.status_code == 422
