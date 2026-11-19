from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from backend.api import main


class FakeCollection:
    def __init__(self):
        self.pipelines = []
        self.aggregate_options = []

    def aggregate(self, pipeline, **kwargs):
        self.pipelines.append(pipeline)
        self.aggregate_options.append(kwargs)

        if len(self.pipelines) == 1:
            return [
                {
                    "normalized_item_name": "medical supplies",
                    "line_item_count": 3838,
                    "order_count": 3688,
                }
            ]

        if len(self.pipelines) == 2:
            return [
                {
                    "_id": "medical supplies",
                    "display_name": "medical supplies",
                }
            ]

        raise AssertionError("Unexpected additional aggregation.")

    def count_documents(self, filters):
        return 0


@pytest.fixture
def api_client():
    collection = FakeCollection()
    main.app.dependency_overrides[main.get_collection] = lambda: collection

    try:
        with TestClient(main.app) as client:
            yield client, collection
    finally:
        main.app.dependency_overrides.clear()


def test_top_line_items_helper_builds_normalized_read_only_pipeline():
    collection = FakeCollection()

    filters = {
        "Creation_Date_BSON": {
            "$gte": datetime(2012, 1, 1),
            "$lt": datetime(2016, 1, 1),
        }
    }

    rows = main._top_line_items(
        collection,
        limit=7,
        filters=filters,
    )

    assert rows[0]["item_name"] == "Medical Supplies"
    assert rows[0]["line_item_count"] == 3838
    assert rows[0]["order_count"] == 3688

    assert collection.aggregate_options == [
        {"allowDiskUse": True},
        {"allowDiskUse": True},
    ]

    assert len(collection.pipelines) == 2

    pipeline = collection.pipelines[0]
    assert len(pipeline) == 7

    match = pipeline[0]["$match"]
    assert match["Creation_Date_BSON"] == filters["Creation_Date_BSON"]
    assert match["Item Name"] == {"$type": "string"}
    assert match["Purchase Order Number"] == {"$type": "string"}
    assert match["Supplier Code"] == {"$type": "number"}
    assert match["Department Name"] == {"$type": "string"}

    set_stage = pipeline[1]["$set"]
    assert set_stage["_normalized_item_name"] == {
        "$toLower": {
            "$trim": {"input": "$Item Name"}
        }
    }

    assert pipeline[2] == {
        "$match": {"_normalized_item_name": {"$ne": ""}}
    }

    group = pipeline[3]["$group"]
    assert group["_id"] == "$_normalized_item_name"
    assert group["line_item_count"] == {"$sum": 1}
    assert group["orders"] == {
        "$addToSet": {
            "purchase_order_number": "$Purchase Order Number",
            "supplier_code": "$Supplier Code",
            "department_name": "$Department Name",
        }
    }

    projection = pipeline[4]["$project"]
    assert projection["order_count"] == {"$size": "$orders"}

    assert pipeline[5]["$sort"] == {
        "line_item_count": -1,
        "order_count": -1,
        "normalized_item_name": 1,
    }
    assert pipeline[6] == {"$limit": 7}

    variant_pipeline = collection.pipelines[1]
    assert variant_pipeline[0]["$match"] == match
    assert variant_pipeline[2]["$match"] == {
        "_normalized_item_name": {"$in": ["medical supplies"]}
    }
    assert variant_pipeline[4]["$sort"] == {
        "variant_records": -1,
        "_id.display": 1,
    }
    assert variant_pipeline[5]["$group"]["display_name"] == {
        "$first": "$_id.display"
    }


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("medical supplies", "Medical Supplies"),
        ("medical vocational training services", "Medical Vocational Training Services"),
        ("ew", "EW"),
        ("tra", "TRA"),
        ("toner", "Toner"),
        ("usb cable", "USB Cable"),
    ],
)
def test_line_item_display_name_formatting(source, expected):
    assert main._format_line_item_name(source) == expected


def test_top_line_items_endpoint_returns_ranked_items_and_date_filters(
    api_client,
    monkeypatch,
):
    client, _ = api_client
    captured = {}

    rows = [
        {
            "item_name": "Medical Supplies",
            "line_item_count": 3838,
            "order_count": 3688,
        },
        {
            "item_name": "Contract",
            "line_item_count": 3103,
            "order_count": 3100,
        },
    ]

    def fake_top_line_items(collection, limit, filters=None):
        captured["limit"] = limit
        captured["filters"] = filters
        return rows[:limit]

    monkeypatch.setattr(main, "_top_line_items", fake_top_line_items)

    response = client.get(
        "/api/analytics/top-line-items",
        params={
            "limit": 5,
            "start_date": "2012-01-01",
            "end_date": "2015-12-31",
        },
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["item_name_field"] == "Item Name"
    assert payload["start_date"] == "2012-01-01"
    assert payload["end_date"] == "2015-12-31"
    assert "not physical quantity" in payload["metric"]
    assert payload["top_line_items"] == rows

    assert captured["limit"] == 5
    assert captured["filters"] == {
        "Creation_Date_BSON": {
            "$gte": datetime(2012, 1, 1),
            "$lt": datetime(2016, 1, 1),
        }
    }


def test_top_line_items_endpoint_rejects_invalid_limit_and_reversed_dates(
    api_client,
):
    client, _ = api_client

    invalid_limit = client.get(
        "/api/analytics/top-line-items",
        params={"limit": 51},
    )
    assert invalid_limit.status_code == 422

    reversed_dates = client.get(
        "/api/analytics/top-line-items",
        params={
            "start_date": "2015-12-31",
            "end_date": "2012-01-01",
        },
    )
    assert reversed_dates.status_code == 422


def test_ask_top_line_items_returns_ranked_data_and_applies_date_range(
    api_client,
    monkeypatch,
):
    client, _ = api_client
    captured = {}

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: (
            {
                "intent": "top_line_items",
                "start_date": "2012-01-01",
                "end_date": "2015-12-31",
            },
            "test",
        ),
    )

    rows = [
        {
            "item_name": "Medical Supplies",
            "line_item_count": 3838,
            "order_count": 3688,
        }
    ]

    def fake_top_line_items(collection, limit, filters=None):
        captured["limit"] = limit
        captured["filters"] = filters
        return rows

    monkeypatch.setattr(main, "_top_line_items", fake_top_line_items)

    response = client.post(
        "/api/ask",
        json={
            "question": (
                "Which items are ordered most often "
                "from 2012-01-01 to 2015-12-31?"
            )
        },
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["intent"] == "top_line_items"
    assert payload["planner"] == "test"
    assert payload["data"]["top_line_items"] == rows
    assert payload["data"]["start_date"] == "2012-01-01"
    assert payload["data"]["end_date"] == "2015-12-31"
    assert payload["data"]["metric"] == "line_item_record_count"

    assert "not physical" in payload["answer"]
    assert captured["limit"] == 10
    assert captured["filters"] == {
        "Creation_Date_BSON": {
            "$gte": datetime(2012, 1, 1),
            "$lt": datetime(2016, 1, 1),
        }
    }


def test_ask_top_line_items_handles_empty_results(api_client, monkeypatch):
    client, _ = api_client

    monkeypatch.setattr(
        main,
        "plan_question",
        lambda question: (
            {"intent": "top_line_items"},
            "test",
        ),
    )

    monkeypatch.setattr(
        main,
        "_top_line_items",
        lambda collection, limit, filters=None: [],
    )

    response = client.post(
        "/api/ask",
        json={"question": "Show top line items"},
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["intent"] == "top_line_items"
    assert payload["data"]["top_line_items"] == []
    assert payload["answer"] == (
        "No matching procurement item names were found."
    )
