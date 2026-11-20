import pytest

from backend.api.conversation_memory import ConversationStore


class FakeClock:
    def __init__(self):
        self.value = 100.0

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


def test_new_conversation_gets_unique_id():
    store = ConversationStore()

    first_id, first_context, first_reset = store.open()
    second_id, second_context, second_reset = store.open()

    assert first_id != second_id
    assert first_context is None
    assert second_context is None
    assert first_reset is False
    assert second_reset is False


def test_existing_conversation_keeps_same_id():
    store = ConversationStore()

    conversation_id, _, _ = store.open()
    reopened_id, context, reset = store.open(conversation_id)

    assert reopened_id == conversation_id
    assert context is None
    assert reset is False


def test_unknown_conversation_id_creates_new_session():
    store = ConversationStore()

    new_id, context, reset = store.open(
        "00000000-0000-0000-0000-000000000001"
    )

    assert new_id != "00000000-0000-0000-0000-000000000001"
    assert context is None
    assert reset is True


def test_peek_does_not_create_new_or_unknown_sessions():
    store = ConversationStore()

    assert store.peek() == (None, False)
    assert store.session_count() == 0

    unknown_id = "00000000-0000-0000-0000-000000000001"

    assert store.peek(unknown_id) == (None, True)
    assert store.session_count() == 0


def test_peek_returns_context_without_refreshing_session_ttl():
    clock = FakeClock()
    store = ConversationStore(ttl_seconds=30, clock=clock)

    conversation_id, _, _ = store.open()

    context = {
        "type": "quarter",
        "year": 2015,
        "quarter": 2,
    }

    store.record(
        conversation_id,
        "Which quarter had the highest spending?",
        "Q2 2015.",
        "highest_spending_quarter",
        active_context=context,
    )

    clock.advance(29)

    assert store.peek(conversation_id) == (context, False)
    assert store.session_count() == 1

    clock.advance(1)

    assert store.peek(conversation_id) == (None, True)
    assert store.session_count() == 0


def test_record_exchange_creates_and_replaces_sessions_atomically():
    store = ConversationStore(max_sessions=2)

    context = {
        "type": "quarter",
        "year": 2015,
        "quarter": 2,
    }

    conversation_id, turn_count, reset = store.record_exchange(
        None,
        "Which quarter had the highest spending?",
        "Q2 2015.",
        "highest_spending_quarter",
        active_context=context,
    )

    assert turn_count == 1
    assert reset is False
    assert store.peek(conversation_id) == (context, False)

    same_id, turn_count, reset = store.record_exchange(
        conversation_id,
        "How many orders were there?",
        "There were 5 orders.",
        "quarter_details",
        active_context=context,
    )

    assert same_id == conversation_id
    assert turn_count == 2
    assert reset is False

    unknown_id = "00000000-0000-0000-0000-000000000099"

    replacement_id, turn_count, reset = store.record_exchange(
        unknown_id,
        "Show the overview.",
        "Overview returned.",
        "overview",
        clear_context=True,
    )

    assert replacement_id != unknown_id
    assert replacement_id != conversation_id
    assert turn_count == 1
    assert reset is True
    assert store.peek(replacement_id) == (None, False)


def test_context_and_messages_are_retained():
    store = ConversationStore()

    conversation_id, _, _ = store.open()

    context = {
        "type": "quarter",
        "year": 2015,
        "quarter": 2,
    }

    turn_count = store.record(
        conversation_id,
        question="Which quarter had the highest spending?",
        answer="Q2 2015.",
        intent="highest_spending_quarter",
        active_context=context,
    )

    reopened_id, restored_context, reset = store.open(conversation_id)

    assert reopened_id == conversation_id
    assert reset is False
    assert turn_count == 1
    assert restored_context == context

    messages = store.get_messages(conversation_id)

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["intent"] == "highest_spending_quarter"


def test_active_context_can_be_cleared():
    store = ConversationStore()

    conversation_id, _, _ = store.open()

    store.record(
        conversation_id,
        "Which quarter had the highest spending?",
        "Q2 2015.",
        "highest_spending_quarter",
        active_context={"type": "quarter", "year": 2015, "quarter": 2},
    )

    store.record(
        conversation_id,
        "Show the overall procurement overview.",
        "Overview returned.",
        "overview",
        clear_context=True,
    )

    _, context, _ = store.open(conversation_id)

    assert context is None


def test_message_history_is_bounded():
    store = ConversationStore(max_messages=4)

    conversation_id, _, _ = store.open()

    for index in range(3):
        store.record(
            conversation_id,
            f"Question {index}",
            f"Answer {index}",
            "overview",
        )

    messages = store.get_messages(conversation_id)

    assert len(messages) == 4
    assert messages[0]["content"] == "Question 1"
    assert messages[-1]["content"] == "Answer 2"


def test_conversations_are_isolated():
    store = ConversationStore()

    first_id, _, _ = store.open()
    second_id, _, _ = store.open()

    store.record(
        first_id,
        "First question",
        "First answer",
        "overview",
        active_context={"type": "quarter", "year": 2015, "quarter": 2},
    )

    _, first_context, _ = store.open(first_id)
    _, second_context, _ = store.open(second_id)

    assert first_context is not None
    assert second_context is None
    assert store.get_messages(second_id) == []


def test_expired_conversation_gets_new_id():
    clock = FakeClock()

    store = ConversationStore(
        ttl_seconds=30,
        clock=clock,
    )

    old_id, _, _ = store.open()

    clock.advance(31)

    new_id, context, reset = store.open(old_id)

    assert new_id != old_id
    assert context is None
    assert reset is True
    assert store.session_count() == 1


def test_session_limit_evicts_least_recently_used():
    clock = FakeClock()

    store = ConversationStore(
        max_sessions=2,
        clock=clock,
    )

    first_id, _, _ = store.open()

    clock.advance(1)
    second_id, _, _ = store.open()

    clock.advance(1)
    store.open(first_id)

    third_id, _, _ = store.open()

    assert store.session_count() == 2

    reopened_second, _, second_reset = store.open(second_id)

    assert second_reset is True
    assert reopened_second != second_id

    assert store.session_count() == 2


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"ttl_seconds": 0}, "ttl_seconds"),
        ({"max_sessions": 0}, "max_sessions"),
        ({"max_messages": 1}, "max_messages"),
    ],
)
def test_invalid_store_limits_are_rejected(kwargs, message):
    with pytest.raises(ValueError, match=message):
        ConversationStore(**kwargs)

def test_explainability_is_retained_and_defensively_copied():
    store = ConversationStore()
    explanation = {
        "evidence": [{"metric": "orders", "value": 7}],
        "limitations": ["Illustrative limitation."],
    }

    conversation_id, turn_count, reset = store.record_exchange(
        None,
        "How many orders?",
        "There were 7 orders.",
        "orders_by_date",
        explainability=explanation,
    )

    assert turn_count == 1
    assert reset is False

    explanation["evidence"][0]["value"] = 99
    messages = store.get_messages(conversation_id)
    assert messages[-1]["explainability"]["evidence"][0]["value"] == 7

    messages[-1]["explainability"]["evidence"][0]["value"] = 1
    assert store.get_messages(conversation_id)[-1]["explainability"]["evidence"][0]["value"] == 7
