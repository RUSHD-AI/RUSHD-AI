
import hashlib
from datetime import datetime, timezone

from pymongo import MongoClient
from pymongo.errors import (
    ConnectionFailure,
    PyMongoError,
    BulkWriteError,
)

from backend.ingestion_report import (
    generate_ingestion_report,
    print_ingestion_report,
)

from backend.data_transformation import (
    prepare_bson_batches,
)

from backend.ingestion_config import (
    MONGODB_URI,
    DATABASE_NAME,
    COLLECTION_NAME,
    BATCH_SIZE,
    EXPECTED_RECORD_COUNT,
    INGESTION_PROGRESS_COLLECTION,
    ENABLE_RESUME,
    ENABLE_BATCH_PROGRESS_TRACKING,
    ORDERED_INSERTION,
    MAX_BATCH_RETRIES,
)


# ============================================================
# 1. PROGRESS STATUS
# ============================================================

PROGRESS_STATUS_PROCESSING = "processing"
PROGRESS_STATUS_COMPLETED = "completed"
PROGRESS_STATUS_PARTIAL = "partial"
PROGRESS_STATUS_FAILED = "failed"
PROGRESS_STATUS_UNRESOLVED = "unresolved"


# ============================================================
# 2. MONGODB CONNECTION
# ============================================================

def get_mongodb_collection():
    """Connect to MongoDB and return the required collections."""

    client = MongoClient(
        MONGODB_URI,
        serverSelectionTimeoutMS=5000,
    )

    try:
        client.admin.command("ping")

        database = client[DATABASE_NAME]

        return (
            client,
            database[COLLECTION_NAME],
            database[INGESTION_PROGRESS_COLLECTION],
        )

    except (ConnectionFailure, PyMongoError):
        client.close()
        raise


# ============================================================
# 3. DETERMINISTIC RECORD IDENTIFICATION
# ============================================================

def normalize_batch_for_bson(records):
    """
    Convert pandas NaT values to BSON-compatible None values.
    Normalization affects only in-memory records.
    """
    if not isinstance(records, list):
        raise TypeError("Batch records must be a list.")

    normalized_count = 0

    for record in records:
        if not isinstance(record, dict):
            raise TypeError("Every batch record must be a dictionary.")

        for field, value in list(record.items()):
            if type(value).__name__ == "NaTType":
                record[field] = None
                normalized_count += 1

    return normalized_count

def generate_record_id(record):
    """Generate a stable ID using source file and original row."""

    source_file = record.get("_SOURCE_FILE")
    source_row = record.get("_SOURCE_ROW_NUMBER")

    if not isinstance(source_file, str) or not source_file.strip():
        raise ValueError("Invalid source file.")

    if (
        not isinstance(source_row, int)
        or isinstance(source_row, bool)
    ):
        raise ValueError("Invalid original source row number.")

    identity = (
        f"{source_file}\x1f"
        f"{type(source_row).__name__}:{source_row!r}"
    )

    return hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()


def assign_record_ids(records):
    """Assign deterministic MongoDB IDs."""

    for record in records:
        record["_id"] = generate_record_id(record)

    return records


# ============================================================
# 4. BATCH VALIDATION
# ============================================================

def validate_batch_records(records):
    """Validate batch structure and source identity."""

    if not isinstance(records, list):
        raise TypeError("Records must be a list.")

    if len(records) > BATCH_SIZE:
        raise ValueError(
            f"Batch size {len(records)} exceeds "
            f"BATCH_SIZE={BATCH_SIZE}."
        )

    record_ids = set()

    for index, record in enumerate(records):

        if not isinstance(record, dict):
            raise TypeError(
                f"Record at index {index} must be a dictionary."
            )

        record_id = generate_record_id(record)

        if record_id in record_ids:
            raise ValueError(
                f"Duplicate source identity at index {index}."
            )

        record_ids.add(record_id)

        if record.get("_id") != record_id:
            raise ValueError(
                f"Invalid record ID at index {index}."
            )

    return True


# ============================================================
# 5. DOCUMENT COMPARISON
# ============================================================

def documents_match(existing, incoming):
    """
    Compare complete documents, excluding MongoDB _id.

    This prevents an existing document with the same source
    identity but different transformed content from being
    incorrectly classified as successful.
    """

    if existing is None or incoming is None:
        return False

    existing_data = dict(existing)
    incoming_data = dict(incoming)

    existing_data.pop("_id", None)
    incoming_data.pop("_id", None)

    return existing_data == incoming_data


# ============================================================
# 6. BATCH PROGRESS MANAGEMENT
# ============================================================

