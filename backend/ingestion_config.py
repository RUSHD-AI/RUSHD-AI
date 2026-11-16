
"""
MongoDB Ingestion Configuration

Central configuration for the AI Procurement Assistant
MongoDB ingestion engine.
"""

# ============================================================
# 1. MONGODB CONNECTION
# ============================================================

MONGODB_URI = "mongodb://localhost:27017"

DATABASE_NAME = "procurement_ai"

COLLECTION_NAME = "procurements"

INGESTION_PROGRESS_COLLECTION = "ingestion_progress"


# ============================================================
# 2. DATASET CONFIGURATION
# ============================================================

EXPECTED_RECORD_COUNT = 346018

EXPECTED_ORIGINAL_COLUMNS = 31

EXPECTED_TRANSFORMED_COLUMNS = 52


# ============================================================
# 3. BATCH CONFIGURATION
# ============================================================

BATCH_SIZE = 5000

MAX_BATCH_RETRIES = 3


# ============================================================
# 4. INGESTION BEHAVIOR
# ============================================================

ORDERED_INSERTION = False

PRESERVE_DUPLICATE_RECORDS = True

PRESERVE_SOURCE_FILE = True

PRESERVE_SOURCE_ROW_NUMBER = True

ENABLE_RESUME = True

ENABLE_BATCH_PROGRESS_TRACKING = True


# ============================================================
# 5. RECORD IDENTIFICATION
# ============================================================

RECORD_ID_FIELD = "_id"

SOURCE_FILE_FIELD = "_SOURCE_FILE"

SOURCE_ROW_FIELD = "_SOURCE_ROW_NUMBER"


# ============================================================
# 6. PROGRESS TRACKING
# ============================================================

PROGRESS_BATCH_NUMBER_FIELD = "batch_number"

PROGRESS_STATUS_FIELD = "status"

PROGRESS_INSERTED_FIELD = "inserted_count"

PROGRESS_FAILED_FIELD = "failed_count"

PROGRESS_UNRESOLVED_FIELD = "unresolved_count"


# ============================================================
# 7. PROGRESS STATUS VALUES
# ============================================================

STATUS_PROCESSING = "processing"

STATUS_COMPLETED = "completed"

STATUS_PARTIAL = "partial"

STATUS_FAILED = "failed"

STATUS_UNRESOLVED = "unresolved"


# ============================================================
# 8. CONNECTION SETTINGS
# ============================================================

SERVER_SELECTION_TIMEOUT_MS = 5000

CONNECT_TIMEOUT_MS = 10000

SOCKET_TIMEOUT_MS = 30000


# ============================================================
# 9. VALIDATION SETTINGS
# ============================================================

VALIDATE_SOURCE_TRACKING = True

VALIDATE_BATCH_SIZE = True

VALIDATE_RECORD_ACCOUNTING = True


# ============================================================
# 10. REPORT CONFIGURATION
# ============================================================

INGESTION_REPORT_ENABLED = True

INGESTION_REPORT_NAME = "MongoDB Ingestion Report"


# ============================================================
# 11. CONFIGURATION VALIDATION
# ============================================================

def validate_ingestion_config():
    """
    Validate essential ingestion configuration.
    """

    if not MONGODB_URI:
        raise ValueError(
            "MONGODB_URI cannot be empty."
        )

    if not DATABASE_NAME:
        raise ValueError(
            "DATABASE_NAME cannot be empty."
        )

    if not COLLECTION_NAME:
        raise ValueError(
            "COLLECTION_NAME cannot be empty."
        )

    if not INGESTION_PROGRESS_COLLECTION:
        raise ValueError(
            "INGESTION_PROGRESS_COLLECTION cannot be empty."
        )

    if COLLECTION_NAME == INGESTION_PROGRESS_COLLECTION:
        raise ValueError(
            "Procurement and progress collections "
            "must be separate."
        )

    if BATCH_SIZE <= 0:
        raise ValueError(
            "BATCH_SIZE must be greater than zero."
        )

    if EXPECTED_RECORD_COUNT < 0:
        raise ValueError(
            "EXPECTED_RECORD_COUNT cannot be negative."
        )

    if MAX_BATCH_RETRIES < 0:
        raise ValueError(
            "MAX_BATCH_RETRIES cannot be negative."
        )

    return True

