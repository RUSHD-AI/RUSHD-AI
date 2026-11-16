

from typing import Any, Optional

from backend.data_access import ProcurementDataAccess
from backend.procurement_query_service import ProcurementQueryService
from backend.backend.financial_analysis import ProcurementFinancialAnalysis
from backend.backend.database_analytics import ProcurementDatabaseAnalytics
from backend.backend.ai_data_retrieval import ProcurementAIDataRetrieval
from backend.backend.database_filters import ProcurementDatabaseFilters
from backend.backend.database_schema import ProcurementDatabaseSchema


class ProcurementDatabaseService:
    """Central database service for the AI Procurement Assistant."""

    def __init__(self):
        self.data_access = ProcurementDataAccess()

        self.query_service = ProcurementQueryService(
            data_access=self.data_access
        )

        self.financial_analysis = ProcurementFinancialAnalysis(
            data_access=self.data_access
        )

        self.analytics = ProcurementDatabaseAnalytics(
            data_access=self.data_access
        )

        self.ai_retrieval = ProcurementAIDataRetrieval(
            data_access=self.data_access
        )

        self.schema = ProcurementDatabaseSchema(
            data_access=self.data_access
        )

        self.filters = ProcurementDatabaseFilters()

    # CONNECTION

    def connect(self) -> bool:
        return self.data_access.connect()

    def close(self) -> None:
        self.data_access.close()

    # BASIC DATABASE OPERATIONS

    def get_total_records(self) -> int:
        return self.data_access.get_total_records()

    def search(
        self,
        filters: Optional[dict] = None,
        limit: int = 100,
        skip: int = 0,
        sort: Optional[list] = None,
    ) -> list[dict]:
        return self.query_service.search(
            filters=filters,
            limit=limit,
            skip=skip,
            sort=sort,
        )

    def count(self, filters: Optional[dict] = None) -> int:
        return self.query_service.count(filters)

    def get_record(self, record_id: Any) -> Optional[dict]:
        return self.query_service.get_by_id(record_id)

    # FINANCIAL ANALYSIS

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

    def get_total_spending(
        self,
        filters: Optional[dict] = None,
    ) -> dict:
        return self.financial_analysis.total_spending(filters)

    def get_average_transaction_value(
        self,
        filters: Optional[dict] = None,
    ) -> dict:
        return self.financial_analysis.average_transaction_value(filters)

    # DATABASE ANALYTICS

    def get_analytics_summary(
        self,
        filters: Optional[dict] = None,
    ) -> dict:
        return self.analytics.get_analytics_summary(filters)

    def get_monthly_analytics(
        self,
        year: Optional[int] = None,
        filters: Optional[dict] = None,
    ) -> list[dict]:
        return self.analytics.get_monthly_analytics(
            year=year,
            filters=filters,
        )

    def get_yearly_analytics(
        self,
        filters: Optional[dict] = None,
    ) -> list[dict]:
        return self.analytics.get_yearly_analytics(filters)

    def compare_groups(
        self,
        field: str,
        filters: Optional[dict] = None,
        limit: int = 20,
    ) -> list[dict]:
        return self.analytics.compare_groups(
            field=field,
            filters=filters,
            limit=limit,
        )

    def get_top_records(
        self,
        limit: int = 10,
        filters: Optional[dict] = None,
    ) -> list[dict]:
        return self.analytics.get_top_records(
            limit=limit,
            filters=filters,
        )

    def get_grouped_analytics(
        self,
        field: str,
        filters: Optional[dict] = None,
        limit: int = 100,
    ) -> list[dict]:
        return self.analytics.group_by(
            field=field,
            filters=filters,
            limit=limit,
        )

    def get_financial_metrics(
        self,
        filters: Optional[dict] = None,
        amount_field: str = "_AMOUNT",
    ) -> dict:
        return self.analytics.calculate_metrics(
            filters=filters,
            amount_field=amount_field,
        )

    def get_yearly_financial_metrics(
        self,
        filters: Optional[dict] = None,
        date_field: str = "_DATE",
        amount_field: str = "_AMOUNT",
    ) -> list[dict]:
        return self.analytics.calculate_yearly_metrics(
            filters=filters,
            date_field=date_field,
            amount_field=amount_field,
        )

    def get_monthly_financial_metrics(
        self,
        filters: Optional[dict] = None,
        date_field: str = "_DATE",
        amount_field: str = "_AMOUNT",
    ) -> list[dict]:
        return self.analytics.calculate_monthly_metrics(
            filters=filters,
            date_field=date_field,
            amount_field=amount_field,
        )

    def get_distinct_count(
        self,
        field: str,
        filters: Optional[dict] = None,
    ) -> int:
        return self.analytics.get_distinct_count(
            field=field,
            filters=filters,
        )

    # AI DATA RETRIEVAL

    def get_ai_context(
        self,
        filters: Optional[dict] = None,
    ) -> dict:
        return self.ai_retrieval.get_ai_context(filters)

    # FILTER MANAGEMENT

    def build_filter(
        self,
        field: str,
        operator: str,
        value: Any,
    ) -> dict:
        self.filters.reset()

        return (
            self.filters
            .add_condition(field, operator, value)
            .get_filters()
        )

    # AGGREGATION

    def execute_aggregation(
        self,
        pipeline: list[dict],
    ) -> list[dict]:
        return self.data_access.aggregate(pipeline)

    # DATABASE SCHEMA

    def get_schema_summary(self) -> dict:
        return self.schema.get_schema_summary()

    # DATABASE STATUS

    def get_database_status(self) -> dict:
        connected = (
            self.data_access.client is not None
            and self.data_access.database is not None
            and self.data_access.collection is not None
        )

        return {
            "connected": connected,
            "database": (
                self.data_access.database.name
                if self.data_access.database is not None
                else None
            ),
            "collection": (
                self.data_access.collection.name
                if self.data_access.collection is not None
                else None
            ),
            "total_records": (
                self.get_total_records() if connected else 0
            ),
        }

    # CONTEXT MANAGEMENT

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False
