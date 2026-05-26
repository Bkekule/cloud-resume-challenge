"""
Integration tests for the view-counter-function Lambda handler.

Tests invoke lambda_handler directly with API Gateway event dicts
against a moto-mocked DynamoDB table.

Validates: Requirements 8.1
"""

import importlib.util
import json
import os

import boto3
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from moto import mock_aws

# Provide dummy credentials and region so boto3 doesn't try to resolve real ones
# at module import time (the Lambda file creates a module-level DynamoDB resource).
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.setdefault("AWS_SECURITY_TOKEN", "testing")
os.environ.setdefault("AWS_SESSION_TOKEN", "testing")
os.environ.setdefault("TABLE_NAME", "stub-table")

# The Lambda file uses hyphens in its name, so standard import won't work.
# Load it explicitly via importlib.
_FUNCTIONS_DIR = os.path.join(os.path.dirname(__file__), "..", "functions")
_MODULE_PATH = os.path.abspath(os.path.join(_FUNCTIONS_DIR, "view-counter-function.py"))

spec = importlib.util.spec_from_file_location("view_counter_function", _MODULE_PATH)
_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(_module)

TABLE_NAME = "test-view-counter"


@pytest.fixture
def ddb_table():
    """Create a mocked DynamoDB table and patch the Lambda module's table reference."""
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        table = dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "page_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "page_id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()

        # Patch the module-level `table` variable so lambda_handler uses the mock
        original_table = _module.table
        _module.table = table

        yield table

        # Restore the original table reference
        _module.table = original_table


# --- Property-Based Tests ---


# Strategy: random request body content (could be empty, JSON with count, or garbage)
_request_body_strategy = st.one_of(
    st.just(None),
    st.just(""),
    st.text(min_size=0, max_size=200),
    st.builds(
        json.dumps,
        st.fixed_dictionaries({"count": st.integers(min_value=0, max_value=10000)}),
    ),
    st.builds(json.dumps, st.dictionaries(st.text(max_size=20), st.text(max_size=50), max_size=5)),
)


# --- Unit Tests ---


def test_get_returns_zero_for_new_page(ddb_table):
    """GET on a new page_id returns status 200 and {"count": 0}.

    Validates: Requirements 8.1
    """
    event = {
        "httpMethod": "GET",
        "pathParameters": {"page_id": "never-seen-before"},
    }
    response = _module.lambda_handler(event, None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body == {"count": 0}


def test_post_increments_from_zero(ddb_table):
    """POST on a new page_id returns status 200 and {"count": 1}.

    Validates: Requirements 8.1
    """
    event = {
        "httpMethod": "POST",
        "pathParameters": {"page_id": "brand-new-page"},
        "body": None,
    }
    response = _module.lambda_handler(event, None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body == {"count": 1}


def test_post_ignores_body_count(ddb_table):
    """POST with {"count": 999} in body still returns {"count": 1}.

    The Lambda ignores any count value in the request body and always
    increments by exactly 1.

    Validates: Requirements 8.1, 1.4
    """
    event = {
        "httpMethod": "POST",
        "pathParameters": {"page_id": "ignore-body-page"},
        "body": json.dumps({"count": 999}),
    }
    response = _module.lambda_handler(event, None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body == {"count": 1}


def test_get_after_post(ddb_table):
    """GET after a POST returns the incremented value.

    A POST increments the counter to 1, and a subsequent GET on the same
    page_id returns that same value.

    Validates: Requirements 8.1
    """
    page_id = "get-after-post-page"

    # POST to increment the counter
    post_event = {
        "httpMethod": "POST",
        "pathParameters": {"page_id": page_id},
        "body": None,
    }
    post_response = _module.lambda_handler(post_event, None)

    assert post_response["statusCode"] == 200
    post_body = json.loads(post_response["body"])
    assert post_body == {"count": 1}

    # GET should return the same incremented value
    get_event = {
        "httpMethod": "GET",
        "pathParameters": {"page_id": page_id},
    }
    get_response = _module.lambda_handler(get_event, None)

    assert get_response["statusCode"] == 200
    get_body = json.loads(get_response["body"])
    assert get_body == {"count": 1}


def test_method_not_allowed(ddb_table):
    """PUT request returns status 405 and an error message.

    Validates: Requirements 8.1
    """
    event = {
        "httpMethod": "PUT",
        "pathParameters": {"page_id": "some-page"},
    }
    response = _module.lambda_handler(event, None)

    assert response["statusCode"] == 405
    body = json.loads(response["body"])
    assert body == {"error": "Method not allowed"}


# --- Property-Based Tests ---


@given(
    n=st.integers(min_value=1, max_value=50),
    bodies=st.lists(_request_body_strategy, min_size=1, max_size=50),
    page_id=st.text(
        alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="-_"),
        min_size=1,
        max_size=30,
    ),
)
@settings(max_examples=50, deadline=None)
def test_sequential_posts_produce_count_equal_to_n(n, bodies, page_id):
    """
    Property 1: Sequential POSTs produce count equal to N.

    For any sequence of N POST requests to /views/{page_id}, the final count
    equals N regardless of request body content.

    **Validates: Requirements 1.1, 1.4, 1.5**
    """
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        table = dynamodb.create_table(
            TableName="prop-test-table",
            KeySchema=[{"AttributeName": "page_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "page_id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()

        original_table = _module.table
        _module.table = table

        try:
            last_response = None
            for i in range(n):
                body = bodies[i % len(bodies)]
                event = {
                    "httpMethod": "POST",
                    "pathParameters": {"page_id": page_id},
                    "body": body,
                }
                last_response = _module.lambda_handler(event, None)

            assert last_response is not None
            assert last_response["statusCode"] == 200
            response_body = json.loads(last_response["body"])
            assert response_body["count"] == n
        finally:
            _module.table = original_table
