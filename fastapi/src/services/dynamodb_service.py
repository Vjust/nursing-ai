import os
import uuid
from datetime import datetime
import boto3
import aioboto3


class DynamoDBService:
    def __init__(self):
        region = os.environ["AWS_REGION"]
        self.dynamodb = boto3.resource("dynamodb", region_name=region)
        tablename = os.environ["CONVERSATIONS_TABLE_NAME"]
        self.conversation_table = self.dynamodb.Table(tablename)  # type: ignore

    async def insert_conversation(
        self, question: str, sources: list, response: str, user_id: str = "default_user"
    ) -> None:
        async with aioboto3.Session().client(
            "dynamodb", region_name="us-east-1"
        ) as client:
            await client.put_item(
                TableName=os.environ["CONVERSATIONS_TABLE_NAME"],
                Item={
                    "conversation_id": {
                        "S": f"{uuid.uuid4()}_{datetime.utcnow().isoformat()}"
                    },
                    "user_id": {"S": user_id},
                    "timestamp": {"S": datetime.utcnow().isoformat()},
                    "question": {"S": question},
                    "sources": {"S": str(sources)},
                    "response": {"S": response},
                },
            )

    async def get_conversation_history(self, user_id: str = "default_user") -> list:
        session = aioboto3.Session()
        async with session.client("dynamodb", region_name="us-east-1") as client:
            response = await client.query(
                TableName=os.environ["CONVERSATIONS_TABLE_NAME"],
                IndexName="user_id-index",
                KeyConditionExpression="user_id = :uid",
                ExpressionAttributeValues={":uid": {"S": user_id}},
            )
            return response.get("Items", [])

    async def insert_feedback(
        self, conversation_id: str, user_id: str, feedback_score: int
    ) -> None:
        async with aioboto3.Session().client(
            "dynamodb", region_name="us-east-1"
        ) as client:
            await client.put_item(
                TableName=os.environ["CONVERSATIONS_TABLE_NAME"],
                Item={
                    "conversation_id": {"S": conversation_id},
                    "user_id": {"S": user_id},
                    "timestamp": {"S": datetime.utcnow().isoformat()},
                    "feedback_score": {"N": str(feedback_score)},
                },
            )
