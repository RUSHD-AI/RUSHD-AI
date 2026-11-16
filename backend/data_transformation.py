from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterator
from datetime import datetime, timezone
import pandas as pd

from bson import BSON
from bson.decimal128 import Decimal128
from backend import data_cleaning


# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "PURCHASE ORDER DATA EXTRACT 2012-2015_0.csv"
)

BATCH_SIZE = 5000

EXPECTED_RECORD_COUNT = 346018

# BSON configuration
BSON_NULL = None


def to_bson_decimal(value: Any) -> Decimal128 | None:
    """
    Convert a valid financial value to BSON Decimal128.
    Preserve missing and invalid values as None.
    """

    if value is None:
        return None

    try:
        if pd.isna(value):
            return None

        decimal_value = Decimal(str(value).strip())

        if not decimal_value.is_finite():
            return None

        return Decimal128(decimal_value)

    except (InvalidOperation, ValueError, TypeError):
        return None




def to_bson_date(value: Any) -> datetime | None:
    """
    Convert a valid date to a BSON-compatible datetime.
    Invalid or missing dates return None.
    Timezone-aware dates are normalized to UTC.
    """

    if value is None:
        return None

    try:
        if pd.isna(value):
            return None

        parsed_date = pd.Timestamp(value)

        if pd.isna(parsed_date):
            return None

        if parsed_date.tzinfo is not None:
            parsed_date = parsed_date.tz_convert("UTC").tz_localize(None)

        return parsed_date.to_pydatetime()

    except (ValueError, TypeError, OverflowError):
        return None




def transform_record(
    record: dict[str, Any],
    source_row_number: int | None = None,
) -> dict[str, Any]:

    transformed = record.copy()

    # BSON Decimal128 fields
    transformed["Quantity_BSON"] = to_bson_decimal(
        record.get("Quantity")
    )

    transformed["Unit_Price_BSON"] = to_bson_decimal(
        record.get("Unit Price Original")
    )

    transformed["Total_Price_BSON"] = to_bson_decimal(
        record.get("Total Price Original")
    )

    transformed["Unit_Price_Cleaned_BSON"] = to_bson_decimal(
        record.get("Unit Price Cleaned")
    )

    transformed["Total_Price_Cleaned_BSON"] = to_bson_decimal(
        record.get("Total Price Cleaned")
    )

    # BSON Date fields
    transformed["Creation_Date_BSON"] = to_bson_date(
        record.get("Creation Date Parsed")
    )

    transformed["Purchase_Date_BSON"] = to_bson_date(
        record.get("Purchase Date Parsed")
    )

    # Source tracking
    transformed["_SOURCE_FILE"] = RAW_DATA_PATH.name

    transformed["_SOURCE_ROW_NUMBER"] = (
        source_row_number
        if source_row_number is not None
        else record.get("_SOURCE_ROW_NUMBER")
    )

    return transformed




def process_batches(
    dataframe: pd.DataFrame,
    batch_size: int = BATCH_SIZE,
) -> Iterator[list[dict[str, Any]]]:
    """
    Process procurement records in batches while preserving
    their original CSV row numbers.
    """

    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    total_records = len(dataframe)

    for start in range(0, total_records, batch_size):

        batch_df = dataframe.iloc[start:start + batch_size]

        batch_records = [
            transform_record(
                record,
                source_row_number=int(record["_SOURCE_ROW_NUMBER"]),
            )
            for record in batch_df.to_dict(orient="records")
        ]

        yield batch_records




def load_and_clean_data() -> pd.DataFrame:
    """
    Load and clean procurement data while preserving original CSV row numbers.
    """

    df = data_cleaning.load_raw_data(RAW_DATA_PATH)

    # Preserve original CSV row numbers (header is row 1)
    df["_SOURCE_ROW_NUMBER"] = range(2, len(df) + 2)

    df = data_cleaning.create_working_copy(df)

    df = data_cleaning.clean_price_columns(df)

    df = data_cleaning.classify_price_values(df)

    df = data_cleaning.detect_price_outliers(df)

    df = data_cleaning.classify_missing_financial_values(df)

    df = data_cleaning.validate_date_columns(df)

    df = data_cleaning.detect_price_mismatch(df)

    return df
def prepare_bson_batches() -> Iterator[list[dict[str, Any]]]:
    """
    Load cleaned data and yield BSON-ready batches.
    Validate the total record and batch counts without connecting to MongoDB.
    """

    dataframe = load_and_clean_data()
    total_records = len(dataframe)

    if total_records != EXPECTED_RECORD_COUNT:
        raise ValueError(
            f"Expected {EXPECTED_RECORD_COUNT} records, "
            f"but loaded {total_records}"
        )

    expected_batches = (
        total_records + BATCH_SIZE - 1
    ) // BATCH_SIZE

    batches_processed = 0
    records_processed = 0

    for batch in process_batches(dataframe):
        batches_processed += 1
        records_processed += len(batch)
        yield batch

    if records_processed != total_records:
        raise RuntimeError(
            f"Processed {records_processed} of {total_records} records"
        )

    if batches_processed != expected_batches:
        raise RuntimeError(
            f"Expected {expected_batches} batches, "
            f"but processed {batches_processed}"
        )