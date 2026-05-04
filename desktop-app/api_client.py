"""
API Client Module
Handles execution of REST and SOAP API calls with response normalization.
"""

import time
import json
import requests
import xmltodict
from lxml import etree


def normalize_response(response):
    """
    Normalize an HTTP response body into a Python dict.
    Handles JSON, XML, and plain text responses.
    """
    content_type = response.headers.get("Content-Type", "")
    body = response.text.strip()

    if not body:
        return {"_empty_response": True}

    # Try JSON first
    if "json" in content_type or body.startswith("{") or body.startswith("["):
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            pass

    # Try XML
    if "xml" in content_type or body.startswith("<"):
        try:
            return xmltodict.parse(body)
        except Exception:
            pass

    # Fallback: plain text
    return {"_raw_text": body}


def execute_rest_call(method, url, headers=None, body=None, timeout=30):
    """
    Execute a REST API call.

    Args:
        method: HTTP method (GET, POST, PUT, DELETE, PATCH)
        url: Full endpoint URL
        headers: Dict of HTTP headers
        body: Request body (dict or string for JSON)
        timeout: Request timeout in seconds

    Returns:
        dict with keys: status_code, body (normalized dict), elapsed_ms, raw_body, error
    """
    result = {
        "status_code": None,
        "body": None,
        "elapsed_ms": None,
        "raw_body": None,
        "error": None,
    }

    if headers is None:
        headers = {}

    # Ensure Content-Type for JSON bodies
    if body and "Content-Type" not in headers:
        headers["Content-Type"] = "application/json"

    try:
        # Parse body if it's a JSON string
        request_body = None
        if body:
            if isinstance(body, str):
                try:
                    request_body = json.loads(body)
                except json.JSONDecodeError:
                    request_body = body
            else:
                request_body = body

        start = time.time()
        response = requests.request(
            method=method.upper(),
            url=url,
            headers=headers,
            json=request_body if isinstance(request_body, (dict, list)) else None,
            data=request_body if isinstance(request_body, str) else None,
            timeout=timeout,
        )
        elapsed = (time.time() - start) * 1000

        result["status_code"] = response.status_code
        result["body"] = normalize_response(response)
        result["elapsed_ms"] = round(elapsed, 2)
        result["raw_body"] = response.text

    except requests.exceptions.Timeout:
        result["error"] = f"Request timed out after {timeout}s"
    except requests.exceptions.ConnectionError:
        result["error"] = f"Connection failed: unable to reach {url}"
    except requests.exceptions.RequestException as e:
        result["error"] = f"Request error: {str(e)}"
    except Exception as e:
        result["error"] = f"Unexpected error: {str(e)}"

    return result


def _wrap_soap_envelope(xml_body):
    """
    Wrap an XML body in a SOAP 1.1 envelope if it isn't already wrapped.
    """
    if "<soap:Envelope" in xml_body or "<soapenv:Envelope" in xml_body:
        return xml_body

    return f"""<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Header/>
  <soap:Body>
    {xml_body}
  </soap:Body>
</soap:Envelope>"""


def execute_soap_call(url, headers=None, xml_body="", timeout=30, wrap_envelope=True):
    """
    Execute a SOAP API call.

    Args:
        url: SOAP endpoint URL
        headers: Dict of HTTP headers
        xml_body: XML request body (string)
        timeout: Request timeout in seconds
        wrap_envelope: Whether to auto-wrap in SOAP envelope

    Returns:
        dict with keys: status_code, body (normalized dict), elapsed_ms, raw_body, error
    """
    result = {
        "status_code": None,
        "body": None,
        "elapsed_ms": None,
        "raw_body": None,
        "error": None,
    }

    if headers is None:
        headers = {}

    # Set SOAP-specific headers
    if "Content-Type" not in headers:
        headers["Content-Type"] = "text/xml; charset=utf-8"

    # Validate XML
    try:
        if xml_body.strip():
            etree.fromstring(xml_body.encode("utf-8"))
    except etree.XMLSyntaxError as e:
        result["error"] = f"Invalid XML body: {str(e)}"
        return result

    # Wrap in SOAP envelope if needed
    if wrap_envelope and xml_body.strip():
        request_body = _wrap_soap_envelope(xml_body)
    else:
        request_body = xml_body

    try:
        start = time.time()
        response = requests.post(
            url=url,
            headers=headers,
            data=request_body.encode("utf-8"),
            timeout=timeout,
        )
        elapsed = (time.time() - start) * 1000

        result["status_code"] = response.status_code
        result["body"] = normalize_response(response)
        result["elapsed_ms"] = round(elapsed, 2)
        result["raw_body"] = response.text

    except requests.exceptions.Timeout:
        result["error"] = f"Request timed out after {timeout}s"
    except requests.exceptions.ConnectionError:
        result["error"] = f"Connection failed: unable to reach {url}"
    except requests.exceptions.RequestException as e:
        result["error"] = f"Request error: {str(e)}"
    except Exception as e:
        result["error"] = f"Unexpected error: {str(e)}"

    return result


def execute_test_case(test_case, timeout=30):
    """
    Execute a single test case (both legacy and new endpoints).

    Args:
        test_case: dict with keys: test_name, api_type, method, legacy_url, new_url,
                   legacy_headers, new_headers, legacy_body, new_body, response_mapping
        timeout: Request timeout in seconds

    Returns:
        dict with keys: test_name, api_type, legacy_result, new_result, response_mapping
    """
    api_type = test_case.get("api_type", "REST").upper()
    method = test_case.get("method", "GET").upper()

    legacy_headers = test_case.get("legacy_headers", {})
    new_headers = test_case.get("new_headers", {})
    legacy_body = test_case.get("legacy_body", "")
    new_body = test_case.get("new_body", "")
    response_mapping = test_case.get("response_mapping", {})

    def parse_json_str(val):
        if isinstance(val, str):
            try:
                return json.loads(val) if val.strip() else {}
            except json.JSONDecodeError:
                return {}
        return val

    legacy_headers = parse_json_str(legacy_headers)
    new_headers = parse_json_str(new_headers)

    # We should also parse response_mapping if it comes from CSV as string
    if isinstance(response_mapping, str):
        try:
            response_mapping = json.loads(response_mapping) if response_mapping.strip() else {}
        except json.JSONDecodeError:
            response_mapping = {}

    if api_type == "SOAP":
        legacy_result = execute_soap_call(
            url=test_case["legacy_url"],
            headers=legacy_headers.copy() if isinstance(legacy_headers, dict) else {},
            xml_body=legacy_body,
            timeout=timeout,
        )
        new_result = execute_soap_call(
            url=test_case["new_url"],
            headers=new_headers.copy() if isinstance(new_headers, dict) else {},
            xml_body=new_body,
            timeout=timeout,
        )
    else:
        legacy_result = execute_rest_call(
            method=method,
            url=test_case["legacy_url"],
            headers=legacy_headers.copy() if isinstance(legacy_headers, dict) else {},
            body=legacy_body if str(legacy_body).strip() else None,
            timeout=timeout,
        )
        new_result = execute_rest_call(
            method=method,
            url=test_case["new_url"],
            headers=new_headers.copy() if isinstance(new_headers, dict) else {},
            body=new_body if str(new_body).strip() else None,
            timeout=timeout,
        )

    return {
        "test_name": test_case.get("test_name", "Unnamed"),
        "api_type": api_type,
        "legacy_result": legacy_result,
        "new_result": new_result,
        "response_mapping": response_mapping,
    }
