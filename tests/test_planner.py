import pytest
from types import SimpleNamespace

from backend.api import planner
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
            "How many orders until 2015-12-31?",
            "orders_by_date",
            None,
            "2015-12-31",
        ),
        (
            "How many orders through 2015-12-31?",
            "orders_by_date",
            None,
            "2015-12-31",
        ),
        (
            "Count orders up to 2015-12-31",
            "orders_by_date",
            None,
            "2015-12-31",
        ),
        (
            "\u0643\u0645 \u0639\u062f\u062f \u0627\u0648\u0627\u0645\u0631 "
            "\u0627\u0644\u0634\u0631\u0627\u0621 \u062d\u062a\u0649 "
            "\u062a\u0627\u0631\u064a\u062e 2015-12-31\u061f",
            "orders_by_date",
            None,
            "2015-12-31",
        ),
        (
            "How many orders from 2012-01-01?",
            "orders_by_date",
            "2012-01-01",
            None,
        ),
        (
            "How many orders since 2012-01-01?",
            "orders_by_date",
            "2012-01-01",
            None,
        ),
        (
            "\u0643\u0645 \u0639\u062f\u062f \u0627\u0648\u0627\u0645\u0631 "
            "\u0627\u0644\u0634\u0631\u0627\u0621 \u0627\u0628\u062a\u062f\u0627\u0621 "
            "\u0645\u0646 \u062a\u0627\u0631\u064a\u062e 2012-01-01\u061f",
            "orders_by_date",
            "2012-01-01",
            None,
        ),
        (
            "\u0643\u0645 \u0639\u062f\u062f \u0627\u0648\u0627\u0645\u0631 "
            "\u0627\u0644\u0634\u0631\u0627\u0621 \u0628\u062a\u0627\u0631\u064a\u062e "
            "2014-06-15\u061f",
            "orders_by_date",
            "2014-06-15",
            "2014-06-15",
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

    assert plan.get("start_date") == expected_start
    assert plan.get("end_date") == expected_end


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


@pytest.mark.parametrize(
    ("intent", "date_key", "invalid_date"),
    [
        ("orders_by_date", "start_date", "2015-02-30"),
        ("orders_by_date", "end_date", "2015-13-01"),
        ("orders_by_date", "start_date", "2015-04-31"),
        ("orders_by_date", "end_date", "2015-02-29"),
        ("top_line_items", "start_date", "2015-02-30"),
        ("top_line_items", "end_date", "2015-13-01"),
    ],
)
def test_impossible_calendar_dates_are_rejected(intent, date_key, invalid_date):
    plan = _validate_plan({
        "intent": intent,
        date_key: invalid_date,
    })

    assert plan == {"intent": "unknown"}


@pytest.mark.parametrize("intent", ["orders_by_date", "top_line_items"])
def test_valid_leap_day_is_preserved(intent):
    plan = _validate_plan({
        "intent": intent,
        "start_date": "2016-02-29",
    })

    assert plan == {
        "intent": intent,
        "start_date": "2016-02-29",
    }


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


@pytest.mark.parametrize(
    ("question", "expected_sort_by"),
    [
        (
            "Show procurement categories ranked by total spending",
            "total_spending",
        ),
        (
            "Which categories have the highest spending?",
            "total_spending",
        ),
        (
            "Show the most ordered categories",
            "line_items",
        ),
        (
            "Top categories by line item count",
            "line_items",
        ),
        (
            "\u0645\u0627 \u0647\u064a \u0627\u0644\u0641\u0626\u0627\u062a "
            "\u0627\u0644\u0627\u0639\u0644\u0649 \u0627\u0646\u0641\u0627\u0642\u0627\u061f",
            "total_spending",
        ),
        (
            "\u0645\u0627 \u0647\u064a \u0627\u0644\u0641\u0626\u0627\u062a "
            "\u0627\u0644\u0627\u0643\u062b\u0631 \u0637\u0644\u0628\u0627\u061f",
            "line_items",
        ),
        (
            "Which categories are purchased most frequently?",
            "line_items",
        ),
        (
            "What are the most common procurement categories?",
            "line_items",
        ),
        (
            "\u0645\u0627 \u0627\u0643\u062b\u0631 \u0627\u0644\u0641\u0626\u0627\u062a \u0627\u0646\u0641\u0627\u0642\u0627\u061f",
            "total_spending",
        ),
    ],
)
def test_top_categories_extracts_requested_sort_metric(
    question,
    expected_sort_by,
):
    plan = _validate_plan(_rule_based_plan(question))

    assert plan["intent"] == "top_categories"
    assert plan["sort_by"] == expected_sort_by


@pytest.mark.parametrize(
    "question",
    [
        "Show the most ordered procurement categories.",
        "What are the most frequently ordered procurement categories?",
        "Show the most purchased government procurement categories.",
        "\u0645\u0627 \u0623\u0643\u062b\u0631 \u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u062a\u0643\u0631\u0627\u0631\u064b\u0627 \u0641\u064a \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a\u061f",
        "\u0645\u0627 \u0623\u0643\u062b\u0631 \u0627\u0644\u0641\u0626\u0627\u062a \u062a\u0643\u0631\u0627\u0631\u064b\u0627\u061f",
    ],
)
def test_rule_based_plan_recognizes_descriptive_category_frequency_phrases(
    question,
):
    plan = _validate_plan(_rule_based_plan(question))

    assert plan == {
        "intent": "top_categories",
        "sort_by": "line_items",
    }


def test_validate_plan_preserves_only_approved_category_sort_metrics():
    assert _validate_plan({
        "intent": "top_categories",
        "sort_by": "total_spending",
    }) == {
        "intent": "top_categories",
        "sort_by": "total_spending",
    }

    assert _validate_plan({
        "intent": "top_categories",
        "sort_by": "unapproved_field",
    }) == {
        "intent": "top_categories",
    }


def test_plan_question_uses_rules_for_arabic_category_frequency_phrase(
    monkeypatch,
):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"top_categories","sort_by":"total_spending"}',
    )

    question = "\u0645\u0627 \u0623\u0643\u062b\u0631 \u0641\u0626\u0627\u062a \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a \u062a\u0643\u0631\u0627\u0631\u064b\u0627 \u0641\u064a \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a\u061f"

    plan, source = planner.plan_question(question)

    assert plan == {
        "intent": "top_categories",
        "sort_by": "line_items",
    }
    assert source == "rules"
    assert calls == []
    assert clients == []


