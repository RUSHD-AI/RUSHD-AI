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

    assert "5 distinct procurement identities" in answer
    assert "9 line items" in answer
    assert "recorded spending" not in answer


def test_purchase_order_question_is_not_misclassified_as_highest_quarter():
    plan = _validate_plan(
        _rule_based_plan(
            "How many purchase orders were in that quarter?"
        )
    )

    assert plan["intent"] == "orders_by_date"

@pytest.mark.parametrize(
    ("first_question", "follow_up_question"),
    [
        (
            "How many purchase orders were created up to 2015-12-31?",
            "What about 2014?",
        ),
        (
            "\u0643\u0645 \u0639\u062f\u062f "
            "\u0623\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621 "
            "\u062d\u062a\u0649 2015-12-31\u061f",
            "\u0648\u0645\u0627\u0630\u0627 \u0639\u0646 "
            "\u0639\u0627\u0645 2014\u061f",
        ),
    ],
    ids=["english-year-follow-up", "arabic-year-follow-up"],
)
def test_date_year_follow_up_reuses_previous_orders_by_date_exchange(
    api_client,
    monkeypatch,
    first_question,
    follow_up_question,
):
    captured_filters = []

    def fake_order_count(collection, filters):
        captured_filters.append(filters)
        return 42

    def fake_line_item_count(collection, filters):
        return 17

    monkeypatch.setattr(main, "_order_count", fake_order_count)
    monkeypatch.setattr(main, "_line_item_count", fake_line_item_count)

    first = api_client.post(
        "/api/ask",
        json={"question": first_question},
    )

    assert first.status_code == 200, first.text

    first_payload = first.json()

    assert first_payload["intent"] == "orders_by_date"
    assert first_payload["data"]["start_date"] is None
    assert first_payload["data"]["end_date"] == "2015-12-31"

    conversation_id = first_payload["conversation_id"]

    second = api_client.post(
        "/api/ask",
        json={
            "question": follow_up_question,
            "conversation_id": conversation_id,
        },
    )

    assert second.status_code == 200, second.text

    payload = second.json()

    assert payload["conversation_id"] == conversation_id
    assert payload["conversation_reset"] is False
    assert payload["intent"] == "orders_by_date"
    assert payload["planner"] == "rules"

    assert payload["data"]["start_date"] is None
    assert payload["data"]["end_date"] == "2014-12-31"
    assert payload["data"]["order_count"] == 42
    assert payload["data"]["line_item_count"] == 17

    assert len(captured_filters) == 2
    assert captured_filters[0] != captured_filters[1]


@pytest.mark.parametrize(
    ("question", "expected_year"),
    [
        ("And 2013?", 2013),
        ("And the year 2012?", 2012),
        ("\u0648\u0639\u0627\u0645 2013\u061f", 2013),
        ("\u0648\u0633\u0646\u0647 2012\u061f", 2012),
    ],
    ids=[
        "english-and-year",
        "english-and-the-year",
        "arabic-and-year",
        "arabic-and-sannah",
    ],
)
def test_date_follow_up_year_recognizes_consecutive_year_forms(
    question,
    expected_year,
):
    assert main._date_follow_up_year(question) == expected_year


@pytest.mark.parametrize(
    ("first_question", "second_question", "third_question"),
    [
        (
            "How many purchase orders were created up to 2015-12-31?",
            "What about 2014?",
            "And 2013?",
        ),
        (
            "\u0643\u0645 \u0639\u062f\u062f "
            "\u0623\u0648\u0627\u0645\u0631 \u0627\u0644\u0634\u0631\u0627\u0621 "
            "\u062d\u062a\u0649 2015-12-31\u061f",
            "\u0648\u0645\u0627\u0630\u0627 \u0639\u0646 "
            "\u0639\u0627\u0645 2014\u061f",
            "\u0648\u0639\u0627\u0645 2013\u061f",
        ),
    ],
    ids=["english-three-turn-chain", "arabic-three-turn-chain"],
)
def test_date_year_follow_up_can_chain_from_original_date_question(
    api_client,
    monkeypatch,
    first_question,
    second_question,
    third_question,
):
    captured_filters = []

    def fake_order_count(collection, filters):
        captured_filters.append(filters)
        return 42

    def fake_line_item_count(collection, filters):
        return 17

    monkeypatch.setattr(main, "_order_count", fake_order_count)
    monkeypatch.setattr(main, "_line_item_count", fake_line_item_count)

    first = api_client.post(
        "/api/ask",
        json={"question": first_question},
    )
    assert first.status_code == 200, first.text
    first_payload = first.json()

    conversation_id = first_payload["conversation_id"]

    second = api_client.post(
        "/api/ask",
        json={
            "question": second_question,
            "conversation_id": conversation_id,
        },
    )
    assert second.status_code == 200, second.text
    second_payload = second.json()

    third = api_client.post(
        "/api/ask",
        json={
            "question": third_question,
            "conversation_id": conversation_id,
        },
    )
    assert third.status_code == 200, third.text
    third_payload = third.json()

    assert first_payload["data"]["end_date"] == "2015-12-31"
    assert second_payload["data"]["end_date"] == "2014-12-31"
    assert third_payload["data"]["end_date"] == "2013-12-31"

    assert third_payload["intent"] == "orders_by_date"
    assert third_payload["planner"] == "rules"
    assert third_payload["data"]["order_count"] == 42
    assert third_payload["data"]["line_item_count"] == 17

    assert third_payload["conversation_id"] == conversation_id
    assert third_payload["conversation_reset"] is False
    assert third_payload["turn_count"] == 3

    assert len(captured_filters) == 3
    assert captured_filters[0] != captured_filters[1]
    assert captured_filters[1] != captured_filters[2]


def test_date_year_follow_up_does_not_inherit_non_date_intent():
    messages = [
        {
            "role": "user",
            "content": "What are the top procurement categories?",
        },
        {
            "role": "assistant",
            "content": "Here are the top categories.",
            "intent": "top_categories",
        },
    ]

    assert (
        main._resolve_date_follow_up_plan(
            "What about 2014?",
            messages,
        )
        is None
    )
