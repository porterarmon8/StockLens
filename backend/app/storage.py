import os
import json
import boto3

from decimal import Decimal
from datetime import datetime, timezone
from time import time, sleep
from uuid import uuid4
from threading import local
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError, BotoCoreError

from .auth import hash_token
from .metrics import Favorite


INDUSTRY_INDEX = "user-industry-index"


def timestamp():
    return datetime.now(timezone.utc).isoformat()


class Favorites:

    def __init__(self):
        self.table_name = os.getenv(
            "DYNAMODB_TABLE", "stocklens-favorites"
        ) + "-personal"

        self.connection = local()

    # DATABASE CONNECTION

    @property
    def table(self):
        if not hasattr(self.connection, "table"):
            db = boto3.session.Session().resource(
                "dynamodb",
                endpoint_url=os.getenv(
                    "DYNAMODB_ENDPOINT_URL",
                    "http://localhost:8001"
                ),
                region_name="us-east-1",
                aws_access_key_id="local",
                aws_secret_access_key="local"
            )

            self.connection.table = db.Table(self.table_name)

        return self.connection.table

    # DATABASE SETUP

    def initialize(self):
        for attempt in range(20):
            try:
                self.create_table()
                return
            except (ClientError, BotoCoreError):
                if attempt == 19:
                    raise
                sleep(1)

    def create_table(self):
        try:
            self.table.load()

        except self.table.meta.client.exceptions.ResourceNotFoundException:
            self.table.meta.client.create_table(
                TableName=self.table_name,
                BillingMode="PAY_PER_REQUEST",

                AttributeDefinitions=[
                    {"AttributeName": key, "AttributeType": "S"}
                    for key in ["pk", "sk", "user_industry", "ticker"]
                ],

                KeySchema=[
                    {"AttributeName": "pk", "KeyType": "HASH"},
                    {"AttributeName": "sk", "KeyType": "RANGE"}
                ],

                GlobalSecondaryIndexes=[{
                    "IndexName": INDUSTRY_INDEX,
                    "KeySchema": [
                        {"AttributeName": "user_industry", "KeyType": "HASH"},
                        {"AttributeName": "ticker", "KeyType": "RANGE"}
                    ],
                    "Projection": {"ProjectionType": "ALL"}
                }]
            )

            self.table.wait_until_exists()

    # REUSABLE DATABASE FUNCTIONS

    def get(self, pk, sk):
        return self.table.get_item(
            Key={"pk": pk, "sk": sk},
            ConsistentRead=True
        ).get("Item")

    def delete(self, pk, sk):
        self.table.delete_item(
            Key={"pk": pk, "sk": sk}
        )

    def query(self, **options):
        items = []

        while True:
            result = self.table.query(**options)
            items.extend(result["Items"])

            if "LastEvaluatedKey" not in result:
                return items

            options["ExclusiveStartKey"] = result["LastEvaluatedKey"]

    # USER ACCOUNTS

    def create_user(self, username, password):
        self.table.put_item(
            Item={
                "pk": f"USER#{username}",
                "sk": "PROFILE",
                "password": password
            },
            ConditionExpression="attribute_not_exists(pk)"
        )

    def get_user(self, username):
        return self.get(f"USER#{username}", "PROFILE")

    # LOGIN SESSIONS

    def save_session(self, token, username):
        self.table.put_item(Item={
            "pk": f"SESSION#{hash_token(token)}",
            "sk": "LOGIN",
            "username": username,
            "expires": int(time()) + 43200
        })

    def get_session(self, token):
        session = self.get(
            f"SESSION#{hash_token(token)}", "LOGIN"
        )

        if session and session["expires"] > time():
            return session["username"]

        return None

    def delete_session(self, token):
        self.delete(f"SESSION#{hash_token(token)}", "LOGIN")

    # PERSONAL FAVORITES

    def list(self, username, industry=None):
        if industry:
            items = self.query(
                IndexName=INDUSTRY_INDEX,
                KeyConditionExpression=Key("user_industry").eq(
                    f"{username}#{industry}"
                )
            )
        else:
            items = self.query(
                KeyConditionExpression=(
                    Key("pk").eq(f"USER#{username}")
                    & Key("sk").begins_with("FAVORITE#")
                ),
                ConsistentRead=True
            )

        return [Favorite.model_validate(item) for item in items]

    def save(self, username, stock):
        favorite = Favorite(
            **stock.model_dump(),
            saved_at=timestamp()
        )

        item = json.loads(
            favorite.model_dump_json(),
            parse_float=Decimal
        )

        item.update({
            "pk": f"USER#{username}",
            "sk": f"FAVORITE#{stock.ticker}",
            "user_industry": f"{username}#{stock.industry}"
        })

        self.table.put_item(Item=item)

        return favorite

    def remove(self, username, ticker):
        self.delete(
            f"USER#{username}",
            f"FAVORITE#{ticker}"
        )

    # PERSONAL SEARCH HISTORY

    def save_search(self, username, ticker):
        now = timestamp()

        self.table.put_item(Item={
            "pk": f"USER#{username}",
            "sk": f"SEARCH#{now}#{uuid4().hex}",
            "symbol": ticker,
            "searched_at": now
        })

    def history(self, username):
        result = self.table.query(
            KeyConditionExpression=(
                Key("pk").eq(f"USER#{username}")
                & Key("sk").begins_with("SEARCH#")
            ),
            ScanIndexForward=False,
            ConsistentRead=True,
            Limit=20
        )

        return [
            {
                "ticker": item["symbol"],
                "searched_at": item["searched_at"]
            }
            for item in result["Items"]
        ]