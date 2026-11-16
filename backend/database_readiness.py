
"""
MongoDB Database Readiness

Checks MongoDB connectivity, database configuration,
collection availability, and ingestion progress readiness.

This module does not insert procurement records.
"""

from datetime import datetime, timezone

from pymongo import MongoClient
from pymongo.errors import (
    ConnectionFailure,
    PyMongoError,
)

from backend.ingestion_config import (
    MONGODB_URI,
    DATABASE_NAME,
    COLLECTION_NAME,
    INGESTION_PROGRESS_COLLECTION,
    EXPECTED_RECORD_COUNT,
    BATCH_SIZE,
    SERVER_SELECTION_TIMEOUT_MS,
)


# ============================================================
# 1. READINESS RESULT
# ============================================================

def create_readiness_result():
    """
    Create the initial readiness report.
    """

    return {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "mongodb_connection": False,

        "database_exists": False,

        "procurement_collection_exists": False,

        "progress_collection_exists": False,

        "procurement_collection_accessible": False,

        "progress_collection_accessible": False,

        "current_records": None,

        "progress_documents": None,

        "expected_records": EXPECTED_RECORD_COUNT,

        "batch_size": BATCH_SIZE,

        "ready": False,

        "errors": [],
    }


# ============================================================
# 2. COLLECTION EXISTENCE CHECK
# ============================================================

def collection_exists(database, collection_name):
    """
    Check whether a MongoDB collection exists.
    """

    return collection_name in database.list_collection_names()


# ============================================================
# 3. MONGODB READINESS CHECK
# ============================================================

def check_database_readiness():
    """
    Check MongoDB readiness without inserting or modifying data.

    Returns a structured readiness report.
    """

    report = create_readiness_result()

    client = None

    try:

        # ----------------------------------------------------
        # Establish connection
        # ----------------------------------------------------

        client = MongoClient(
            MONGODB_URI,
            serverSelectionTimeoutMS=(
                SERVER_SELECTION_TIMEOUT_MS
            ),
        )

        client.admin.command("ping")

        report["mongodb_connection"] = True

        # ----------------------------------------------------
        # Database access
        # ----------------------------------------------------

        database = client[DATABASE_NAME]

        existing_databases = client.list_database_names()

        report["database_exists"] = (
            DATABASE_NAME in existing_databases
        )

        # ----------------------------------------------------
        # Procurement collection
        # ----------------------------------------------------

        report["procurement_collection_exists"] = (
            collection_exists(
                database,
                COLLECTION_NAME,
            )
        )

        procurement_collection = database[
            COLLECTION_NAME
        ]

        report["current_records"] = (
            procurement_collection.count_documents({})
        )

        report["procurement_collection_accessible"] = True

        # ----------------------------------------------------
        # Progress collection
        # ----------------------------------------------------

        report["progress_collection_exists"] = (
            collection_exists(
                database,
                INGESTION_PROGRESS_COLLECTION,
            )
        )

        progress_collection = database[
            INGESTION_PROGRESS_COLLECTION
        ]

        report["progress_documents"] = (
            progress_collection.count_documents({})
        )

        report["progress_collection_accessible"] = True

        # ----------------------------------------------------
        # Final readiness
        # ----------------------------------------------------

        report["ready"] = all([
            report["mongodb_connection"],
            report["database_exists"],
            report["procurement_collection_exists"],
            report["progress_collection_exists"],
            report["procurement_collection_accessible"],
            report["progress_collection_accessible"],
        ])

    except ConnectionFailure as error:

        report["errors"].append({
            "type": "ConnectionFailure",
            "message": str(error),
        })

    except PyMongoError as error:

        report["errors"].append({
            "type": type(error).__name__,
            "message": str(error),
        })

    finally:

        if client is not None:
            client.close()

    return report


# ============================================================
# 4. READINESS REPORT DISPLAY
# ============================================================

def print_database_readiness(report):
    """
    Print MongoDB readiness information.
    """

    if not isinstance(report, dict):
        raise TypeError(
            "Readiness report must be a dictionary."
        )

    print("\n")
    print("=" * 65)
    print("MONGODB DATABASE READINESS".center(65))
    print("=" * 65)

    print(
        f"Timestamp: {report['timestamp']}"
    )

    print("-" * 65)

    print(
        f"MongoDB connection: "
        f"{report['mongodb_connection']}"
    )

    print(
        f"Database exists: "
        f"{report['database_exists']}"
    )

    print(
        f"Procurement collection exists: "
        f"{report['procurement_collection_exists']}"
    )

    print(
        f"Progress collection exists: "
        f"{report['progress_collection_exists']}"
    )

    print(
        f"Procurement collection accessible: "
        f"{report['procurement_collection_accessible']}"
    )

    print(
        f"Progress collection accessible: "
        f"{report['progress_collection_accessible']}"
    )

    print("-" * 65)

    current_records = report["current_records"]

    if current_records is not None:
        print(
            f"Current procurement records: "
            f"{current_records:,}"
        )

    progress_documents = report["progress_documents"]

    if progress_documents is not None:
        print(
            f"Progress documents: "
            f"{progress_documents:,}"
        )

    print(
        f"Expected records: "
        f"{report['expected_records']:,}"
    )

    print(
        f"Configured batch size: "
        f"{report['batch_size']:,}"
    )

    print("-" * 65)

    print(
        f"Database ready: {report['ready']}"
    )

    if report["errors"]:

        print("\nERRORS")

        for error in report["errors"]:

            print(
                f"{error['type']}: "
                f"{error['message']}"
            )

    print("=" * 65)


# ============================================================
# 5. MAIN ENTRY POINT
# ============================================================

def run_readiness_check():
    """
    Execute the readiness check and display its report.

    This function performs read-only database operations.
    """

    report = check_database_readiness()

    print_database_readiness(report)

    return report


# ============================================================
# 6. SCRIPT EXECUTION
# ============================================================

if __name__ == "__main__":

    run_readiness_check()

