"""
API Comparison Testing Framework
Streamlit application for bulk testing and comparing legacy vs new API responses.
"""

import streamlit as st
import pandas as pd
import json
import time
from api_client import execute_test_case
from comparator import compare_responses, compare_status_codes
from report_generator import process_test_result, generate_summary, generate_csv_report, generate_csv_string

# --- Page Config ---
st.set_page_config(
    page_title="API Comparator",
    page_icon="🔀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="st-"] { font-family: 'Inter', sans-serif; }

.main-header {
    background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
    padding: 2rem 2.5rem; border-radius: 16px; margin-bottom: 1.5rem;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}
.main-header h1 { color: #fff; font-size: 2rem; margin: 0; }
.main-header p { color: #a5b4fc; margin: 0.3rem 0 0 0; font-size: 1rem; }

.metric-card {
    background: linear-gradient(135deg, #1e1e2e, #2a2a3e);
    border: 1px solid rgba(255,255,255,0.08); border-radius: 12px;
    padding: 1.2rem 1.5rem; text-align: center;
    box-shadow: 0 4px 16px rgba(0,0,0,0.2);
}
.metric-card .label { color: #94a3b8; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 1px; }
.metric-card .value { font-size: 2rem; font-weight: 700; margin: 0.3rem 0; }
.metric-card .value.green { color: #4ade80; }
.metric-card .value.red { color: #f87171; }
.metric-card .value.yellow { color: #fbbf24; }
.metric-card .value.blue { color: #60a5fa; }

.status-match { background: #064e3b; color: #6ee7b7; padding: 3px 10px; border-radius: 6px; font-weight: 600; font-size: 0.8rem; }
.status-mismatch { background: #7f1d1d; color: #fca5a5; padding: 3px 10px; border-radius: 6px; font-weight: 600; font-size: 0.8rem; }
.status-error { background: #78350f; color: #fde68a; padding: 3px 10px; border-radius: 6px; font-weight: 600; font-size: 0.8rem; }

.diff-section { background: #1a1a2e; border: 1px solid #333; border-radius: 10px; padding: 1rem; margin: 0.5rem 0; }
.diff-header { color: #c084fc; font-weight: 600; margin-bottom: 0.5rem; }

div[data-testid="stTabs"] button[aria-selected="true"] {
    background: linear-gradient(135deg, #6366f1, #8b5cf6); color: white !important;
    border-radius: 8px 8px 0 0; font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

# --- Header ---
st.markdown("""
<div class="main-header">
    <h1>🔀 API Comparison Testing Framework</h1>
    <p>Compare legacy & new API responses · REST & SOAP · Bulk testing with reports</p>
</div>
""", unsafe_allow_html=True)

# --- Sidebar ---
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    timeout = st.slider("Request Timeout (seconds)", 5, 120, 30)
    ignore_paths_str = st.text_area(
        "Ignore Paths (one per line)",
        placeholder="e.g.\ntimestamp\nrequestId\nroot.metadata.date",
        help="Dot-separated JSON paths to skip during comparison"
    )
    ignore_paths = [p.strip() for p in ignore_paths_str.split("\n") if p.strip()] if ignore_paths_str else []

    st.markdown("---")
    st.markdown("### 📄 CSV Template")
    with open("sample_tests.csv", "r") as f:
        sample_csv = f.read()
    st.download_button("⬇️ Download Sample CSV", sample_csv, "sample_tests.csv", "text/csv", use_container_width=True)

    st.markdown("---")
    st.markdown("### 📋 CSV Column Format")
    st.code("test_name, api_type, method,\nlegacy_url, new_url,\nlegacy_headers, new_headers,\nlegacy_body, new_body,\nresponse_mapping", language="text")
    st.caption("• `api_type`: REST or SOAP")
    st.caption("• `*_headers`, `response_mapping`: JSON string")
    st.caption("• `*_body`: JSON (REST) or XML (SOAP)")


def render_metric_cards(summary):
    """Render the summary metric cards."""
    cols = st.columns(4)
    metrics = [
        ("Total Tests", summary["total"], "blue"),
        ("✅ Matched", summary["matched"], "green"),
        ("❌ Mismatched", summary["mismatched"], "red"),
        ("⚠️ Errors", summary["errors"], "yellow"),
    ]
    for col, (label, value, color) in zip(cols, metrics):
        col.markdown(f"""
        <div class="metric-card">
            <div class="label">{label}</div>
            <div class="value {color}">{value}</div>
        </div>
        """, unsafe_allow_html=True)
    st.markdown(f"**Match Rate:** {summary['match_rate']}")


def render_test_detail(result, index):
    """Render detailed view for a single test result."""
    status_class = {"MATCH": "status-match", "MISMATCH": "status-mismatch", "ERROR": "status-error"}
    status_label = result["status"]
    cls = status_class.get(status_label, "status-error")

    with st.expander(f"**{result['test_name']}** — {result['api_type']}  |  `{status_label}`", expanded=(status_label != "MATCH")):
        if result.get("error"):
            st.error(f"**Error:** {result['error']}")

        c1, c2, c3 = st.columns(3)
        c1.metric("Legacy Status", result["legacy_status_code"] or "N/A")
        c2.metric("New Status", result["new_status_code"] or "N/A")
        c3.metric("Status Match", "✅ Yes" if result["status_code_match"] else "❌ No")

        t1, t2 = st.columns(2)
        t1.metric("Legacy Time", f"{result['legacy_elapsed_ms'] or 'N/A'} ms")
        t2.metric("New Time", f"{result['new_elapsed_ms'] or 'N/A'} ms")

        if not result["body_match"] and result["differences"]:
            st.markdown("#### 📊 Differences")
            st.caption(f"**Summary:** {result['diff_summary']}  |  **Count:** {result['diff_count']}")
            for category, items in result["differences"].items():
                label = category.replace("_", " ").title()
                st.markdown(f"**{label}:**")
                if isinstance(items, dict):
                    st.json(items)
                else:
                    st.write(items)

        st.markdown("#### 📝 Raw Responses")
        r1, r2 = st.columns(2)
        with r1:
            st.markdown("**Legacy Response**")
            raw = result.get("legacy_raw", "")
            try:
                st.json(json.loads(raw))
            except Exception:
                st.code(raw[:3000] if raw else "(empty)", language="xml")
        with r2:
            st.markdown("**New Response**")
            raw = result.get("new_raw", "")
            try:
                st.json(json.loads(raw))
            except Exception:
                st.code(raw[:3000] if raw else "(empty)", language="xml")


def run_tests(test_cases, timeout_val, ignore_paths_list):
    """Execute all test cases and return processed results."""
    results = []
    progress = st.progress(0, text="Running tests...")
    total = len(test_cases)

    for i, tc in enumerate(test_cases):
        progress.progress((i) / total, text=f"Running: {tc.get('test_name', f'Test {i+1}')} ({i+1}/{total})")
        execution = execute_test_case(tc, timeout=timeout_val)

        legacy_body = execution["legacy_result"].get("body")
        new_body = execution["new_result"].get("body")
        mapping = execution.get("response_mapping", {})
        comp = compare_responses(legacy_body, new_body, ignore_paths=ignore_paths_list, response_mapping=mapping)
        status_comp = compare_status_codes(
            execution["legacy_result"].get("status_code"),
            execution["new_result"].get("status_code"),
        )
        processed = process_test_result(execution, comp, status_comp)
        results.append(processed)

    progress.progress(1.0, text="✅ All tests completed!")
    return results


# --- Main Tabs ---
tab_bulk, tab_single = st.tabs(["📦 Bulk Testing", "🔬 Single Test"])

# ===================== BULK TESTING TAB =====================
with tab_bulk:
    uploaded = st.file_uploader("Upload CSV test file", type=["csv"], key="bulk_csv")

    if uploaded:
        try:
            df = pd.read_csv(uploaded)
            required = {"test_name", "api_type", "method", "legacy_url", "new_url"}
            if not required.issubset(set(df.columns)):
                st.error(f"CSV must have columns: {', '.join(required)}. Found: {', '.join(df.columns)}")
            else:
                st.markdown("#### 📋 Test Cases Preview")
                st.dataframe(df, use_container_width=True, hide_index=True)
                st.caption(f"{len(df)} test case(s) loaded")

                if st.button("🚀 Run All Tests", type="primary", use_container_width=True, key="run_bulk"):
                    test_cases = []
                    for _, row in df.iterrows():
                        test_cases.append({
                            "test_name": str(row.get("test_name", "")),
                            "api_type": str(row.get("api_type", "REST")),
                            "method": str(row.get("method", "GET")),
                            "legacy_url": str(row.get("legacy_url", "")),
                            "new_url": str(row.get("new_url", "")),
                            "legacy_headers": str(row.get("legacy_headers", "")),
                            "new_headers": str(row.get("new_headers", "")),
                            "legacy_body": str(row.get("legacy_body", "")),
                            "new_body": str(row.get("new_body", "")),
                            "response_mapping": str(row.get("response_mapping", "")),
                        })

                    results = run_tests(test_cases, timeout, ignore_paths)
                    st.session_state["bulk_results"] = results

                if "bulk_results" in st.session_state:
                    results = st.session_state["bulk_results"]
                    st.markdown("---")
                    st.markdown("### 📊 Results Summary")
                    summary = generate_summary(results)
                    render_metric_cards(summary)

                    st.markdown("---")
                    filter_opt = st.selectbox("Filter results", ["All", "MATCH", "MISMATCH", "ERROR"], key="bulk_filter")
                    filtered = results if filter_opt == "All" else [r for r in results if r["status"] == filter_opt]

                    for i, r in enumerate(filtered):
                        render_test_detail(r, i)

                    st.markdown("---")
                    report_df = generate_csv_report(results)
                    csv_data = generate_csv_string(report_df)
                    st.download_button(
                        "📥 Download Full Report (CSV)", csv_data,
                        f"api_comparison_report_{int(time.time())}.csv", "text/csv",
                        use_container_width=True,
                    )
        except Exception as e:
            st.error(f"Error reading CSV: {str(e)}")

# ===================== SINGLE TEST TAB =====================
with tab_single:
    with st.form("single_test_form"):
        st.markdown("#### Configure Test Case")
        c1, c2 = st.columns(2)
        api_type = c1.selectbox("API Type", ["REST", "SOAP"], key="single_type")
        method = c2.selectbox("HTTP Method", ["GET", "POST", "PUT", "DELETE", "PATCH"], key="single_method")

        legacy_url = st.text_input("Legacy API URL", placeholder="https://legacy-api.example.com/endpoint")
        new_url = st.text_input("New API URL", placeholder="https://new-api.example.com/endpoint")

        h1, h2 = st.columns(2)
        with h1:
            st.markdown("##### Legacy Request")
            legacy_headers_str = st.text_area("Legacy Headers (JSON)", placeholder='{"Authorization": "Bearer xxx"}', height=80)
            if api_type == "REST":
                legacy_body_str = st.text_area("Legacy Body (JSON)", placeholder='{"key": "value"}', height=80)
            else:
                legacy_body_str = st.text_area("Legacy Body (XML)", placeholder='<GetData><id>1</id></GetData>', height=80)
        with h2:
            st.markdown("##### New Request")
            new_headers_str = st.text_area("New Headers (JSON)", placeholder='{"Authorization": "Bearer yyy"}', height=80)
            if api_type == "REST":
                new_body_str = st.text_area("New Body (JSON)", placeholder='{"new_key": "new_value"}', height=80)
            else:
                new_body_str = st.text_area("New Body (XML)", placeholder='<GetDataV2><id>1</id></GetDataV2>', height=80)

        st.markdown("---")
        response_mapping_str = st.text_area(
            "Response Field Mapping (JSON)",
            placeholder='{"legacy_field": "new_field", "data.user_id": "data.userId"}',
            help="Map legacy response keys to new keys prior to comparison.",
            height=60
        )

        submitted = st.form_submit_button("🚀 Run Test", type="primary", use_container_width=True)

    if submitted:
        if not legacy_url or not new_url:
            st.warning("Please provide both Legacy and New API URLs.")
        else:
            tc = {
                "test_name": "Manual Test",
                "api_type": api_type,
                "method": method,
                "legacy_url": legacy_url,
                "new_url": new_url,
                "legacy_headers": legacy_headers_str,
                "new_headers": new_headers_str,
                "legacy_body": legacy_body_str,
                "new_body": new_body_str,
                "response_mapping": response_mapping_str,
            }
            with st.spinner("Executing API calls..."):
                results = run_tests([tc], timeout, ignore_paths)

            if results:
                summary = generate_summary(results)
                render_metric_cards(summary)
                st.markdown("---")
                render_test_detail(results[0], 0)
