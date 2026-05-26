import boto3 # type: ignore
import os
import json
import logging
from decimal import Decimal

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])


def get_count(table, page_id: str) -> int:
    response = table.get_item(Key={"page_id": page_id})
    return int(response.get("Item", {}).get("count", 0))


def increment_count(table, page_id: str) -> int:
    response = table.update_item(
        Key={"page_id": page_id},
        UpdateExpression="ADD #cnt :inc",
        ExpressionAttributeNames={"#cnt": "count"},
        ExpressionAttributeValues={":inc": Decimal(1)},
        ReturnValues="UPDATED_NEW",
    )
    return int(response["Attributes"]["count"])


def lambda_handler(event: dict, context) -> dict:
    logger.info(f"Received event: {json.dumps(event)}")

    page_id = event["pathParameters"]["page_id"]
    method = event["httpMethod"]

    logger.info(f"Processing {method} request for page_id: {page_id}")

    if method == "GET":
        count = get_count(table, page_id)
        logger.info(f"GET - Returning count: {count} for page_id: {page_id}")
        return {"statusCode": 200, "body": json.dumps({"count": count})}

    elif method == "POST":
        count = increment_count(table, page_id)
        logger.info(f"POST - Updated count to: {count} for page_id: {page_id}")
        return {"statusCode": 200, "body": json.dumps({"count": count})}

    logger.warning(f"Method not allowed: {method}")
    return {"statusCode": 405, "body": json.dumps({"error": "Method not allowed"})}
