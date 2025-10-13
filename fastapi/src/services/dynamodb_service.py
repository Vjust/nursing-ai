import os
import uuid
from datetime import datetime
import boto3
from boto3.dynamodb.conditions import Key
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

    def get_conversation_history(self, user_id: str = "default_user") -> list:
        response = self.conversation_table.query(
            IndexName="user_id-index",  # Assumes a GSI on user_id exists
            KeyConditionExpression=Key("user_id").eq(user_id),
        )
        return response.get("Items", [])

    def insert_feedback(
        self, conversation_id: str, user_id: str, feedback_score: int
    ) -> None:
        item = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "feedback_score": feedback_score,
        }
        self.conversation_table.put_item(Item=item)
