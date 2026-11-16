import pytest

from backend.api.planner import _rule_based_plan, _validate_plan


@pytest.mark.parametrize(
    ("question", "expected_intent", "expected_start", "expected_end"),
    [
        (
            "How many orders were created between 2012-01-01 and 2015-12-31?",
            "orders_by_date",
            "2012-01-01",
            "2015-12-31",
        ),
        (
            "Count orders from 2012-01-01 to 2015-12-31",
            "orders_by_date",
            "2012-01-01",
            "2015-12-31",
        ),
        (
            "How many orders on 2014-06-15?",
            "orders_by_date",
            "2014-06-15",
            "2014-06-15",
        ),
        (
            "\u0643\u0645 \u0639\u062f\u062f \u0623\u0648\u0627\u0645\u0631 "
            "\u0627\u0644\u0634\u0631\u0627\u0621 \u0628\u064a\u0646 "
            "2012-01-01 \u06482015-12-31\u061f",
            "orders_by_date",
            "2012-01-01",
            "2015-12-31",
        ),
        (
            "Show procurement overview",
            "overview",
            None,
            None,
        ),
        (
            "\u0627\u0639\u0631\u0636 \u0645\u0644\u062e\u0635 "
            "\u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a",
            "overview",
            None,
            None,
        ),
        (
            "What is the highest spending quarter?",
            "highest_spending_quarter",
            None,
            None,
        ),
        (
            "\u0645\u0627 \u0647\u0648 \u0623\u0639\u0644\u0649 "
            "\u0631\u0628\u0639 \u0645\u0646 \u062d\u064a\u062b "
            "\u0627\u0644\u0625\u0646\u0641\u0627\u0642\u061f",
            "highest_spending_quarter",
            None,
            None,
        ),
        (
            "Show the top ordered categories",
            "top_categories",
            None,
            None,
        ),
        (
            "\u0627\u0639\u0631\u0636 \u0623\u0643\u062b\u0631 "
            "\u0627\u0644\u0641\u0626\u0627\u062a \u0637\u0644\u0628\u0627",
            "top_categories",
            None,
            None,
        ),
        (
            "Tell me a joke",
            "unknown",
            None,
            None,
        ),
    ],
)
def test_rule_based_classification(
    question, expected_intent, expected_start, expected_end
):
    plan = _validate_plan(_rule_based_plan(question))

    assert plan["intent"] == expected_intent

    if expected_start:
        assert plan["start_date"] == expected_start
        assert plan["end_date"] == expected_end


def test_invalid_intent_is_rejected():
    assert _validate_plan({"intent": "delete_all_data"}) == {
        "intent": "unknown"
    }


def test_reversed_date_range_is_rejected():
    plan = _validate_plan({
        "intent": "orders_by_date",
        "start_date": "2015-12-31",
        "end_date": "2012-01-01",
    })

    assert plan == {"intent": "unknown"}


def test_unapproved_fields_are_not_forwarded():
    plan = _validate_plan({
        "intent": "overview",
        "mongo_query": {"$where": "malicious"},
        "pipeline": [{"$out": "other_collection"}],
    })

    assert plan == {"intent": "overview"}

@pytest.mark.parametrize(
    ("question", "expected_category"),
    [
        (
            "Show details for category Gasoline or Petrol",
            "Gasoline or Petrol",
        ),
        (
            "Show category details for gasoline or petrol",
            "Gasoline or Petrol",
        ),
        (
            "\u0627\u0639\u0631\u0636 \u062a\u0641\u0627\u0635\u064a\u0644 "
            "\u0641\u0626\u0629 \u0627\u0644\u0628\u0646\u0632\u064a\u0646 "
            "(\u0648\u0642\u0648\u062f \u0627\u0644\u0633\u064a\u0627\u0631\u0627\u062a)",
            "Gasoline or Petrol",
        ),
        (
            "\u0645\u0627 \u062a\u0641\u0627\u0635\u064a\u0644 "
            "\u0641\u0626\u0629 \u0627\u0644\u0628\u0646\u0632\u064a\u0646 "
            "(\u0648\u0642\u0648\u062f \u0627\u0644\u0633\u064a\u0627\u0631\u0627\u062a)\u061f",
            "Gasoline or Petrol",
        ),
        (
            "\u0643\u0645 \u0625\u062c\u0645\u0627\u0644\u064a "
            "\u0627\u0644\u0625\u0646\u0641\u0627\u0642 "
            "\u0639\u0644\u0649 \u0627\u0644\u0628\u0646\u0632\u064a\u0646\u061f",
            "Gasoline or Petrol",
        ),
    ],
)
def test_category_details_classification(question, expected_category):
    plan = _validate_plan(_rule_based_plan(question))

    assert plan["intent"] == "category_details"
    assert plan["category"] == expected_category


def test_category_details_rejects_missing_category():
    assert _validate_plan({
        "intent": "category_details",
    }) == {"intent": "unknown"}


def test_top_categories_is_not_misclassified_as_category_details():
    plan = _validate_plan(
        _rule_based_plan("Show the top ordered categories")
    )

    assert plan == {"intent": "top_categories"}