def record_batch_progress(
    progress_collection,
    batch_number,
    inserted_count,
    failed_count,
    unresolved_count,
    status,
    batch_size,
    resume_mode,
    newly_inserted_count=None,
    existing_matched_count=0,
    verified_after_uncertain_write_count=0,
):
    """
    Persist detailed and backward-compatible batch accounting.
    """

    existing_matched_count = validate_batch_counter(
        existing_matched_count,
        "existing_matched_count",
    )

    verified_after_uncertain_write_count = validate_batch_counter(
        verified_after_uncertain_write_count,
        "verified_after_uncertain_write_count",
    )

    if newly_inserted_count is None:
        newly_inserted_count = (
            inserted_count
            - existing_matched_count
            - verified_after_uncertain_write_count
        )

    counters = {
        "inserted_count": inserted_count,
        "newly_inserted_count": newly_inserted_count,
        "existing_matched_count": existing_matched_count,
        "verified_after_uncertain_write_count": verified_after_uncertain_write_count,
        "failed_count": failed_count,
        "unresolved_count": unresolved_count,
        "batch_size": batch_size,
    }

    for name, value in counters.items():
        validate_batch_counter(value, name)

    expected_successful = (
        newly_inserted_count
        + existing_matched_count
        + verified_after_uncertain_write_count
    )

    if inserted_count != expected_successful:
        raise ValueError(
            "Successful record accounting is inconsistent."
        )

    if inserted_count + failed_count + unresolved_count != batch_size:
        raise ValueError(
            "Batch accounting does not equal batch size."
        )

    now = datetime.now(timezone.utc)

    progress_collection.update_one(
        {"batch_number": batch_number},
        {
            "$set": {
                "batch_number": batch_number,
                "batch_size": batch_size,
                "inserted_count": inserted_count,
                "newly_inserted_count": newly_inserted_count,
                "existing_matched_count": existing_matched_count,
                "verified_after_uncertain_write_count": verified_after_uncertain_write_count,
                "failed_count": failed_count,
                "unresolved_count": unresolved_count,
                "status": status,
                "resume_mode": resume_mode,
                "updated_at": now,
            },
            "$setOnInsert": {
                "created_at": now,
            },
        },
        upsert=True,
    )


def validate_batch_counter(value, field_name):
    """Validate non-negative integer batch counters."""

    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < 0
    ):
        raise ValueError(
            f"{field_name} must be a non-negative integer."
        )

    return value


def get_batch_progress(progress_collection, batch_number):
    """Retrieve stored batch progress."""

    return progress_collection.find_one(
        {"batch_number": batch_number},
        {"_id": 0},
    )


# ============================================================
# 7. ACTUAL DATABASE RECONCILIATION
# ============================================================

def reconcile_batch_records(collection, records):
    """
    Compare every incoming record with actual MongoDB contents.

    Returns:
        matching_count
        missing_records
        collision_count
    """

    if not records:
        return 0, [], 0

    record_ids = [
        record["_id"]
        for record in records
    ]

    existing_documents = collection.find(
        {"_id": {"$in": record_ids}}
    )

    existing_map = {
        document["_id"]: document
        for document in existing_documents
    }

    matching_count = 0
    collision_count = 0
    missing_records = []

    for record in records:

        existing = existing_map.get(record["_id"])

        if existing is None:
            missing_records.append(record)

        elif documents_match(existing, record):
            matching_count += 1

        else:
            collision_count += 1

    return (
        matching_count,
        missing_records,
        collision_count,
    )


# ============================================================
# 8. BATCH INSERTION
# ============================================================


def insert_batch(collection, records):
    """
    Insert missing records without replacing existing documents.
    """

    if not records:
        return 0

    result = collection.insert_many(
        records,
        ordered=ORDERED_INSERTION,
    )

    inserted_count = len(result.inserted_ids)

    if inserted_count != len(records):
        raise RuntimeError(
            f"MongoDB acknowledged {inserted_count} of "
            f"{len(records)} submitted records."
        )

    return inserted_count


# ============================================================
# 9. BULK WRITE ERROR RECONCILIATION
# ============================================================

