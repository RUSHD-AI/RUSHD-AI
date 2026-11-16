class ProcurementDatabaseError(Exception):
    """Base exception for procurement database operations."""


class DatabaseConnectionError(ProcurementDatabaseError):
    """Raised when MongoDB connection fails."""


class DatabaseNotConnectedError(ProcurementDatabaseError):
    """Raised when a database operation is attempted without a connection."""


class RecordNotFoundError(ProcurementDatabaseError):
    """Raised when a requested procurement record does not exist."""


class InvalidQueryError(ProcurementDatabaseError):
    """Raised when a database query is invalid."""


class InvalidFilterError(ProcurementDatabaseError):
    """Raised when a database filter is invalid."""


class DatabaseOperationError(ProcurementDatabaseError):
    """Raised when a database operation fails."""


class AggregationError(ProcurementDatabaseError):
    """Raised when a MongoDB aggregation operation fails."""


class DatabaseConfigurationError(ProcurementDatabaseError):
    """Raised when database configuration is invalid."""


class DataIntegrityError(ProcurementDatabaseError):
    """Raised when database data integrity requirements are violated."""