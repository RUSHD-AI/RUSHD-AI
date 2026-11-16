from typing import Optional

from backend.backend.data_access import ProcurementDataAccess


class ProcurementQueryService:
    """Provides procurement search, filtering, and retrieval services."""

    def __init__(self, data_access: Optional[ProcurementDataAccess] = None):
        self.data_access = data_access or ProcurementDataAccess()
        self._owns_connection = data_access is None

    def connect(self) -> bool:
        """Establish database connection."""
        return self.data_access.connect()

    def close(self) -> None:
        """Close database connection if owned by this service."""
        if self._owns_connection:
            self.data_access.close()

    def search(
        self,
        filters: Optional[dict] = None,
        limit: int = 100,
        skip: int = 0,
        sort: Optional[list] = None,
        projection: Optional[dict] = None,
    ) -> list[dict]:
        """Search procurement records."""
        return self.data_access.find_many(
            filters=filters,
            projection=projection,
            limit=limit,
            skip=skip,
            sort=sort,
        )

    def get_by_id(self, record_id) -> Optional[dict]:
        """Retrieve a procurement record by ID."""
        return self.data_access.find_by_id(record_id)

    def get_first_match(
        self,
        filters: dict,
        projection: Optional[dict] = None,
    ) -> Optional[dict]:
        """Retrieve the first matching procurement record."""
        return self.data_access.find_one(
            filters=filters,
            projection=projection,
        )

    def count(self, filters: Optional[dict] = None) -> int:
        """Count matching records."""
        return self.data_access.count_records(filters)

    def get_distinct_values(
        self,
        field: str,
        filters: Optional[dict] = None,
    ) -> list:
        """Retrieve distinct values for a field."""
        return self.data_access.distinct(field=field, filters=filters)

    def execute_aggregation(self, pipeline: list[dict]) -> list[dict]:
        """Execute a procurement aggregation pipeline."""
        return self.data_access.aggregate(pipeline)

    def get_total_records(self) -> int:
        """Return total procurement record count."""
        return self.data_access.get_total_records()
