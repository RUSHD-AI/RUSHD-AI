from typing import Any, Optional

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from backend.ingestion_config import (
    MONGODB_URI,
    DATABASE_NAME,
    COLLECTION_NAME,
)


class ProcurementDataAccess:
    """Provides database access services for procurement data."""

    def __init__(self):
        self.client: Optional[MongoClient] = None
        self.database: Optional[Database] = None
        self.collection: Optional[Collection] = None

    def connect(self) -> bool:
        """Connect to MongoDB."""
        try:
            self.client = MongoClient(
                MONGODB_URI,
                serverSelectionTimeoutMS=5000,
            )

            self.client.admin.command("ping")

            self.database = self.client[DATABASE_NAME]
            self.collection = self.database[COLLECTION_NAME]

            return True

        except Exception:
            self.close()
            raise

    def close(self) -> None:
        """Close MongoDB connection."""
        if self.client is not None:
            self.client.close()

        self.client = None
        self.database = None
        self.collection = None

    def _get_collection(self) -> Collection:
        """Ensure database connection exists."""
        if self.collection is None:
            raise RuntimeError(
                "Database is not connected. Call connect() first."
            )

        return self.collection

    def get_total_records(self) -> int:
        """Return total number of procurement records."""
        return self._get_collection().count_documents({})

    def find_by_id(self, record_id: Any) -> Optional[dict]:
        """Retrieve a procurement record by MongoDB ID."""
        return self._get_collection().find_one(
            {"_id": record_id}
        )

    def find_many(
        self,
        filters: Optional[dict] = None,
        projection: Optional[dict] = None,
        limit: int = 100,
        skip: int = 0,
        sort: Optional[list] = None,
    ) -> list[dict]:
        """Retrieve procurement records with filtering and pagination."""

        if limit < 0 or skip < 0:
            raise ValueError("limit and skip must be non-negative.")

        collection = self._get_collection()

        cursor = collection.find(
            filters or {},
            projection,
        )

        if sort:
            cursor = cursor.sort(sort)

        if skip:
            cursor = cursor.skip(skip)

        if limit:
            cursor = cursor.limit(limit)

        return list(cursor)

    def find_one(
        self,
        filters: dict,
        projection: Optional[dict] = None,
    ) -> Optional[dict]:
        """Retrieve the first record matching the filters."""
        return self._get_collection().find_one(
            filters,
            projection,
        )

    def count_records(
        self,
        filters: Optional[dict] = None,
    ) -> int:
        """Count records matching the filters."""
        return self._get_collection().count_documents(
            filters or {}
        )

    def aggregate(
        self,
        pipeline: list[dict],
        allow_disk_use: bool = True,
    ) -> list[dict]:
        """Execute a MongoDB aggregation pipeline."""
        return list(
            self._get_collection().aggregate(
                pipeline,
                allowDiskUse=allow_disk_use,
            )
        )

    def distinct(
        self,
        field: str,
        filters: Optional[dict] = None,
    ) -> list:
        """Return distinct values for a field."""
        return self._get_collection().distinct(
            field,
            filters or {},
        )

    def search_text(
        self,
        search_query: str,
        limit: int = 100,
    ) -> list[dict]:
        """Search procurement records using MongoDB text search."""
        if not search_query.strip():
            return []

        if limit < 1:
            raise ValueError("limit must be greater than zero.")

        return list(
            self._get_collection()
            .find({"$text": {"$search": search_query}})
            .limit(limit)
        )

    def get_collection_stats(self) -> dict:
        """Return basic collection statistics."""
        collection = self._get_collection()

        return {
            "database": DATABASE_NAME,
            "collection": COLLECTION_NAME,
            "total_records": collection.count_documents({}),
        }