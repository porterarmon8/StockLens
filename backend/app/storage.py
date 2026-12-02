from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from threading import local
from time import sleep

import boto3
from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeDeserializer
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from .metrics import Favorite

INDUSTRY_INDEX = "industry-index"


class Favorites:
    def __init__(self):
        self.table_name = os.getenv("DYNAMODB_TABLE", "stocklens-favorites")
        self.connections = local()

    @property
    def table(self):
        # Boto3 resources and sessions should stay on the thread that created them.
        if not hasattr(self.connections, "table"):
            db = boto3.session.Session().resource(
                "dynamodb",
                endpoint_url=os.getenv("DYNAMODB_ENDPOINT_URL", "http://localhost:8001"),
                region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
                aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "local"),
                aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "local"),
                config=Config(connect_timeout=2, read_timeout=3, retries={"total_max_attempts": 1}),
            )
            self.connections.table = db.Table(self.table_name)
        return self.connections.table

    def initialize(self):
        for attempt in range(20):
            try:
                self._ensure_table()
                return
            except (BotoCoreError, ClientError):
                if attempt == 19:
                    raise
                sleep(1)

    def _ensure_table(self):
        try:
            self.table.load()
        except self.table.meta.client.exceptions.ResourceNotFoundException:
            try:
                self.table.meta.client.create_table(
                    TableName=self.table.name,
                    BillingMode="PAY_PER_REQUEST",
                    AttributeDefinitions=[
                        {"AttributeName": field, "AttributeType": "S"}
                        for field in ("ticker", "industry")
                    ],
                    KeySchema=[{"AttributeName": "ticker", "KeyType": "HASH"}],
                    GlobalSecondaryIndexes=[{
                        "IndexName": INDUSTRY_INDEX,
                        "KeySchema": [
                            {"AttributeName": "industry", "KeyType": "HASH"},
                            {"AttributeName": "ticker", "KeyType": "RANGE"},
                        ],
                        "Projection": {"ProjectionType": "ALL"},
                    }],
                )
            except self.table.meta.client.exceptions.ResourceInUseException:
                pass
        self.table.wait_until_exists(WaiterConfig={"Delay": 1, "MaxAttempts": 5})
        self.table.reload()
        if INDUSTRY_INDEX not in {index["IndexName"] for index in self.table.global_secondary_indexes or []}:
            raise RuntimeError(f"Table {self.table.name} must have the {INDUSTRY_INDEX} GSI.")

    def list(self, industry=None):
        options = (
            {"IndexName": INDUSTRY_INDEX, "KeyConditionExpression": Key("industry").eq(industry)}
            if industry is not None else {"ConsistentRead": True}
        )
        read = self.table.query if industry is not None else self.table.scan
        items = []
        while True:
            page = read(**options)
            items.extend(Favorite.model_validate(item) for item in page["Items"])
            if "LastEvaluatedKey" not in page:
                return sorted(items, key=lambda item: item.ticker)
            options["ExclusiveStartKey"] = page["LastEvaluatedKey"]

    def get(self, ticker):
        item = self.table.get_item(Key={"ticker": ticker}, ConsistentRead=True).get("Item")
        return Favorite.model_validate(item) if item else None

    def save(self, stock):
        favorite = Favorite(**stock.model_dump(), saved_at=datetime.now(timezone.utc).isoformat())
        item = json.loads(favorite.model_dump_json(), parse_float=Decimal)
        try:
            self.table.put_item(Item=item,
                ConditionExpression="attribute_not_exists(ticker)",
                ReturnValuesOnConditionCheckFailure="ALL_OLD",)
        except self.table.meta.client.exceptions.ConditionalCheckFailedException as error:
            # The failed write returns the existing snapshot atomically, even if it is later removed.
            item = error.response.get("Item")
            if item:
                decoder = TypeDeserializer()
                return Favorite.model_validate({key: decoder.deserialize(value) for key, value in item.items()})
            existing = self.get(stock.ticker)
            if existing:
                return existing
            raise
        return favorite

    def remove(self, ticker):
        self.table.delete_item(Key={"ticker": ticker})