def test_plan_question_uses_rules_for_explicit_category_sort_metric(monkeypatch):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"top_categories"}',
    )

    plan, source = planner.plan_question(
        "Show procurement categories ranked by total spending"
    )

    assert plan == {
        "intent": "top_categories",
        "sort_by": "total_spending",
    }
    assert source == "rules"
    assert calls == []
    assert clients == []


def test_plan_question_uses_rules_for_ordered_procurement_categories(
    monkeypatch,
):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"top_categories","sort_by":"total_spending"}',
    )

    plan, source = planner.plan_question(
        "Show the most ordered procurement categories."
    )

    assert plan == {
        "intent": "top_categories",
        "sort_by": "line_items",
    }
    assert source == "rules"
    assert calls == []
    assert clients == []


# ---------------------------------------------------------

# Ollama / LangGraph source attribution tests.
# All model interactions below are mocked.

def _install_fake_ollama(monkeypatch, *, content=None, error=None):
    calls = []
    clients = []

    class FakeOpenAICompatibleClient:
        def __init__(self, api_key, base_url, timeout, max_retries):
            assert api_key == "ollama"

            clients.append({
                "api_key": api_key,
                "base_url": base_url,
                "timeout": timeout,
                "max_retries": max_retries,
            })

            self.chat = SimpleNamespace(
                completions=SimpleNamespace(create=self.create)
            )

        def create(self, **kwargs):
            calls.append(kwargs)

            if error is not None:
                raise error

            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content=content)
                    )
                ]
            )

    monkeypatch.setattr(planner, "OpenAI", FakeOpenAICompatibleClient)
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://ollama-test:11434/v1")
    monkeypatch.setenv("OLLAMA_MODEL", "unit-test-model")
    monkeypatch.setenv("OLLAMA_TIMEOUT_SECONDS", "12")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    return calls, clients


@pytest.mark.parametrize(
    "question",
    [
        "Tell me a joke",
        "What is the capital of Japan?",
        "Write a haiku about a mountain.",
        "What is 7 multiplied by 9?",
        "Explain how photosynthesis works.",
        "\u0627\u0643\u062a\u0628 \u0642\u0635\u064a\u062f\u0629 "
        "\u0639\u0646 \u0627\u0644\u062c\u0628\u0644",
    ],
)
def test_plan_question_rejects_out_of_domain_without_calling_ollama(
    monkeypatch,
    question,
):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"overview"}',
    )

    plan, source = planner.plan_question(question)

    assert plan == {"intent": "unknown"}
    assert source == "rules"
    assert calls == []
    assert clients == []


