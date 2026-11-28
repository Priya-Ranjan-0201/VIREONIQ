"""
JSON Parsing Security & Parser Bomb Defenses
Enforces maximum depth recursion limits and payload structural integrity.
"""
import json
from typing import Any


MAX_ALLOWED_JSON_DEPTH = 10


def check_json_depth(obj: Any, max_depth: int = MAX_ALLOWED_JSON_DEPTH, current_depth: int = 1) -> None:
    """
    Recursively check JSON objects and arrays to prevent stack overflow DoS
    attacks via deeply nested JSON bombs.
    """
    if current_depth > max_depth:
        raise ValueError(f"JSON structural depth exceeded maximum allowed limit of {max_depth} levels.")

    if isinstance(obj, dict):
        for v in obj.values():
            if isinstance(v, (dict, list)):
                check_json_depth(v, max_depth, current_depth + 1)
    elif isinstance(obj, list):
        for item in obj:
            if isinstance(item, (dict, list)):
                check_json_depth(item, max_depth, current_depth + 1)


def safe_json_loads(json_str: str, max_depth: int = MAX_ALLOWED_JSON_DEPTH) -> Any:
    """Safely loads and validates JSON string depth."""
    parsed = json.loads(json_str)
    check_json_depth(parsed, max_depth=max_depth)
    return parsed
