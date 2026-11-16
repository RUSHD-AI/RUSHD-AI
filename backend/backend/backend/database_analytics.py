from typing import Any, Optional

from backend.data_access import ProcurementDataAccess


class ProcurementDatabaseAnalytics:
    """Provides analytical aggregation services for procurement data."""

    def __init__(
        self,
        data_access: Optional[ProcurementDataAccess] = None,
    ):
        self.data_access = data_access or ProcurementDataAccess()
        self._owns_connection = data_access is None

    def connect(self) -> bool:
        return self.data_access.connect()

    def close(self) -> None:
        if self._owns_connection:
            self.data_access.close()

    def group_by(
        self,
        field: str,
        filters: Optional[dict] = None,
        limit: int = 100,
    ) -> list[dict]:

        if not field or field.startswith("$"):
            raise ValueError("Invalid grouping field.")

        if limit < 1:
            raise ValueError("Limit must be greater than zero.")

        pipeline = [
            {"$match": filters or {}},
            {
                "$group": {
                    "_id": f"${field}",
                    "record_count": {"$sum": 1},
                }
            },
            {"$sort": {"record_count": -1}},
            {"$limit": limit},
        ]

        return self.data_access.aggregate(pipeline)

    def calculate_metrics(
        self,
        filters: Optional[dict] = None,
        amount_field: str = "_AMOUNT",
    ) -> dict:

        if not amount_field or amount_field.startswith("$"):
            raise ValueError("Invalid amount field.")

        pipeline = [
            {"$match": filters or {}},
            {
                "$group": {
                    "_id": None,
                    "total_amount": {"$sum": f"${amount_field}"},
                    "average_amount": {"$avg": f"${amount_field}"},
                    "minimum_amount": {"$min": f"${amount_field}"},
                    "maximum_amount": {"$max": f"${amount_field}"},
                    "record_count": {"$sum": 1},
                }
            },
        ]

        results = self.data_access.aggregate(pipeline)

        if not results:
            return {
                "total_amount": 0,
                "average_amount": 0,
                "minimum_amount": 0,
                "maximum_amount": 0,
                "record_count": 0,
            }

        result = results[0]
        result.pop("_id", None)

        return result

    def calculate_yearly_metrics(
        self,
        filters: Optional[dict] = None,
        date_field: str = "_DATE",
        amount_field: str = "_AMOUNT",
    ) -> list[dict]:

        if not date_field or date_field.startswith("$"):
            raise ValueError("Invalid date field.")

        if not amount_field or amount_field.startswith("$"):
            raise ValueError("Invalid amount field.")

        pipeline = [
            {"$match": filters or {}},
            {
                "$group": {
                    "_id": {"$year": f"${date_field}"},
                    "total_amount": {"$sum": f"${amount_field}"},
                    "average_amount": {"$avg": f"${amount_field}"},
                    "record_count": {"$sum": 1},
                }
            },
            {"$sort": {"_id": 1}},
        ]

        return self.data_access.aggregate(pipeline)

    def calculate_monthly_metrics(
        self,
        filters: Optional[dict] = None,
        date_field: str = "_DATE",
        amount_field: str = "_AMOUNT",
    ) -> list[dict]:

        if not date_field or date_field.startswith("$"):
            raise ValueError("Invalid date field.")

        if not amount_field or amount_field.startswith("$"):
            raise ValueError("Invalid amount field.")

        pipeline = [
            {"$match": filters or {}},
            {
                "$group": {
                    "_id": {
                        "year": {"$year": f"${date_field}"},
                        "month": {"$month": f"${date_field}"},
                    },
                    "total_amount": {"$sum": f"${amount_field}"},
                    "record_count": {"$sum": 1},
                }
            },
            {"$sort": {"_id.year": 1, "_id.month": 1}},
        ]

        return self.data_access.aggregate(pipeline)

    def compare_groups(
        self,
        field: str,
        filters: Optional[dict] = None,
        amount_field: str = "_AMOUNT",
        limit: int = 20,
    ) -> list[dict]:

        if not field or field.startswith("$"):
            raise ValueError("Invalid grouping field.")

        if not amount_field or amount_field.startswith("$"):
            raise ValueError("Invalid amount field.")

        if limit < 1:
            raise ValueError("Limit must be greater than zero.")

        pipeline = [
            {"$match": filters or {}},
            {
                "$group": {
                    "_id": f"${field}",
                    "total_amount": {"$sum": f"${amount_field}"},
                    "average_amount": {"$avg": f"${amount_field}"},
                    "record_count": {"$sum": 1},
                }
            },
            {"$sort": {"total_amount": -1}},
            {"$limit": limit},
        ]

        return self.data_access.aggregate(pipeline)

    def get_top_records(
        self,
        amount_field: str = "_AMOUNT",
        filters: Optional[dict] = None,
        limit: int = 10,
    ) -> list[dict]:

        if not amount_field or amount_field.startswith("$"):
            raise ValueError("Invalid amount field.")

        if limit < 1:
            raise ValueError("Limit must be greater than zero.")

        pipeline = [
            {"$match": filters or {}},
            {"$sort": {amount_field: -1}},
            {"$limit": limit},
        ]

        return self.data_access.aggregate(pipeline)

    def get_distinct_count(
        self,
        field: str,
        filters: Optional[dict] = None,
    ) -> int:

        values = self.data_access.distinct(
            field=field,
            filters=filters,
        )

        return len(values)