def handle_bulk_write_error(
    error,
    collection,
    missing_records,
    existing_matched_count=0,
):
    """
    Reconcile partial writes.

    Documents confirmed as newly inserted are counted from
    MongoDB's nInserted acknowledgement.

    Matching documents without insertion attribution are placed
    in verified_after_uncertain_write_count.
    """

    details = error.details or {}

    write_errors = (
        details.get("writeErrors", [])
        if isinstance(details, dict)
        else []
    )

    failed_indexes = {
        item.get("index")
        for item in write_errors
        if isinstance(item, dict)
        and isinstance(item.get("index"), int)
        and not isinstance(item.get("index"), bool)
        and 0 <= item.get("index") < len(missing_records)
    }

    if not missing_records:
        return {
            "newly_inserted_count": 0,
            "existing_matched_count": existing_matched_count,
            "verified_after_uncertain_write_count": 0,
            "failed_count": 0,
            "unresolved_count": 0,
        }

    existing_documents = collection.find(
        {
            "_id": {
                "$in": [
                    record["_id"]
                    for record in missing_records
                ]
            }
        }
    )

    existing_map = {
        document["_id"]: document
        for document in existing_documents
    }

    matching_count = 0
    collision_count = 0

    for record in missing_records:

        existing = existing_map.get(record["_id"])

        if existing is None:
            continue

        if documents_match(existing, record):
            matching_count += 1
        else:
            collision_count += 1

    reported_inserted = details.get("nInserted")

    if (
        not isinstance(reported_inserted, int)
        or isinstance(reported_inserted, bool)
        or reported_inserted < 0
        or reported_inserted > matching_count
    ):
        raise RuntimeError(
            "MongoDB nInserted cannot be reconciled "
            "with verified matching documents."
        )

    newly_inserted_count = reported_inserted

    verified_after_uncertain_write_count = (
        matching_count - newly_inserted_count
    )

    failed_count = 0
    unresolved_count = collision_count

    for index, record in enumerate(missing_records):

        if record["_id"] in existing_map:
            continue

        if index in failed_indexes:
            failed_count += 1
        else:
            unresolved_count += 1

    return {
        "newly_inserted_count": newly_inserted_count,
        "existing_matched_count": existing_matched_count,
        "verified_after_uncertain_write_count": verified_after_uncertain_write_count,
        "failed_count": failed_count,
        "unresolved_count": unresolved_count,
    }


# ============================================================
# 10. SAFE INSERTION WITH RECONCILIATION AND RETRIES
# ============================================================

def insert_missing_records(
    collection,
    missing_records,
    existing_matched_count=0,
):
    """
    Insert missing records and reconcile uncertain write outcomes.

    Records found after a lost acknowledgement are kept separate
    from documents confirmed to exist before the write attempt.
    """

    newly_inserted_count = 0
    verified_after_uncertain_write_count = 0

    failed_count = 0
    unresolved_count = 0

    pending_records = list(missing_records)
    attempt = 0

    while pending_records:

        try:

            inserted_now = insert_batch(
                collection,
                pending_records,
            )

            newly_inserted_count += inserted_now
            pending_records = []

        except BulkWriteError as error:

            return handle_bulk_write_error(
                error=error,
                collection=collection,
                missing_records=pending_records,
                existing_matched_count=existing_matched_count,
            )

        except PyMongoError as write_error:

            # The write may have succeeded despite a lost acknowledgement.
            # Reconcile before retrying.

            try:

                (
                    matching_count,
                    still_missing,
                    collision_count,
                ) = reconcile_batch_records(
                    collection,
                    pending_records,
                )

            except PyMongoError as reconciliation_error:

                raise RuntimeError(
                    "MongoDB write outcome could not be reconciled safely."
                ) from reconciliation_error

            verified_after_uncertain_write_count += matching_count
            unresolved_count += collision_count

            if not still_missing:
                pending_records = []
                break

            if attempt >= MAX_BATCH_RETRIES:

                unresolved_count += len(still_missing)
                pending_records = []
                break

            pending_records = still_missing
            attempt += 1

            print(
                f"Retry {attempt}/{MAX_BATCH_RETRIES}: "
                f"{len(pending_records):,} confirmed missing records."
            )

    return {
        "newly_inserted_count": newly_inserted_count,
        "existing_matched_count": existing_matched_count,
        "verified_after_uncertain_write_count": verified_after_uncertain_write_count,
        "failed_count": failed_count,
        "unresolved_count": unresolved_count,
    }


# ============================================================
# 11. MAIN INGESTION ENGINE
# ============================================================

