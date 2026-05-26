"""
Unit tests for get_count and increment_count helper functions.

Tests call the helpers directly with a moto-mocked DynamoDB table.
No lambda_handler invocation, no API Gateway event dict.

Validates: Requirements 8.1, 12.7
"""

import importlib.util
import os

import boto3
import pytest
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

get_count = _module.get_count
increment_count = _module.increment_count


TABLE_NAME = "test-view-counter"
PAGE_ID = "home"


@pytest.fixture
def ddb_table():
    """Create a fresh mocked DynamoDB table for each test."""
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        table = dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "page_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "page_id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        yield table


def test_get_count_returns_zero_for_missing_item(ddb_table):
    """get_count returns 0 when no item exists for the given page_id."""
    result = get_count(ddb_table, PAGE_ID)
    assert result == 0


def test_increment_count_returns_one_for_new_item(ddb_table):
    """increment_count returns 1 when called on a page_id that has no existing item."""
    result = increment_count(ddb_table, PAGE_ID)
    assert result == 1


def test_increment_count_is_additive(ddb_table):
    """Two sequential calls to increment_count return 1 then 2."""
    first = increment_count(ddb_table, PAGE_ID)
    second = increment_count(ddb_table, PAGE_ID)
    assert first == 1
    assert second == 2
