"""Temporary, bounded conversational memory for RUSHD AI."""

from copy import deepcopy
from threading import RLock
from time import monotonic
from typing import Any, Callable, Optional
from uuid import UUID, uuid4


class ConversationStore:
    """Thread-safe in-memory conversation store with bounded retention."""

    def __init__(
        self,
        ttl_seconds: int = 1800,
        max_sessions: int = 500,
        max_messages: int = 20,
        clock: Callable[[], float] = monotonic,
    ):
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive.")

        if max_sessions <= 0:
            raise ValueError("max_sessions must be positive.")

        if max_messages < 2:
            raise ValueError("max_messages must be at least 2.")

        self.ttl_seconds = ttl_seconds
        self.max_sessions = max_sessions
        self.max_messages = max_messages
        self._clock = clock
        self._lock = RLock()
        self._sessions: dict[str, dict[str, Any]] = {}

    def _purge_expired(self, now: float) -> None:
        expired = [
            conversation_id
            for conversation_id, session in self._sessions.items()
            if now - session["last_seen"] >= self.ttl_seconds
        ]

        for conversation_id in expired:
            del self._sessions[conversation_id]

    def _create_session(self, now: float) -> str:
        if len(self._sessions) >= self.max_sessions:
            oldest_id = min(
                self._sessions,
                key=lambda key: self._sessions[key]["last_seen"],
            )
            del self._sessions[oldest_id]

        conversation_id = str(uuid4())

        self._sessions[conversation_id] = {
            "created_at": now,
            "last_seen": now,
            "messages": [],
            "active_context": None,
        }

        return conversation_id

    def open(
        self,
        conversation_id: Optional[UUID | str] = None,
    ) -> tuple[str, Optional[dict[str, Any]], bool]:
        """
        Open an existing session or create a new one.

        Returns:
            conversation_id,
            a copy of the active analytical context,
            whether an unknown or expired ID was replaced.
        """
        now = self._clock()

        requested_id = (
            str(conversation_id) if conversation_id is not None else None
        )

        with self._lock:
            self._purge_expired(now)

            session = (
                self._sessions.get(requested_id)
                if requested_id is not None
                else None
            )

            reset = requested_id is not None and session is None

            if session is None:
                actual_id = self._create_session(now)
                session = self._sessions[actual_id]
            else:
                actual_id = requested_id

            session["last_seen"] = now

            context = session["active_context"]

            return (
                actual_id,
                dict(context) if context is not None else None,
                reset,
            )

    def peek(
        self,
        conversation_id: Optional[UUID | str] = None,
    ) -> tuple[Optional[dict[str, Any]], bool]:
        """
        Inspect an existing conversation without creating or refreshing it.

        Returns:
            a copy of the active analytical context,
            whether a supplied ID is unknown or expired.
        """
        requested_id = (
            str(conversation_id) if conversation_id is not None else None
        )
        now = self._clock()

        with self._lock:
            self._purge_expired(now)

            if requested_id is None:
                return None, False

            session = self._sessions.get(requested_id)

            if session is None:
                return None, True

            context = session["active_context"]

            return (
                dict(context) if context is not None else None,
                False,
            )

    def _record_in_session(
        self,
        session: dict[str, Any],
        question: str,
        answer: str,
        intent: str,
        active_context: Optional[dict[str, Any]],
        clear_context: bool,
        now: float,
        explainability: Optional[dict[str, Any]],
    ) -> int:
        """Append a successful exchange while the store lock is held."""
        assistant_message = {
            "role": "assistant",
            "content": answer,
            "intent": intent,
        }
        if explainability is not None:
            assistant_message["explainability"] = deepcopy(explainability)

        session["messages"].extend([
            {
                "role": "user",
                "content": question,
            },
            assistant_message,
        ])

        if len(session["messages"]) > self.max_messages:
            session["messages"] = session["messages"][
                -self.max_messages:
            ]

        if active_context is not None:
            session["active_context"] = dict(active_context)
        elif clear_context:
            session["active_context"] = None

        session["last_seen"] = now

        return len(session["messages"]) // 2

    def record(
        self,
        conversation_id: UUID | str,
        question: str,
        answer: str,
        intent: str,
        active_context: Optional[dict[str, Any]] = None,
        clear_context: bool = False,
        explainability: Optional[dict[str, Any]] = None,
    ) -> int:
        """Record one successful user/assistant exchange."""
        key = str(conversation_id)
        now = self._clock()

        with self._lock:
            session = self._sessions.get(key)

            if session is None:
                raise KeyError("Conversation session is missing or expired.")

            return self._record_in_session(
                session,
                question,
                answer,
                intent,
                active_context,
                clear_context,
                now,
                explainability,
            )

    def record_exchange(
        self,
        conversation_id: Optional[UUID | str],
        question: str,
        answer: str,
        intent: str,
        active_context: Optional[dict[str, Any]] = None,
        clear_context: bool = False,
        explainability: Optional[dict[str, Any]] = None,
    ) -> tuple[str, int, bool]:
        """
        Atomically open/create a session and record a successful exchange.

        Returns:
            the actual conversation ID,
            the resulting turn count,
            whether an unknown or expired ID was replaced.
        """
        now = self._clock()
        requested_id = (
            str(conversation_id) if conversation_id is not None else None
        )

        with self._lock:
            self._purge_expired(now)

            session = (
                self._sessions.get(requested_id)
                if requested_id is not None
                else None
            )

            reset = requested_id is not None and session is None

            if session is None:
                actual_id = self._create_session(now)
                session = self._sessions[actual_id]
            else:
                actual_id = requested_id

            turn_count = self._record_in_session(
                session,
                question,
                answer,
                intent,
                active_context,
                clear_context,
                now,
                explainability,
            )

            return actual_id, turn_count, reset

    def get_messages(
        self,
        conversation_id: UUID | str,
    ) -> list[dict[str, Any]]:
        """Return a defensive copy of the retained conversation history."""
        key = str(conversation_id)
        now = self._clock()

        with self._lock:
            self._purge_expired(now)

            session = self._sessions.get(key)

            if session is None:
                return []

            return deepcopy(session["messages"])

    def session_count(self) -> int:
        """Return the number of currently active sessions."""
        with self._lock:
            self._purge_expired(self._clock())
            return len(self._sessions)


conversation_store = ConversationStore()