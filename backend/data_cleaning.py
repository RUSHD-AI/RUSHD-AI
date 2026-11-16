import pandas as pd
import numpy as np
from pathlib import Path


def load_raw_data(file_path):
    """
    Load the original procurement dataset without modifying it.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    df = pd.read_csv(file_path)

    return df.copy()


def create_working_copy(df):
    """
    Create an independent working copy of the original dataset.
    """

    cleaned_df = df.copy(deep=True)

    return cleaned_df


def clean_price_columns(df):
    """
    Convert textual price columns into numeric values.
    Preserve original price values in separate columns.
    """

    cleaned_df = df.copy(deep=True)

    price_columns = ['Unit Price', 'Total Price']

    for column in price_columns:

        original_column = f'{column} Original'
        cleaned_column = f'{column} Cleaned'

        cleaned_df[original_column] = cleaned_df[column].copy()

        cleaned_df[cleaned_column] = pd.to_numeric(
            cleaned_df[column]
            .str.replace('$', '', regex=False)
            .str.replace(',', '', regex=False),
            errors='coerce'
        )

    return cleaned_df


def classify_price_values(df):
    """
    Classify negative and zero price values.
    Preserve all original and cleaned values.
    """

    cleaned_df = df.copy(deep=True)

    price_columns = [
        'Unit Price Cleaned',
        'Total Price Cleaned'
    ]

    for column in price_columns:

        negative_column = column.replace(
            'Cleaned', 'Is Negative'
        )

        zero_column = column.replace(
            'Cleaned', 'Is Zero'
        )

        cleaned_df[negative_column] = (
            cleaned_df[column] < 0
        )

        cleaned_df[zero_column] = (
            cleaned_df[column] == 0
        )

    return cleaned_df


def detect_price_outliers(df):
    """
    Detect price outliers using the IQR method.
    Preserve all original and cleaned values.
    """

    cleaned_df = df.copy(deep=True)

    price_columns = [
        'Unit Price Cleaned',
        'Total Price Cleaned'
    ]

    for column in price_columns:

        valid_prices = cleaned_df[column].dropna()

        q1 = valid_prices.quantile(0.25)
        q3 = valid_prices.quantile(0.75)

        iqr = q3 - q1

        lower_bound = q1 - (1.5 * iqr)
        upper_bound = q3 + (1.5 * iqr)

        outlier_column = column.replace(
            'Cleaned', 'Is Outlier'
        )

        cleaned_df[outlier_column] = (
            (cleaned_df[column] < lower_bound) |
            (cleaned_df[column] > upper_bound)
        )

    return cleaned_df


def classify_missing_financial_values(df):
    """
    Classify records with missing financial values.
    Preserve all original records and values.
    """

    cleaned_df = df.copy(deep=True)

    financial_columns = [
        'Unit Price Original',
        'Unit Price Cleaned',
        'Total Price Original',
        'Total Price Cleaned'
    ]

    missing_mask = cleaned_df[financial_columns].isna().any(axis=1)

    cleaned_df['HAS_MISSING_FINANCIAL_VALUES'] = missing_mask

    cleaned_df['FINANCIAL_DATA_STATUS'] = np.where(
        missing_mask,
        'MISSING_FINANCIAL_VALUES',
        'COMPLETE'
    )

    return cleaned_df


def validate_date_columns(df):
    """
    Validate date columns while preserving original date values.
    """

    cleaned_df = df.copy(deep=True)

    date_columns = ['Creation Date', 'Purchase Date']

    for col in date_columns:

        parsed_dates = pd.to_datetime(
            cleaned_df[col],
            format='%m/%d/%Y',
            errors='coerce'
        )

        invalid_mask = cleaned_df[col].notna() & parsed_dates.isna()
        missing_mask = cleaned_df[col].isna()

        cleaned_df[f'{col} Parsed'] = parsed_dates

        cleaned_df[f'{col} Status'] = np.select(
            [missing_mask, invalid_mask],
            ['MISSING', 'INVALID'],
            default='VALID'
        )

    return cleaned_df



def detect_price_mismatch(
    df,
    absolute_tolerance=0.01,
    relative_tolerance=0.0001
):
    """
    Detect arithmetic mismatches between:
    Quantity * Unit Price = Total Price.

    Original values and all records are preserved.
    """

    cleaned_df = df.copy(deep=True)

    required_columns = [
        'Quantity',
        'Unit Price Cleaned',
        'Total Price Cleaned'
    ]

    missing_columns = [
        col for col in required_columns
        if col not in cleaned_df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required columns are missing: {missing_columns}"
        )

    if absolute_tolerance < 0 or relative_tolerance < 0:
        raise ValueError(
            "Tolerance values must be non-negative."
        )

    quantity = pd.to_numeric(
        cleaned_df['Quantity'],
        errors='coerce'
    )

    unit_price = pd.to_numeric(
        cleaned_df['Unit Price Cleaned'],
        errors='coerce'
    )

    total_price = pd.to_numeric(
        cleaned_df['Total Price Cleaned'],
        errors='coerce'
    )

    expected_total = quantity * unit_price

    difference = (expected_total - total_price).abs()

    tolerance = np.maximum(
        absolute_tolerance,
        expected_total.abs() * relative_tolerance
    )

    comparable_mask = (
        quantity.notna() &
        unit_price.notna() &
        total_price.notna() &
        np.isfinite(quantity) &
        np.isfinite(unit_price) &
        np.isfinite(total_price) &
        np.isfinite(expected_total) &
        np.isfinite(difference)
    )

    mismatch_mask = (
        comparable_mask &
        (difference > tolerance)
    )

    cleaned_df['EXPECTED_TOTAL_PRICE'] = expected_total

    cleaned_df['PRICE_DIFFERENCE'] = difference

    cleaned_df['PRICE_TOLERANCE'] = tolerance

    cleaned_df['PRICE_MISMATCH'] = mismatch_mask

    cleaned_df['PRICE_MISMATCH_STATUS'] = np.select(
        [
            ~comparable_mask,
            mismatch_mask
        ],
        [
            'NOT_COMPARABLE',
            'MISMATCH'
        ],
        default='MATCH'
    )

    return cleaned_df
