from typing import Any

from backend.data_access import ProcurementDataAccess


class ProcurementDatabaseSchema:
    """Provides procurement database schema inspection services."""

    def __init__(self, data_access: ProcurementDataAccess = None):
        self.data_access = data_access or ProcurementDataAccess()
        self._owns_connection = data_access is None

    def connect(self) -> bool:
        return self.data_access.connect()

    def close(self) -> None:
        if self._owns_connection:
            self.data_access.close()

    def get_collection_name(self) -> str:
        return self.data_access.collection.name

    def get_database_name(self) -> str:
        return self.data_access.database.name

    def get_total_records(self) -> int:
        return self.data_access.get_total_records()

    def get_sample_records(self, limit: int = 5) -> list[dict]:
        if limit < 1:
            raise ValueError("Limit must be greater than zero.")

        return self.data_access.find_many(limit=limit)

    def get_field_names(self, sample_size: int = 100) -> list[str]:
        if sample_size < 1:
            raise ValueError("Sample size must be greater than zero.")

        records = self.data_access.find_many(limit=sample_size)

        fields = set()

        for record in records:
            fields.update(record.keys())

        return sorted(fields)

    def get_field_types(self, sample_size: int = 100) -> dict:
        if sample_size < 1:
            raise ValueError("Sample size must be greater than zero.")

        records = self.data_access.find_many(limit=sample_size)

        field_types = {}

        for record in records:
            for field, value in record.items():
                value_type = type(value).__name__

                field_types.setdefault(field, set()).add(value_type)

        return {
            field: sorted(types)
            for field, types in field_types.items()
        }

    def get_null_counts(self, sample_size: int = 1000) -> dict:
        if sample_size < 1:
            raise ValueError("Sample size must be greater than zero.")

        records = self.data_access.find_many(limit=sample_size)

        null_counts = {}

        for record in records:
            for field, value in record.items():
                if value is None:
                    null_counts[field] = null_counts.get(field, 0) + 1

        return null_counts

    def get_field_statistics(self, field: str) -> dict:
        if not field or field.startswith("$"):
            raise ValueError("Invalid field name.")

        pipeline = [
            {
                "$group": {
                    "_id": None,
                    "total": {"$sum": 1},
                    "null_count": {
                        "$sum": {
                            "$cond": [
                                {"$eq": [f"${field}", None]},
                                1,
                                0,
                            ]
                        }
                    },
                    "distinct_values": {
                        "$addToSet": f"${field}"
                    },
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "total": 1,
                    "null_count": 1,
                    "distinct_count": {
                        "$size": "$distinct_values"
                    },
                }
            },
        ]

        results = self.data_access.aggregate(pipeline)

        if not results:
            return {
                "total": 0,
                "null_count": 0,
                "distinct_count": 0,
            }

        return results[0]

    def get_schema_summary(self) -> dict:
        total_records = self.get_total_records()

        return {
            "database": self.get_database_name(),
            "collection": self.get_collection_name(),
            "total_records": total_records,
            "fields": self.get_field_names(),
            "field_types": self.get_field_types(),
        }
