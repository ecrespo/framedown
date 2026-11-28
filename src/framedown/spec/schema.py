"""JSON Schema of the `Video` model (REQ-PARSE-004)."""

import json

from framedown.spec.models import Video

SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"


def video_json_schema() -> str:
    schema = Video.model_json_schema(mode="validation")
    schema = {"$schema": SCHEMA_DIALECT, **schema}
    return json.dumps(schema, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
