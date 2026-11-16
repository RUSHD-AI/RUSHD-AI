from datetime import datetime, timezone
from math import isclose


# ============================================================
# 1. REPORT CONFIGURATION
# ============================================================

REPORT_TITLE = "MongoDB Ingestion Report"
REPORT_VERSION = "2.0"


# ============================================================
# 2. SAFE NUMBER VALIDATION
# ============================================================

def validate_count(value, field_name):
    """
    Validate non-negative integer counters.
    """

    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < 0
    ):
        raise ValueError(
            f"{field_name} must be a non-negative integer."
        )

    return value


# ============================================================
# 3. GENERATE INGESTION REPORT
# ============================================================

def generate_ingestion_report(
    newly_inserted_count=None,
    existing_matched_count=0,
    verified_after_uncertain_write_count=0,
    failed_count=0,
    unresolved_count=0,
    total_records=None,
    *,
    inserted_count=None,
):
    """
    Generate an auditable ingestion report.

    inserted_count remains backward compatible and represents
    the total successfully verified records.

    Records whose insertion acknowledgement was lost receive
    their own attribution category.
    """

    if total_records is None:
        raise ValueError("total_records is required.")

    existing_matched_count = validate_count(
        existing_matched_count,
        "existing_matched_count",
    )

    verified_after_uncertain_write_count = validate_count(
        verified_after_uncertain_write_count,
        "verified_after_uncertain_write_count",
    )

    # Backward compatibility:
    # Legacy inserted_count means total successful records.
    if newly_inserted_count is None:

        if inserted_count is None:
            newly_inserted_count = 0

        else:
            inserted_count = validate_count(
                inserted_count,
                "inserted_count",
            )

            newly_inserted_count = (
                inserted_count
                - existing_matched_count
                - verified_after_uncertain_write_count
            )

    newly_inserted_count = validate_count(
        newly_inserted_count,
        "newly_inserted_count",
    )

    failed_count = validate_count(
        failed_count,
        "failed_count",
    )

    unresolved_count = validate_count(
        unresolved_count,
        "unresolved_count",
    )

    total_records = validate_count(
        total_records,
        "total_records",
    )

    successful_records = (
        newly_inserted_count
        + existing_matched_count
        + verified_after_uncertain_write_count
    )

    if inserted_count is not None:

        if inserted_count != successful_records:
            raise ValueError(
                "inserted_count must equal all successful records."
            )

    accounted_records = (
        successful_records
        + failed_count
        + unresolved_count
    )

    accounting_difference = (
        total_records - accounted_records
    )

    remaining_records = max(
        accounting_difference,
        0,
    )

    all_records_accounted = (
        accounted_records == total_records
    )

    if accounted_records > total_records:
        accounting_status = "over_accounted"

    elif accounted_records < total_records:
        accounting_status = "incomplete"

    else:
        accounting_status = "balanced"

    newly_inserted_percentage = (
        newly_inserted_count / total_records * 100
        if total_records else 0.0
    )

    existing_matched_percentage = (
        existing_matched_count / total_records * 100
        if total_records else 0.0
    )

    uncertain_verified_percentage = (
        verified_after_uncertain_write_count / total_records * 100
        if total_records else 0.0
    )

    successful_percentage = (
        successful_records / total_records * 100
        if total_records else 0.0
    )

    processing_percentage = (
        accounted_records / total_records * 100
        if total_records else 0.0
    )

    if accounting_status == "over_accounted":
        ingestion_status = "accounting_error"

    elif unresolved_count > 0:
        ingestion_status = "requires_reconciliation"

    elif failed_count > 0:
        ingestion_status = "completed_with_failures"

    elif total_records == 0:
        ingestion_status = "no_records"

    elif all_records_accounted:
        ingestion_status = "completed_successfully"

    else:
        ingestion_status = "incomplete"

    return {
        "report_title": REPORT_TITLE,
        "report_version": "2.1",

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "total_records": total_records,

        "newly_inserted_count": newly_inserted_count,

        "existing_matched_count": existing_matched_count,

        "verified_after_uncertain_write_count": (
            verified_after_uncertain_write_count
        ),

        # Legacy field: total successful records.
        "inserted_count": successful_records,

        "successful_records": successful_records,

        "failed_count": failed_count,
        "unresolved_count": unresolved_count,

        "accounted_records": accounted_records,
        "remaining_records": remaining_records,
        "accounting_difference": accounting_difference,

        "newly_inserted_percentage": round(
            newly_inserted_percentage, 2
        ),

        "existing_matched_percentage": round(
            existing_matched_percentage, 2
        ),

        "verified_after_uncertain_write_percentage": round(
            uncertain_verified_percentage, 2
        ),

        "successful_percentage": round(
            successful_percentage, 2
        ),

        # Backward-compatible metric.
        "insertion_percentage": round(
            successful_percentage, 2
        ),

        "processing_percentage": round(
            processing_percentage, 2
        ),

        "all_records_accounted": all_records_accounted,
        "accounting_status": accounting_status,
        "ingestion_status": ingestion_status,
    }


