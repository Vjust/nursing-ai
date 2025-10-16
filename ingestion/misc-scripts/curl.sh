
curl -X 'POST' \
  'https://gmh.dev.atayocloud.com/api/chat-claude' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "question": "Explain the Code Blue policy--",
  "chat_history": [
    {
      "role": "string",
      "content": "string",
      "timestamp": "2025-10-15T16:19:00.622Z"
    }
  ],
  "user_id": "default_user"
}'
