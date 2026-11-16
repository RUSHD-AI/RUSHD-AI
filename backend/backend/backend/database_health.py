from datetime import datetime, timezone
from typing import Optional

from pymongo.errors import PyMongoError

from backend.data_access import ProcurementDataAccess


class ProcurementDatabaseHealth:
    """Monitors MongoDB connectivity and procurement database health."""

    def __init__(
        self,
        data_access: Optional[ProcurementDataAccess] = None,
    ):
        self.data_access = data_access or ProcurementDataAccess()
        self._owns_connection = data_access is None

    def check_connection(self) -> dict:
        """Check MongoDB server connectivity."""

        try:
            if self.data_access.client is None:
                return {
                    "connected": False,
                    "status": "disconnected",
                    "error": "MongoDB client is not initialized.",
                }

            response = self.data_access.client.admin.command("ping")

            return {
                "connected": response.get("ok") == 1,
                "status": "healthy",
                "response": response.get("ok"),
            }

        except PyMongoError as exc:
            return {
                "connected": False,
                "status": "unhealthy",
                "error": str(exc),
            }

    def check_database(self) -> dict:
        """Check database and collection availability."""

        if self.data_access.database is None:
            return {
                "database_exists": False,
                "collection_exists": False,
                "status": "disconnected",
            }

        try:
            database_name = self.data_access.database.name
            collection_name = self.data_access.collection.name

            collections = self.data_access.database.list_collection_names()

            return {
                "database": database_name,
                "collection": collection_name,
                "database_exists": True,
                "collection_exists": collection_name in collections,
                "status": "healthy"
                if collection_name in collections
                else "collection_missing",
            }

        except PyMongoError as exc:
            return {
                "database_exists": False,
                "collection_exists": False,
                "status": "unhealthy",
                "error": str(exc),
            }

    def check_record_count(self) -> dict:
        """Check procurement collection record count."""

        try:
            total_records = self.data_access.get_total_records()

            return {
                "total_records": total_records,
                "status": "healthy",
            }

        except (PyMongoError, RuntimeError) as exc:
            return {
                "total_records": None,
                "status": "unhealthy",
                "error": str(exc),
            }

    def get_health_report(self) -> dict:
        """Generate a complete database health report."""

        connection = self.check_connection()
        database = self.check_database()
        records = self.check_record_count()

        healthy = (
            connection["connected"]
            and database.get("collection_exists", False)
            and records["status"] == "healthy"
        )

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "overall_status": "healthy" if healthy else "unhealthy",
            "connection": connection,
            "database": database,
            "records": records,
        }

    def close(self) -> None:
        """Close the connection if this instance owns it."""

        if self._owns_connection:
            self.data_access.close()
