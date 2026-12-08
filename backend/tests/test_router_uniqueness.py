"""Regression test ensuring API routes and OpenAPI operation IDs are unique."""

from collections import Counter

from fastapi.routing import APIRoute

from main import app


def test_no_duplicate_method_path_routes() -> None:
    """Every (HTTP method, path) pair in the FastAPI app must be registered once."""
    seen: Counter[tuple[str, str]] = Counter()
    for route in app.routes:
        if isinstance(route, APIRoute):
            for method in route.methods or set():
                seen[(method, route.path)] += 1

    duplicates = {pair: count for pair, count in seen.items() if count > 1}
    assert not duplicates, f"Duplicate (method, path) routes found: {duplicates}"


def test_no_duplicate_openapi_operation_ids() -> None:
    """Every OpenAPI operationId must be unique across the generated schema."""
    schema = app.openapi()
    operation_ids: list[str] = []
    for path_item in schema.get("paths", {}).values():
        for operation in path_item.values():
            if isinstance(operation, dict) and "operationId" in operation:
                operation_ids.append(operation["operationId"])

    counts = Counter(operation_ids)
    duplicates = {op_id: count for op_id, count in counts.items() if count > 1}
    assert not duplicates, f"Duplicate OpenAPI operationIds found: {duplicates}"