@pytest.mark.parametrize(
    "question",
    [
        "What patterns stand out in our purchasing data?",
        "Analyze procurement trends and insights.",
        "\u0645\u0627 \u0627\u0644\u0627\u0646\u0645\u0627\u0637 "
        "\u0627\u0644\u062a\u064a \u062a\u0638\u0647\u0631 "
        "\u0641\u064a \u0628\u064a\u0627\u0646\u0627\u062a "
        "\u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a\u061f",
        "\u062d\u0644\u0644 \u0628\u064a\u0627\u0646\u0627\u062a "
        "\u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a "
        "\u0648\u0627\u0633\u062a\u062e\u0631\u062c "
        "\u0627\u0644\u0645\u0624\u0634\u0631\u0627\u062a",
    ],
)
def test_plan_question_uses_rules_for_broad_procurement_insights(
    monkeypatch,
    question,
):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"overview"}',
    )

    plan, source = planner.plan_question(question)

    assert plan == {"intent": "procurement_insights"}
    assert source == "rules"
    assert calls == []
    assert clients == []




def test_plan_question_reports_ollama_source_without_openai_key(monkeypatch):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"overview","description":"ignored"}',
    )

    plan, source = planner.plan_question("Show procurement overview")

    assert plan == {"intent": "overview"}
    assert source == "ollama"
    assert len(clients) == 1
    assert clients[0]["api_key"] == "ollama"
    assert clients[0]["base_url"] == "http://ollama-test:11434/v1"
    assert clients[0]["timeout"] == 12.0
    assert clients[0]["max_retries"] == 0
    assert len(calls) == 1
    assert calls[0]["model"] == "unit-test-model"
    assert calls[0]["temperature"] == 0
    assert calls[0]["response_format"] == {"type": "json_object"}


def test_plan_question_reports_rules_after_ollama_connection_failure(monkeypatch):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        error=RuntimeError("Simulated Ollama connection failure"),
    )

    plan, source = planner.plan_question(
        "Tell me about our supplier purchasing activity."
    )

    assert plan == {"intent": "unknown"}
    assert source == "rules"
    assert len(clients) == 1
    assert len(calls) == 1


def test_plan_question_reports_rules_after_ollama_malformed_json(monkeypatch):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content="not valid json",
    )

    plan, source = planner.plan_question(
        "Tell me about our supplier purchasing activity."
    )

    assert plan == {"intent": "unknown"}
    assert source == "rules"
    assert len(clients) == 1
    assert len(calls) == 1


def test_plan_question_reports_rules_for_deterministic_classification(monkeypatch):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"overview"}',
    )

    plan, source = planner.plan_question("Show top line items")

    assert plan == {"intent": "top_line_items"}
    assert source == "rules"
    assert calls == []
    assert clients == []


def test_plan_question_does_not_require_openai_api_key(monkeypatch):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"top_categories"}',
    )

    plan, source = planner.plan_question(
        "Tell me about our supplier purchasing activity."
    )

    assert plan == {"intent": "top_categories"}
    assert source == "ollama"
    assert len(calls) == 1
    assert len(clients) == 1


def test_plan_question_rejects_unapproved_model_fields(monkeypatch):
    calls, _ = _install_fake_ollama(
        monkeypatch,
        content=(
            '{"intent":"overview",'
            '"mongo_query":{"$where":"malicious"},'
            '"pipeline":[{"$out":"other_collection"}]}'
        ),
    )

    plan, source = planner.plan_question("Show procurement overview")

    assert plan == {"intent": "overview"}
    assert source == "ollama"
    assert len(calls) == 1

@pytest.mark.parametrize(
    ("question", "expected_plan"),
    [
        (
            "How many orders until 2015-12-31?",
            {
                "intent": "orders_by_date",
                "end_date": "2015-12-31",
            },
        ),
        (
            "\u0643\u0645 \u0639\u062f\u062f \u0627\u0648\u0627\u0645\u0631 "
            "\u0627\u0644\u0634\u0631\u0627\u0621 \u062d\u062a\u0649 "
            "\u062a\u0627\u0631\u064a\u062e 2015-12-31\u061f",
            {
                "intent": "orders_by_date",
                "end_date": "2015-12-31",
            },
        ),
        (
            "How many orders since 2012-01-01?",
            {
                "intent": "orders_by_date",
                "start_date": "2012-01-01",
            },
        ),
    ],
)
def test_plan_question_uses_rules_for_explicit_order_date_bounds(
    monkeypatch, question, expected_plan
):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"overview"}',
    )

    plan, source = planner.plan_question(question)

    assert plan == expected_plan
    assert source == "rules"
    assert calls == []
    assert clients == []



def test_validate_plan_accepts_procurement_insights_without_unapproved_fields():
    assert _validate_plan({
        "intent": "procurement_insights",
        "pipeline": [{"$out": "other_collection"}],
        "mongo_query": {"$where": "malicious"},
    }) == {
        "intent": "procurement_insights"
    }


