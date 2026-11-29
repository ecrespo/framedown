"""T-107 — JSON Schema generated from the models is stable (REQ-PARSE-004)."""

import json

import pytest
from syrupy.assertion import SnapshotAssertion

from framedown.spec.schema import video_json_schema


@pytest.mark.req("REQ-PARSE-004")
def test_schema_is_byte_stable_and_matches_snapshot(snapshot: SnapshotAssertion) -> None:
    first = video_json_schema()
    assert first == video_json_schema()
    data = json.loads(first)
    assert data["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert data["title"] == "Video"
    assert first == snapshot