# ============================================================
# 4. PRINT INGESTION REPORT
# ============================================================

def print_ingestion_report(report):
    """
    Print a detailed and auditable ingestion report.
    """

    if not isinstance(report, dict):
        raise TypeError("Report must be a dictionary.")

    if not validate_ingestion_report(report):
        raise ValueError("Cannot print an invalid ingestion report.")

    print("\n")
    print("=" * 72)
    print(f"{report['report_title']:^72}")
    print("=" * 72)

    print("Report version:", report["report_version"])
    print("Generated at:", report["generated_at"])

    print("-" * 72)
    print("RECORD STATISTICS")
    print("-" * 72)

    print(f"Total records: {report['total_records']:,}")
    print(f"Newly inserted: {report['newly_inserted_count']:,}")
    print(f"Existing matched: {report['existing_matched_count']:,}")

    print(
        "Verified after uncertain write: "
        f"{report['verified_after_uncertain_write_count']:,}"
    )

    print(f"Successfully verified: {report['successful_records']:,}")
    print(f"Failed records: {report['failed_count']:,}")
    print(f"Unresolved records: {report['unresolved_count']:,}")

    print("-" * 72)
    print("ACCOUNTING")
    print("-" * 72)

    print(f"Accounted records: {report['accounted_records']:,}")
    print(f"Remaining records: {report['remaining_records']:,}")
    print(f"Accounting difference: {report['accounting_difference']:,}")
    print(f"All records accounted: {report['all_records_accounted']}")
    print(f"Accounting status: {report['accounting_status']}")

    print("-" * 72)
    print("PROCESSING METRICS")
    print("-" * 72)

    print(
        f"New insertion percentage: "
        f"{report['newly_inserted_percentage']:.2f}%"
    )

    print(
        f"Existing matched percentage: "
        f"{report['existing_matched_percentage']:.2f}%"
    )

    print(
        f"Uncertain-write verified percentage: "
        f"{report['verified_after_uncertain_write_percentage']:.2f}%"
    )

    print(
        f"Successful percentage: "
        f"{report['successful_percentage']:.2f}%"
    )

    print(
        f"Processing percentage: "
        f"{report['processing_percentage']:.2f}%"
    )

    print("-" * 72)
    print(f"Ingestion status: {report['ingestion_status']}")
    print("=" * 72
)


# ============================================================
# 5. REPORT VALIDATION
# ============================================================

def validate_ingestion_report(report):
    """
    Validate the report's counters, categories and percentages.
    """

    if not isinstance(report, dict):
        return False

    count_fields = (
        "total_records",
        "newly_inserted_count",
        "existing_matched_count",
        "verified_after_uncertain_write_count",
        "inserted_count",
        "successful_records",
        "failed_count",
        "unresolved_count",
        "accounted_records",
        "remaining_records",
    )

    try:
        values = {
            field: validate_count(report[field], field)
            for field in count_fields
        }

    except (KeyError, TypeError, ValueError):
        return False

    total = values["total_records"]

    newly = values["newly_inserted_count"]
    existing = values["existing_matched_count"]
    uncertain = values["verified_after_uncertain_write_count"]

    successful = newly + existing + uncertain

    accounted = (
        successful
        + values["failed_count"]
        + values["unresolved_count"]
    )

    difference = total - accounted

    if values["inserted_count"] != successful:
        return False

    if values["successful_records"] != successful:
        return False

    if values["accounted_records"] != accounted:
        return False

    if values["remaining_records"] != max(difference, 0):
        return False

    if report.get("accounting_difference") != difference:
        return False

    if report.get("all_records_accounted") != (accounted == total):
        return False

    if not isinstance(report.get("all_records_accounted"), bool):
        return False

    expected_accounting_status = (
        "over_accounted" if accounted > total
        else "incomplete" if accounted < total
        else "balanced"
    )

    if report.get("accounting_status") != expected_accounting_status:
        return False

    percentages = {
        "newly_inserted_percentage": newly,
        "existing_matched_percentage": existing,
        "verified_after_uncertain_write_percentage": uncertain,
        "successful_percentage": successful,
        "insertion_percentage": successful,
        "processing_percentage": accounted,
    }

    for field, count in percentages.items():

        expected = round(
            count / total * 100 if total else 0.0,
            2,
        )

        actual = report.get(field)

        if (
            not isinstance(actual, (int, float))
            or isinstance(actual, bool)
            or not isclose(
                actual,
                expected,
                rel_tol=0.0,
                abs_tol=0.001,
            )
        ):
            return False

    if expected_accounting_status == "over_accounted":
        expected_status = "accounting_error"

    elif values["unresolved_count"] > 0:
        expected_status = "requires_reconciliation"

    elif values["failed_count"] > 0:
        expected_status = "completed_with_failures"

    elif total == 0:
        expected_status = "no_records"

    elif accounted == total:
        expected_status = "completed_successfully"

    else:
        expected_status = "incomplete"

    return (
        report.get("ingestion_status") == expected_status
        and report.get("report_version") == "2.1"
        and bool(report.get("generated_at"))
    )
