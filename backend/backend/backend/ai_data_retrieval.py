from typing import Any, Optional

from backend.data_access import ProcurementDataAccess
from backend.backend.financial_analysis import ProcurementFinancialAnalysis


class ProcurementAIDataRetrieval:
    """Provides structured procurement data retrieval for AI services."""

    def __init__(
        self,
        data_access: Optional[ProcurementDataAccess] = None,
    ):
        self.data_access = data_access or ProcurementDataAccess()
        self._owns_connection = data_access is None

        self.financial_analysis = ProcurementFinancialAnalysis(
            data_access=self.data_access
        )

    def connect(self) -> bool:
        return self.data_access.connect()

    def close(self) -> None:
        if self._owns_connection:
            self.data_access.close()

    def get_total_records(self) -> int:
        return self.data_access.get_total_records()

    def search_records(
        self,
        filters: Optional[dict] = None,
        limit: int = 100,
        skip: int = 0,
        sort: Optional[list] = None,
    ) -> list[dict]:
        return self.data_access.find_many(
            filters=filters,
            limit=limit,
            skip=skip,
            sort=sort,
        )

    def get_record_by_id(self, record_id: Any) -> Optional[dict]:
        return self.data_access.find_by_id(record_id)

    def get_distinct_values(
        self,
        field: str,
        filters: Optional[dict] = None,
    ) -> list:
        return self.data_access.distinct(field, filters)

    def get_spending_summary(
        self,
        filters: Optional[dict] = None,
    ) -> dict:
        return self.financial_analysis.spending_summary(filters)

    def get_spending_by(
        self,
        field: str,
        filters: Optional[dict] = None,
        limit: int = 20,
    ) -> list[dict]:
        return self.financial_analysis.spending_by(
            field=field,
            filters=filters,
            limit=limit,
        )

    def get_yearly_spending(
        self,
        filters: Optional[dict] = None,
    ) -> list[dict]:
        return self.financial_analysis.spending_by_year(filters)

    def get_largest_purchases(
        self,
        filters: Optional[dict] = None,
        limit: int = 10,
    ) -> list[dict]:
        return self.financial_analysis.largest_purchases(
            filters=filters,
            limit=limit,
        )

    def get_average_transaction_value(
        self,
        filters: Optional[dict] = None,
    ) -> dict:
        return self.financial_analysis.average_transaction_value(
            filters
        )

    def execute_aggregation(
        self,
        pipeline: list[dict],
    ) -> list[dict]:
        return self.data_access.aggregate(pipeline)

    def get_ai_context(
        self,
        filters: Optional[dict] = None,
    ) -> dict:
        """Build a structured context for downstream AI processing."""

        return {
            "dataset": "California Large Purchases Dataset",
            "total_records": self.get_total_records(),
            "spending_summary": self.get_spending_summary(filters),
            "yearly_spending": self.get_yearly_spending(filters),
            "largest_purchases": self.get_largest_purchases(
                filters=filters,
                limit=10,
            ),
        }
