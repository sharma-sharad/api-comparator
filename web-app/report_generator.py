"""
Report Generator Module
Generates summary statistics and downloadable CSV reports from test results.
"""

import json
import pandas as pd


def generate_summary(results):
    """
    Generate summary statistics from test results.

    Args:
        results: List of processed test result dicts (from process_test_result)

    Returns:
        dict with keys: total, matched, mismatched, errors
    """
    total = len(results)
    matched = sum(1 for r in results if r["status"] == "MATCH")
    mismatched = sum(1 for r in results if r["status"] == "MISMATCH")
    errors = sum(1 for r in results if r["status"] == "ERROR")

    return {
        "total": total,
        "matched": matched,
        "mismatched": mismatched,
        "errors": errors,
        "match_rate": f"{(matched / total * 100):.1f}%" if total > 0 else "N/A",
    }


def process_test_result(test_execution, comparison_result, status_comparison):
    """
    Process a single test execution into a report-ready format.

    Args:
        test_execution: dict from api_client.execute_test_case
        comparison_result: dict from comparator.compare_responses
        status_comparison: dict from comparator.compare_status_codes

    Returns:
        dict with standardized report fields
    """
    legacy = test_execution["legacy_result"]
    new = test_execution["new_result"]

    # Determine overall status
    if legacy.get("error") or new.get("error"):
        status = "ERROR"
        error_msg = legacy.get("error") or new.get("error")
    elif not comparison_result["is_match"] or not status_comparison["is_match"]:
        status = "MISMATCH"
        error_msg = None
    else:
        status = "MATCH"
        error_msg = None

    return {
        "test_name": test_execution["test_name"],
        "api_type": test_execution["api_type"],
        "status": status,
        "legacy_status_code": legacy.get("status_code"),
        "new_status_code": new.get("status_code"),
        "status_code_match": status_comparison["is_match"],
        "legacy_elapsed_ms": legacy.get("elapsed_ms"),
        "new_elapsed_ms": new.get("elapsed_ms"),
        "body_match": comparison_result["is_match"],
        "diff_count": comparison_result["diff_count"],
        "diff_summary": comparison_result["summary"],
        "differences": comparison_result["differences"],
        "legacy_raw": legacy.get("raw_body", ""),
        "new_raw": new.get("raw_body", ""),
        "legacy_body": legacy.get("body"),
        "new_body": new.get("body"),
        "error": error_msg,
    }


def generate_csv_report(results):
    """
    Generate a pandas DataFrame suitable for CSV download.

    Args:
        results: List of processed test result dicts

    Returns:
        pandas DataFrame with report columns
    """
    rows = []
    for r in results:
        rows.append(
            {
                "Test Name": r["test_name"],
                "API Type": r["api_type"],
                "Status": r["status"],
                "Legacy Status Code": r["legacy_status_code"],
                "New Status Code": r["new_status_code"],
                "Status Code Match": "✓" if r["status_code_match"] else "✗",
                "Body Match": "✓" if r["body_match"] else "✗",
                "Diff Count": r["diff_count"],
                "Diff Summary": r["diff_summary"],
                "Legacy Response Time (ms)": r["legacy_elapsed_ms"],
                "New Response Time (ms)": r["new_elapsed_ms"],
                "Diff Details": json.dumps(r["differences"], indent=2)
                if r["differences"]
                else "",
                "Error": r.get("error", ""),
            }
        )

    return pd.DataFrame(rows)


def generate_csv_string(df):
    """Convert a DataFrame to a CSV string for download."""
    return df.to_csv(index=False)
