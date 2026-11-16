"""Central constants for the AI Procurement Assistant database layer."""

# Database configuration
DATABASE_NAME = "procurement_ai"
COLLECTION_NAME = "procurements"
INGESTION_PROGRESS_COLLECTION = "ingestion_progress"

# MongoDB configuration
DEFAULT_SERVER_SELECTION_TIMEOUT_MS = 5000
DEFAULT_CONNECTION_TIMEOUT_MS = 10000
DEFAULT_SOCKET_TIMEOUT_MS = 30000

# Query configuration
DEFAULT_QUERY_LIMIT = 100
MAX_QUERY_LIMIT = 10000
DEFAULT_QUERY_SKIP = 0

# Analytics configuration
DEFAULT_ANALYTICS_LIMIT = 20
DEFAULT_TOP_PURCHASES_LIMIT = 10

# Financial fields
AMOUNT_FIELD = "_AMOUNT"
QUANTITY_FIELD = "_QUANTITY"

# Date fields
DATE_FIELD = "_DATE"

# Source tracking fields
SOURCE_FILE_FIELD = "_SOURCE_FILE"
SOURCE_ROW_NUMBER_FIELD = "_SOURCE_ROW_NUMBER"

# Pagination configuration
DEFAULT_PAGE_SIZE = 100
MAX_PAGE_SIZE = 1000

# Aggregation configuration
AGGREGATION_ALLOW_DISK_USE = True

# Health monitoring
HEALTH_CHECK_TIMEOUT_SECONDS = 5

# AI data retrieval
AI_CONTEXT_MAX_RECORDS = 10
AI_CONTEXT_MAX_RESULTS = 100

# Supported database query operators
QUERY_OPERATORS = {
    "eq": "$eq",
    "ne": "$ne",
    "gt": "$gt",
    "gte": "$gte",
    "lt": "$lt",
    "lte": "$lte",
    "in": "$in",
    "nin": "$nin",
    "exists": "$exists",
    "regex": "$regex",
}

# Dataset information
DATASET_NAME = "California Large Purchases Dataset"
EXPECTED_DATASET_RECORDS = 346018
EXPECTED_ORIGINAL_COLUMNS = 31
EXPECTED_TRANSFORMED_COLUMNS = 52