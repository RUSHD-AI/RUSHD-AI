import pytest
from fastapi.testclient import TestClient

from backend.api import main
from backend.api.planner import _rule_based_plan, _validate_plan


class FakeCollection:
    def count_documents(self, filters):
        return 0

    def aggregate(self, *args, **kwargs):
        raise AssertionError(
            "Unexpected database aggregation in contextual routing test."
        )


@pytest.fixture
def api_client():
    collection = FakeCollection()

    main.app.dependency_overrides[main.get_collection] = (
        lambda: collection
    )

    try:
        with TestClient(main.app) as client:
            yield client
    finally:
        main.app.dependency_overrides.pop(
            main.get_collection,
            None,
        )


@pytest.fixture
def selected_quarter(monkeypatch):
    row = {
        "year": 2012,
        "quarter": 3,
        "total_spending": 200.0,
        "order_count": 5,
        "line_items": 9,
    }

    monkeypatch.setattr(
        main,
        "_quarterly_spending",
        lambda collection, filters=None: [dict(row)],
    )

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: (
            {"intent": "unknown"},
            "test",
        ),
    )

    return row


def test_selected_quarter_spending_answer_is_metric_specific(
    api_client,
    selected_quarter,
):
    response = api_client.post(
        "/api/ask",
        json={
            "question": "What was the total spending in this quarter?",
            "context": {
                "type": "quarter",
                "year": 2012,
                "quarter": 3,
            },
        },
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["intent"] == "quarter_details"

    selected = payload["data"]["selected_quarter"]

    assert selected["year"] == 2012
    assert selected["quarter"] == 3
    assert selected["total_spending"] == 200.0

    answer = payload["answer"].lower()

    assert "200.00" in answer
    assert "purchase orders" not in answer
    assert "line items" not in answer


def test_order_follow_up_uses_remembered_quarter_and_requested_metrics(
    api_client,
    selected_quarter,
):
    first = api_client.post(
        "/api/ask",
        json={
            "question": "What was the total spending in this quarter?",
            "context": {
                "type": "quarter",
                "year": 2012,
                "quarter": 3,
            },
        },
    )

    assert first.status_code == 200

    conversation_id = first.json()["conversation_id"]

    second = api_client.post(
        "/api/ask",
        json={
            "question": "How many orders were there?",
            "conversation_id": conversation_id,
        },
    )

    assert second.status_code == 200

    payload = second.json()

    assert payload["conversation_id"] == conversation_id
    assert payload["conversation_reset"] is False
    assert payload["intent"] == "quarter_details"

    selected = payload["data"]["selected_quarter"]

    assert selected["year"] == 2012
    assert selected["quarter"] == 3
    assert selected["order_count"] == 5
    assert selected["line_items"] == 9

    answer = payload["answer"].lower()

    assert "5 purchase orders" in answer
    assert "9 line items" in answer
    assert "recorded spending" not in answer


def test_purchase_order_question_is_not_misclassified_as_highest_quarter():
    plan = _validate_plan(
        _rule_based_plan(
            "How many purchase orders were in that quarter?"
        )
    )

    assert plan["intent"] == "orders_by_date"