"""
Comparator Module
Deep comparison of API responses with configurable ignore paths.
"""

from deepdiff import DeepDiff
import copy


def apply_response_mapping(legacy_body, mapping_dict):
    """
    Apply a mapping dictionary to transform legacy response keys to match new response keys.
    Format of mapping_dict: {"legacy_key": "new_key", "nested.old_key": "nested.new_key"}
    """
    if not mapping_dict or not isinstance(legacy_body, dict):
        return legacy_body

    mapped_body = copy.deepcopy(legacy_body)

    def set_value_by_path(d, path, value):
        keys = path.split('.')
        for key in keys[:-1]:
            if key not in d or not isinstance(d[key], dict):
                d[key] = {}
            d = d[key]
        d[keys[-1]] = value

    def get_value_by_path(d, path):
        keys = path.split('.')
        for key in keys:
            if isinstance(d, dict) and key in d:
                d = d[key]
            else:
                return None, False
        return d, True

    def delete_value_by_path(d, path):
        keys = path.split('.')
        for key in keys[:-1]:
            if isinstance(d, dict) and key in d:
                d = d[key]
            else:
                return
        if isinstance(d, dict) and keys[-1] in d:
            del d[keys[-1]]

    for legacy_path, new_path in mapping_dict.items():
        val, exists = get_value_by_path(mapped_body, legacy_path)
        if exists:
            if legacy_path != new_path:
                delete_value_by_path(mapped_body, legacy_path)
            set_value_by_path(mapped_body, new_path, val)

    return mapped_body


def compare_responses(legacy_body, new_body, ignore_paths=None, response_mapping=None):
    """
    Deep compare two normalized API response bodies.

    Args:
        legacy_body: Normalized response dict from legacy API
        new_body: Normalized response dict from new API
        ignore_paths: List of dot-separated paths to ignore (e.g., ["root.timestamp", "root.requestId"])
        response_mapping: Dict mapping legacy keys to new keys.

    Returns:
        dict with keys:
            - is_match: bool
            - summary: short text summary
            - differences: dict of categorized changes
            - diff_count: total number of differences
    """
    if response_mapping:
        legacy_body = apply_response_mapping(legacy_body, response_mapping)
    if legacy_body is None and new_body is None:
        return {
            "is_match": True,
            "summary": "Both responses are empty",
            "differences": {},
            "diff_count": 0,
        }

    if legacy_body is None or new_body is None:
        return {
            "is_match": False,
            "summary": "One response is empty while the other is not",
            "differences": {
                "missing_response": {
                    "legacy": "empty" if legacy_body is None else "present",
                    "new": "empty" if new_body is None else "present",
                }
            },
            "diff_count": 1,
        }

    # Build exclude paths for DeepDiff
    exclude_paths = set()
    if ignore_paths:
        for path in ignore_paths:
            # Convert dot notation to DeepDiff root notation
            parts = path.strip().split(".")
            dd_path = "root"
            for part in parts:
                if part == "root":
                    continue
                dd_path += f"['{part}']"
            exclude_paths.add(dd_path)

    try:
        diff = DeepDiff(
            legacy_body,
            new_body,
            ignore_order=True,
            exclude_paths=exclude_paths if exclude_paths else None,
            verbose_level=2,
        )
    except Exception as e:
        return {
            "is_match": False,
            "summary": f"Comparison error: {str(e)}",
            "differences": {"error": str(e)},
            "diff_count": 1,
        }

    if not diff:
        return {
            "is_match": True,
            "summary": "Responses match perfectly",
            "differences": {},
            "diff_count": 0,
        }

    # Parse DeepDiff results into readable categories
    differences = {}
    diff_count = 0

    # Values changed
    if "values_changed" in diff:
        changes = {}
        for path, detail in diff["values_changed"].items():
            clean_path = _clean_path(path)
            changes[clean_path] = {
                "legacy_value": _safe_str(detail.get("old_value")),
                "new_value": _safe_str(detail.get("new_value")),
            }
            diff_count += 1
        differences["values_changed"] = changes

    # Type changes
    if "type_changes" in diff:
        changes = {}
        for path, detail in diff["type_changes"].items():
            clean_path = _clean_path(path)
            changes[clean_path] = {
                "legacy_value": f"{_safe_str(detail.get('old_value'))} ({detail.get('old_type', '?').__name__})",
                "new_value": f"{_safe_str(detail.get('new_value'))} ({detail.get('new_type', '?').__name__})",
            }
            diff_count += 1
        differences["type_changes"] = changes

    # Items added in new response
    if "dictionary_item_added" in diff:
        added = {}
        for path in diff["dictionary_item_added"]:
            clean_path = _clean_path(path)
            added[clean_path] = _safe_str(diff["dictionary_item_added"][path])
            diff_count += 1
        differences["added_in_new"] = added

    # Items removed from new response (present in legacy only)
    if "dictionary_item_removed" in diff:
        removed = {}
        for path in diff["dictionary_item_removed"]:
            clean_path = _clean_path(path)
            removed[clean_path] = _safe_str(diff["dictionary_item_removed"][path])
            diff_count += 1
        differences["removed_from_new"] = removed

    # Iterable item added
    if "iterable_item_added" in diff:
        added = {}
        for path in diff["iterable_item_added"]:
            clean_path = _clean_path(path)
            added[clean_path] = _safe_str(diff["iterable_item_added"][path])
            diff_count += 1
        differences["items_added_in_new"] = added

    # Iterable item removed
    if "iterable_item_removed" in diff:
        removed = {}
        for path in diff["iterable_item_removed"]:
            clean_path = _clean_path(path)
            removed[clean_path] = _safe_str(diff["iterable_item_removed"][path])
            diff_count += 1
        differences["items_removed_from_new"] = removed

    # Build summary
    parts = []
    if "values_changed" in differences:
        parts.append(f"{len(differences['values_changed'])} value(s) changed")
    if "type_changes" in differences:
        parts.append(f"{len(differences['type_changes'])} type(s) changed")
    if "added_in_new" in differences:
        parts.append(f"{len(differences['added_in_new'])} field(s) added")
    if "removed_from_new" in differences:
        parts.append(f"{len(differences['removed_from_new'])} field(s) removed")
    if "items_added_in_new" in differences:
        parts.append(f"{len(differences['items_added_in_new'])} item(s) added")
    if "items_removed_from_new" in differences:
        parts.append(f"{len(differences['items_removed_from_new'])} item(s) removed")

    summary = "; ".join(parts) if parts else "Differences found"

    return {
        "is_match": False,
        "summary": summary,
        "differences": differences,
        "diff_count": diff_count,
    }


def compare_status_codes(legacy_code, new_code):
    """Compare HTTP status codes between legacy and new responses."""
    if legacy_code == new_code:
        return {"is_match": True, "legacy": legacy_code, "new": new_code}
    return {"is_match": False, "legacy": legacy_code, "new": new_code}


def _clean_path(path):
    """Convert DeepDiff root path to readable dot notation."""
    return (
        str(path)
        .replace("root", "")
        .replace("['", ".")
        .replace("']", "")
        .replace("[", "[")
        .replace("]", "]")
        .lstrip(".")
    )


def _safe_str(value):
    """Convert value to string safely, truncating long values."""
    s = str(value)
    if len(s) > 500:
        return s[:500] + "... (truncated)"
    return s
