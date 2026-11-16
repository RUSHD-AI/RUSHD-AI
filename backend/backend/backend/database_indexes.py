from typing import Optional

from pymongo import ASCENDING, DESCENDING, TEXT
from pymongo.errors import PyMongoError

from backend.data_access import ProcurementDataAccess


class ProcurementDatabaseIndexes:
    """Manages MongoDB indexes for procurement data."""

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

    def create_index(
        self,
        field: str,
        direction: int = ASCENDING,
        unique: bool = False,
        name: Optional[str] = None,
    ) -> str:
        if not field or field.startswith("$"):
            raise ValueError("Invalid index field.")

        if direction not in (ASCENDING, DESCENDING, TEXT):
            raise ValueError("Unsupported index direction.")

        return self.data_access._get_collection().create_index(
            [(field, direction)],
            unique=unique,
            name=name,
        )

    def create_compound_index(
        self,
        fields: list[tuple[str, int]],
        name: Optional[str] = None,
    ) -> str:
        if not fields:
            raise ValueError("At least one index field is required.")

        for field, direction in fields:
            if not field or field.startswith("$"):
                raise ValueError("Invalid index field.")

            if direction not in (ASCENDING, DESCENDING):
                raise ValueError("Invalid compound index direction.")

        return self.data_access._get_collection().create_index(
            fields,
            name=name,
        )

    def create_procurement_indexes(self) -> list[str]:
        """Create non-unique indexes for common procurement queries."""

        indexes = [
            ("_DATE", ASCENDING),
            ("_AMOUNT", DESCENDING),
            ("_SOURCE_FILE", ASCENDING),
            ("_SOURCE_ROW_NUMBER", ASCENDING),
        ]

        created_indexes = []

        for field, direction in indexes:
            index_name = self.create_index(
                field=field,
                direction=direction,
            )
            created_indexes.append(index_name)

        return created_indexes

    def create_text_index(self, fields: list[str]) -> str:
        if not fields:
            raise ValueError("At least one text field is required.")

        text_fields = []

        for field in fields:
            if not field or field.startswith("$"):
                raise ValueError("Invalid text index field.")

            text_fields.append((field, TEXT))

        return self.data_access._get_collection().create_index(
            text_fields,
            name="procurement_text_search",
        )

    def list_indexes(self) -> list[dict]:
        return list(
            self.data_access._get_collection().list_indexes()
        )

    def drop_index(self, index_name: str) -> None:
        if not index_name or index_name == "_id_":
            raise ValueError("Invalid or protected index name.")

        self.data_access._get_collection().drop_index(index_name)

    def get_index_report(self) -> dict:
        indexes = self.list_indexes()

        return {
            "total_indexes": len(indexes),
            "indexes": [
                {
                    "name": index.get("name"),
                    "keys": dict(index.get("key", {})),
                    "unique": index.get("unique", False),
                    "sparse": index.get("sparse", False),
                }
                for index in indexes
            ],
        }
