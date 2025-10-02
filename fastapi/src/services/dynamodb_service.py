import os
import uuid
from datetime import datetime

import boto3
from boto3.dynamodb.conditions import Key


class DynamoDBService:
    def __init__(self):
        region = os.environ["AWS_REGION"]
        self.dynamodb = boto3.resource("dynamodb", region_name=region)
        tablename = os.environ["CONVERSATIONS_TABLE_NAME"]
        self.conversation_table = self.dynamodb.Table(tablename)  # type: ignore

    def insert_conversation(
        self, question: str, sources: list, response: str, user_id: str = "default_user"
    ) -> None:
        item = {
            "conversation_id": f"{uuid.uuid4()}_{datetime.utcnow().isoformat()}",
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "question": question,
            "sources": sources,
            "response": response,
        }
        self.conversation_table.put_item(Item=item)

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