# ---------------------------------------------------------
# Arabic planner regression tests.
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "question",
    [
        "\u0645\u0627 \u0628\u0646\u0648\u062f "
        "\u0627\u0644\u0634\u0631\u0627\u0621 "
        "\u0627\u0644\u0627\u0643\u062b\u0631 "
        "\u062a\u0643\u0631\u0627\u0631\u0627\u061f",
        "\u0645\u0627 \u0647\u064a \u0627\u0643\u062b\u0631 "
        "\u0627\u0644\u0628\u0646\u0648\u062f \u062a\u0643\u0631\u0627\u0631\u0627\u061f",
        "\u0645\u0627 \u0627\u0644\u0627\u0635\u0646\u0627\u0641 "
        "\u0627\u0644\u0627\u0643\u062b\u0631 \u0634\u0631\u0627\u0621\u061f",
    ],
)
def test_arabic_individual_line_items_are_classified_deterministically(
    monkeypatch,
    question,
):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"top_categories"}',
    )

    plan, source = planner.plan_question(question)

    assert plan == {"intent": "top_line_items"}
    assert source == "rules"
    assert calls == []
    assert clients == []


def test_arabic_category_frequency_is_not_misclassified_as_line_items():
    question = (
        "\u0645\u0627 \u0627\u0644\u0641\u0626\u0627\u062a "
        "\u0627\u0644\u0627\u0643\u062b\u0631 \u062a\u0643\u0631\u0627\u0631\u0627 "
        "\u062d\u0633\u0628 \u0639\u062f\u062f "
        "\u0628\u0646\u0648\u062f \u0627\u0644\u0634\u0631\u0627\u0621\u061f"
    )

    plan = _validate_plan(_rule_based_plan(question))

    assert plan == {
        "intent": "top_categories",
        "sort_by": "line_items",
    }


def test_arabic_quarter_spending_question_uses_rules(monkeypatch):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"unknown"}',
    )

    question = (
        "\u0623\u064a \u0631\u0628\u0639 \u0633\u0646\u0629 "
        "\u0633\u062c\u0644 \u0623\u0639\u0644\u0649 \u0625\u0646\u0641\u0627\u0642\u061f"
    )

    plan, source = planner.plan_question(question)

    assert plan == {"intent": "highest_spending_quarter"}
    assert source == "rules"
    assert calls == []
    assert clients == []


@pytest.mark.parametrize(
    "question",
    [
        "Compare spending across suppliers and identify the highest spending supplier.",
        "\u0642\u0627\u0631\u0646 \u0627\u0644\u0625\u0646\u0641\u0627\u0642 "
        "\u0628\u064a\u0646 \u0627\u0644\u0645\u0648\u0631\u062f\u064a\u0646 "
        "\u0648\u062d\u062f\u062f \u0627\u0644\u0645\u0648\u0631\u062f "
        "\u0627\u0644\u0623\u0639\u0644\u0649 \u0625\u0646\u0641\u0627\u0642\u0627\u064b.",
    ],
)
def test_supplier_spending_comparison_uses_procurement_insights(
    monkeypatch,
    question,
):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"highest_spending_quarter"}',
    )

    plan, source = planner.plan_question(question)

    assert plan == {"intent": "procurement_insights"}
    assert source == "rules"
    assert calls == []
    assert clients == []


def test_arabic_public_health_category_is_canonicalized():
    question = (
        "\u0627\u0639\u0631\u0636 \u062a\u0641\u0627\u0635\u064a\u0644 "
        "\u0641\u0626\u0629 \u0627\u0644\u0635\u062d\u0629 "
        "\u0627\u0644\u0639\u0627\u0645\u0629."
    )

    plan = _validate_plan(_rule_based_plan(question))

    assert plan == {
        "intent": "category_details",
        "category": "Public health administration",
    }


@pytest.mark.parametrize(
    "question",
    [
        "What are the most frequently purchased line items?",
        "\u0645\u0627 \u0623\u0643\u062b\u0631 \u0628\u0646\u0648\u062f "
        "\u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a "
        "\u062a\u0643\u0631\u0627\u0631\u0627\u061f",
    ],
    ids=["english-frequently-purchased-line-items", "arabic-frequently-purchased-procurement-items"],
)
def test_common_purchased_item_phrasings_are_classified_deterministically(
    monkeypatch,
    question,
):
    calls, clients = _install_fake_ollama(
        monkeypatch,
        content='{"intent":"overview"}',
    )

    plan, source = planner.plan_question(question)

    assert plan == {"intent": "top_line_items"}
    assert source == "rules"
    assert calls == []
    assert clients == []
