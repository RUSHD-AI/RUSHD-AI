from typing import Any, Optional


class ProcurementDatabaseFilters:
    """Builds MongoDB filters for procurement data queries."""

    ALLOWED_OPERATORS = {
        "eq": "$eq",
        "ne": "$ne",
        "gt": "$gt",
        "gte": "$gte",
        "lt": "$lt",
        "lte": "$lte",
        "in": "$in",
        "nin": "$nin",
        "exists": "$exists",
        "regex": "$regex",
    }

    def __init__(self):
        self.filters = {}

    def reset(self) -> None:
        self.filters = {}

    def add_condition(
        self,
        field: str,
        operator: str,
        value: Any,
    ) -> "ProcurementDatabaseFilters":

        if not field or field.startswith("$"):
            raise ValueError("Invalid field name.")

        if operator not in self.ALLOWED_OPERATORS:
            raise ValueError(f"Unsupported operator: {operator}")

        mongo_operator = self.ALLOWED_OPERATORS[operator]

        if operator in {"in", "nin"} and not isinstance(
            value, (list, tuple, set)
        ):
            raise ValueError(f"{operator} requires a list of values.")

        if operator == "exists" and not isinstance(value, bool):
            raise ValueError("exists requires a boolean value.")

        condition = {mongo_operator: list(value) if isinstance(value, set) else value}

        if field in self.filters:
            existing = self.filters[field]

            if not isinstance(existing, dict):
                self.filters[field] = {"$eq": existing}

            self.filters[field].update(condition)
        else:
            self.filters[field] = condition

        return self

    def add_text_search(
        self,
        search_text: str,
    ) -> "ProcurementDatabaseFilters":

        if search_text and search_text.strip():
            self.filters["$text"] = {
                "$search": search_text.strip()
            }

        return self

    def add_date_range(
        self,
        field: str,
        start_date: Optional[Any] = None,
        end_date: Optional[Any] = None,
    ) -> "ProcurementDatabaseFilters":

        if not field or field.startswith("$"):
            raise ValueError("Invalid date field.")

        date_condition = {}

        if start_date is not None:
            date_condition["$gte"] = start_date

        if end_date is not None:
            date_condition["$lte"] = end_date

        if date_condition:
            self.filters[field] = date_condition

        return self

    def add_multiple_conditions(
        self,
        conditions: list[dict],
    ) -> "ProcurementDatabaseFilters":

        for condition in conditions:
            self.add_condition(
                field=condition["field"],
                operator=condition["operator"],
                value=condition["value"],
            )

        return self

    def add_or_conditions(
        self,
        conditions: list[dict],
    ) -> "ProcurementDatabaseFilters":

        or_conditions = []

        for condition in conditions:
            field = condition["field"]
            operator = condition["operator"]
            value = condition["value"]

            if not field or field.startswith("$"):
                raise ValueError("Invalid field name.")

            if operator not in self.ALLOWED_OPERATORS:
                raise ValueError(f"Unsupported operator: {operator}")

            mongo_operator = self.ALLOWED_OPERATORS[operator]

            or_conditions.append({
                field: {mongo_operator: value}
            })

        if or_conditions:
            self.filters["$or"] = or_conditions

        return self

    def get_filters(self) -> dict:
        return self.filters.copy()

    def is_empty(self) -> bool:
        return not bool(self.filters)