def run_mongodb_ingestion(resume=None):
    """
    Execute procurement ingestion with precise attribution counters.
    """

    if resume is None:
        resume = ENABLE_RESUME

    if not isinstance(resume, bool):
        raise TypeError("resume must be a boolean.")

    client, collection, progress_collection = (
        get_mongodb_collection()
    )

    newly_inserted_total = 0
    existing_matched_total = 0
    verified_after_uncertain_total = 0
    failed_total = 0
    unresolved_total = 0

    batch_number = 0
    processed_total = 0

    try:

        print("\n" + "=" * 65)
        print("PENNY AI - MONGODB INGESTION")
        print("=" * 65)

        print(f"Resume mode: {resume}")
        print(f"Batch size: {BATCH_SIZE:,}")
        print(f"Expected records: {EXPECTED_RECORD_COUNT:,}")
        print(f"Maximum retries: {MAX_BATCH_RETRIES}")
        print("=" * 65)

        for batch in prepare_bson_batches():

            normalize_batch_for_bson(batch)
            batch_number += 1

            assign_record_ids(batch)
            validate_batch_records(batch)

            batch_size = len(batch)
            processed_total += batch_size

            if batch_size == 0:
                continue

            if resume and ENABLE_BATCH_PROGRESS_TRACKING:

                previous_progress = get_batch_progress(
                    progress_collection,
                    batch_number,
                )

                if (
                    previous_progress
                    and previous_progress.get("status")
                    == PROGRESS_STATUS_COMPLETED
                ):
                    print(
                        f"Batch {batch_number}: "
                        "completion checkpoint found; "
                        "verifying MongoDB contents."
                    )

            # Confirm records already present before writing.

            try:

                (
                    existing_count,
                    missing_records,
                    collision_count,
                ) = reconcile_batch_records(
                    collection,
                    batch,
                )

            except PyMongoError as error:

                raise RuntimeError(
                    f"Could not reconcile batch {batch_number}."
                ) from error

            newly_inserted_count = 0
            existing_matched_count = existing_count
            verified_after_uncertain_write_count = 0

            failed_count = 0
            unresolved_count = collision_count

            # Insert missing records.

            if missing_records:

                result = insert_missing_records(
                    collection=collection,
                    missing_records=missing_records,
                    existing_matched_count=existing_count,
                )

                newly_inserted_count = (
                    result["newly_inserted_count"]
                )

                existing_matched_count = (
                    result["existing_matched_count"]
                )

                verified_after_uncertain_write_count = (
                    result["verified_after_uncertain_write_count"]
                )

                failed_count = result["failed_count"]

                unresolved_count += result["unresolved_count"]

            # Preserve legacy successful counter.

            inserted_count = (
                newly_inserted_count
                + existing_matched_count
                + verified_after_uncertain_write_count
            )

            accounted_count = (
                inserted_count
                + failed_count
                + unresolved_count
            )

            if accounted_count > batch_size:

                raise RuntimeError(
                    f"Over-accounting in batch {batch_number}: "
                    f"{accounted_count} versus {batch_size}."
                )

            if accounted_count < batch_size:

                unresolved_count += batch_size - accounted_count

            if (
                inserted_count + failed_count + unresolved_count
                != batch_size
            ):
                raise RuntimeError(
                    f"Batch {batch_number} accounting validation failed."
                )

            if unresolved_count:
                status = PROGRESS_STATUS_UNRESOLVED

            elif failed_count:
                status = PROGRESS_STATUS_PARTIAL

            else:
                status = PROGRESS_STATUS_COMPLETED

            # Save batch progress.

            if ENABLE_BATCH_PROGRESS_TRACKING:

                record_batch_progress(
                    progress_collection=progress_collection,
                    batch_number=batch_number,
                    inserted_count=inserted_count,
                    newly_inserted_count=newly_inserted_count,
                    existing_matched_count=existing_matched_count,
                    verified_after_uncertain_write_count=verified_after_uncertain_write_count,
                    failed_count=failed_count,
                    unresolved_count=unresolved_count,
                    status=status,
                    batch_size=batch_size,
                    resume_mode=resume,
                )

            # Update totals.

            newly_inserted_total += newly_inserted_count
            existing_matched_total += existing_matched_count
            verified_after_uncertain_total += (
                verified_after_uncertain_write_count
            )

            failed_total += failed_count
            unresolved_total += unresolved_count

            print(
                f"Batch {batch_number}: "
                f"new={newly_inserted_count:,}, "
                f"existing={existing_matched_count:,}, "
                f"verified-after-uncertain={verified_after_uncertain_write_count:,}, "
                f"failed={failed_count:,}, "
                f"unresolved={unresolved_count:,}, "
                f"status={status}"
            )

        # Validate total source count.

        if processed_total != EXPECTED_RECORD_COUNT:

            raise RuntimeError(
                f"Expected {EXPECTED_RECORD_COUNT:,}, "
                f"processed {processed_total:,}."
            )

        successful_total = (
            newly_inserted_total
            + existing_matched_total
            + verified_after_uncertain_total
        )

        accounted_total = (
            successful_total
            + failed_total
            + unresolved_total
        )

        if accounted_total != processed_total:

            raise RuntimeError(
                "Final accounting mismatch: "
                f"processed={processed_total:,}, "
                f"accounted={accounted_total:,}."
            )

        report = generate_ingestion_report(
            newly_inserted_count=newly_inserted_total,
            existing_matched_count=existing_matched_total,
            verified_after_uncertain_write_count=verified_after_uncertain_total,
            failed_count=failed_total,
            unresolved_count=unresolved_total,
            total_records=processed_total,
        )

        print_ingestion_report(report)

        return report

    finally:

        client.close()
