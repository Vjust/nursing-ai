import uuid
from datetime import datetime

import boto3
from boto3.dynamodb.conditions import Key


class DynamoDBService:
    def __init__(
        self,
        chatbot_conversations_table_name: str = "chatbot_conversations_table_name",
        chatbot_feedback_table_name: str = "chatbot_feedback_table_name",
    ):
        self.dynamodb = boto3.resource("dynamodb")
        self.conversation_table = self.dynamodb.Table(chatbot_conversations_table_name)
        self.feedback_table = self.dynamodb.Table(chatbot_feedback_table_name)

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

    def insert_feedback(
        self, conversation_id: str, user_id: str, rating_value: int
    ) -> None:
        item = {
            "feedback_id": f"{conversation_id}_{datetime.utcnow().isoformat()}",
            "conversation_id": conversation_id,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "rating_value": rating_value,
        }
        self.feedback_table.put_item(Item=item)

    def get_conversation_history(self, user_id: str = "default_user") -> list:
        response = self.conversation_table.query(
            IndexName="user_id-index",  # Assumes a GSI on user_id exists
            KeyConditionExpression=Key("user_id").eq(user_id),
        )
        return response.get("Items", [])
