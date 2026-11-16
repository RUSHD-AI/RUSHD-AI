from typing import Optional

from backend.data_access import ProcurementDataAccess


class ProcurementFinancialAnalysis:
    """Provides financial analysis services for procurement data."""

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

    def total_spending(self, filters: Optional[dict] = None) -> dict:
        pipeline = [
            {"$match": filters or {}},
            {
                "$group": {
                    "_id": None,
                    "total_spending": {
                        "$sum": "$_AMOUNT"
                    },
                    "transaction_count": {"$sum": 1},
                }
            },
        ]

        results = self.data_access.aggregate(pipeline)

        if not results:
            return {
                "total_spending": 0,
                "transaction_count": 0,
            }

        return {
            "total_spending": results[0]["total_spending"],
            "transaction_count": results[0]["transaction_count"],
        }

    def spending_by(
        self,
        field: str,
        filters: Optional[dict] = None,
        limit: int = 20,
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
                    "total_spending": {"$sum": "$_AMOUNT"},
                    "transaction_count": {"$sum": 1},
                }
            },
            {"$sort": {"total_spending": -1}},
            {"$limit": limit},
        ]

        return self.data_access.aggregate(pipeline)

    def spending_by_year(
        self,
        filters: Optional[dict] = None,
    ) -> list[dict]:

        pipeline = [
            {"$match": filters or {}},
            {
                "$group": {
                    "_id": {"$year": "$_DATE"},
                    "total_spending": {"$sum": "$_AMOUNT"},
                    "transaction_count": {"$sum": 1},
                }
            },
            {"$sort": {"_id": 1}},
        ]

        return self.data_access.aggregate(pipeline)

    def average_transaction_value(
        self,
        filters: Optional[dict] = None,
    ) -> dict:

        pipeline = [
            {"$match": filters or {}},
            {
                "$group": {
                    "_id": None,
                    "average_amount": {"$avg": "$_AMOUNT"},
                    "transaction_count": {"$sum": 1},
                }
            },
        ]

        results = self.data_access.aggregate(pipeline)

        if not results:
            return {
                "average_amount": 0,
                "transaction_count": 0,
            }

        return {
            "average_amount": results[0]["average_amount"],
            "transaction_count": results[0]["transaction_count"],
        }

    def largest_purchases(
        self,
        filters: Optional[dict] = None,
        limit: int = 10,
    ) -> list[dict]:

        if limit < 1:
            raise ValueError("Limit must be greater than zero.")

        pipeline = [
            {"$match": filters or {}},
            {"$sort": {"_AMOUNT": -1}},
            {"$limit": limit},
        ]

        return self.data_access.aggregate(pipeline)

    def spending_summary(
        self,
        filters: Optional[dict] = None,
    ) -> dict:

        total = self.total_spending(filters)
        average = self.average_transaction_value(filters)

        return {
            "total_spending": total["total_spending"],
            "transaction_count": total["transaction_count"],
            "average_transaction_value": average["average_amount"],
        }
