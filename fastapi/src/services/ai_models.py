"""
AI Models Configuration Module
"""

import json
import logging
from typing import Any
import boto3
import re

logger = logging.getLogger(__name__)

# Model Constants
TEXT_EMBEDDINGS_MODEL = "amazon.titan-embed-text-v1"
# embedding at ingestion should match search modelr
# TEXT_EMBEDDINGS_MODEL = "text-embedding-ada-002"
SENTENCE_TRANSFORMER_MODEL = "all-MiniLM-L6-v2"
DEFAULT_GPT_MODEL_NAME = "gpt-oss"

# Alternative model options (for easy switching)
# listed for reference
GPT_MODEL_OPTIONS = {
    # "claude-3-sonnet": "anthropic.claude-3-sonnet-20240229-v1:0",
    "nova-micro": "amazon.nova-micro-v1:0",
    "gpt-oss": "openai.gpt-oss-120b-1:0",
    # "gpt-4-turbo": "openai.gpt-4-turbo-0613",
    # "gpt-3-5-turbo": "openai.gpt-3-5-turbo-0301",
    # "claude-sonnet-4": "anthropic.claude-sonnet-4-20250514-v1:0",
    "claude-sonnet-3.5": "anthropic.claude-3-5-sonnet-20240620-v1:0",
}

# Alternative model options (for easy switching)
# listed for reference
TEXT_EMBEDDINGS_OPTIONS = {
    "ada-002": "text-embedding-ada-002",
    "ada-003": "text-embedding-3-small",
    "ada-large": "text-embedding-3-large",
    "titan-text": "amazon.titan-embed-g1-text-02",
}

# Alternative model options (for easy switching)
# listed for reference
SENTENCE_TRANSFORMER_OPTIONS = {
    "mini-lm": "all-MiniLM-L6-v2",
    "mpnet": "all-mpnet-base-v2",
    "roberta": "all-distilroberta-v1",
    "multilingual": "paraphrase-multilingual-MiniLM-L12-v2",
}


def get_gpt_model_id(model_name: str = DEFAULT_GPT_MODEL_NAME) -> str:
    try:
        return GPT_MODEL_OPTIONS.get(model_name, DEFAULT_GPT_MODEL_NAME)
    except KeyError:
        return DEFAULT_GPT_MODEL_NAME


def get_text_embeddings_model_id() -> str:
    return TEXT_EMBEDDINGS_MODEL


def get_sentence_transformer_model_id() -> str:
    return SENTENCE_TRANSFORMER_MODEL


def get_available_gpt_models() -> dict:
    return GPT_MODEL_OPTIONS.copy()


def get_available_embeddings_models() -> dict:
    return TEXT_EMBEDDINGS_OPTIONS.copy()


def get_available_sentence_transformer_models() -> dict:
    return SENTENCE_TRANSFORMER_OPTIONS.copy()


def get_model_config() -> dict[str, Any]:
    return {
        "gpt_model": get_gpt_model_id(),
        "text_embeddings_model": get_text_embeddings_model_id(),
        "sentence_transformer_model": get_sentence_transformer_model_id(),
    }


class CheckRAGService:
    def __init__(self):
        pass

    # doesnt work - if no IAM role with Bedrock access
    async def list_all_models(self) -> str:
        # Initialize the Bedrock client (not bedrock-runtime)
        try:
            bedrock_client = boto3.client(
                service_name="bedrock",  # Use 'bedrock' not 'bedrock-runtime'
                region_name="us-east-1",  # Change to your region
            )

            response = bedrock_client.list_foundation_models()
            return response
        except Exception as e:
            logger.error(f"Error in list_all_models method: {e}")
            raise Exception(f"Failed to execute list_all_models: {e}")

    async def check_claude_35(self) -> str:
        # Initialize the Bedrock client
        bedrock_runtime = boto3.client(
            service_name="bedrock-runtime",
            region_name="us-east-1",  # Change to your region
        )

        # Model ID for Claude 3.5 Sonnet
        model_id = "anthropic.claude-3-5-sonnet-20240620-v1:0"

        # Prepare the request using the Messages API format
        request_body = json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1000,
                "messages": [{"role": "user", "content": "What is AI?"}],
            }
        )

        func_model_id = get_gpt_model_id("claude-sonnet-3.5")
        logger.info(f"Using  model is {model_id} is {func_model_id}")

        if func_model_id != model_id:
            logger.error(f"Model ID mismatch: {func_model_id} != {model_id}")

        # Invoke the model
        response = bedrock_runtime.invoke_model(modelId=model_id, body=request_body)

        # Parse and print the response
        response_body = json.loads(response["body"].read())
        # answer = response_body["content"][0]["text"]

        return response_body

    # "anthropic.claude-sonnet-4-20250514-v1:0"
    # "modelId": "anthropic.claude-sonnet-4-5-20250929-v1:0",
    async def check_nova_micro(self) -> str:
        """using Amazon Nova Micro (simplest model with ON_DEMAND support)"""
        try:
            # Initialize the Bedrock client
            bedrock_runtime = boto3.client(
                service_name="bedrock-runtime",
                region_name="us-east-1",  # Change to your region
            )

            # Use Amazon Nova Micro - simplest model with ON_DEMAND support
            model_id = "amazon.nova-micro-v1:0"
            question = "What is AI? Please provide a clear and concise explanation."

            # Nova uses simple message format
            body = json.dumps(
                {
                    "messages": [{"role": "user", "content": [{"text": question}]}],
                    "inferenceConfig": {"maxTokens": 500, "temperature": 0.7},
                }
            )

            logger.error(f"Using Nova Micro model: {model_id}")
            logger.error(f"Question: {question}")
            logger.error(f"Request body: {body}")

            response = bedrock_runtime.invoke_model(
                body=body,
                modelId=model_id,
                accept="application/json",
                contentType="application/json",
            )

            logger.error(f"Response from Bedrock: {response}")

            response_body = json.loads(response.get("body").read())

            # Nova returns the response in 'output' -> 'message' -> 'content'
            output = response_body.get("output", {})
            message = output.get("message", {})
            content = message.get("content", [])

            if content and len(content) > 0:
                completion = content[0].get("text", "").strip()
            else:
                completion = "No response received"

            logger.info("Nova Micro hello_world_ai executed successfully")
            return completion

        except Exception as e:
            logger.error(f"Error in hello_world_ai method: {e}")
            raise Exception(f"Failed to execute hello_world_ai: {e}")

    async def check_gpt_oss(self) -> str:
        """using OpenAI GPT-OSS models via Amazon Bedrock"""
        try:
            # Initialize the Bedrock client
            bedrock_runtime = boto3.client(
                service_name="bedrock-runtime",
                region_name="us-east-1",  # OpenAI models are available in us-east-1
            )

            # Prepare the request
            model_id = "openai.gpt-oss-120b-1:0"
            question = "What is AI? Please provide a clear and concise explanation."

            func_model_id = get_gpt_model_id("gpt-oss")
            logger.info(f"Using GPT-OSS model-{model_id} gpt-oss-{func_model_id}")
            logger.info(f"Question-{question}")

            # OpenAI models use the Chat Completions API format
            request_body = json.dumps(
                {
                    "messages": [{"role": "user", "content": question}],
                    "max_tokens": 1000,
                    "temperature": 0.7,
                    "top_p": 1,
                }
            )

            logger.info(f"Request body: {request_body}")

            # Invoke the model
            response = bedrock_runtime.invoke_model(
                modelId=model_id,
                contentType="application/json",
                accept="application/json",
                body=request_body,
            )

            logger.info(f"Response from Bedrock: {response}")

            # Parse the response
            response_body = json.loads(response["body"].read())
            logger.info(f"Response body: {response_body}")

            # OpenAI models return response in 'choices' format
            choices = response_body.get("choices", [])
            if choices and len(choices) > 0:
                message = choices[0].get("message", {})
                answer = message.get("content", "").strip()

                # Clean up reasoning tags if present (GPT-OSS sometimes includes these)
                answer = re.sub(
                    r"<reasoning>.*?</reasoning>", "", answer, flags=re.DOTALL
                ).strip()
            else:
                answer = "No response received"

            logger.info("GPT-OSS hello_world_ai executed successfully")
            return answer

        except Exception as e:
            logger.error(f"Error in check_gpt_oss method: {e}")
            raise Exception(f"Failed to execute check_gpt_oss: {e}")


# this endpoint is disabled for now (needs IAM role with appropriate
# Bedrock access)
# @app.get("/api/list-models-in-account")
# async def list_models_in_account():
#     """
#     List all models available in the AWS account.

#     **GET /api/list-models-in-account**

#     **Response:**
#     - 200: JSON with model IDs and names
#     - 500: Error occurred
#     """
#     try:
#         rag_service = CheckRAGService()
#         models = await rag_service.list_all_models()
#         return {
#             "status": "success",
#             "models": models,
#             "timestamp": datetime.now(timezone.utc).isoformat(),
#         }
#     except Exception as e:
#         logging.error(f"Error listing models: {e}")
#         raise HTTPException(status_code=500, detail="Internal server error")


# this code is from ingestion (if we ever change the model)
# embeddings generation code for reference
# Prepare the request body based on the model
# if 'titan' in self.model_id.lower():
#     # Amazon Titan Embed model format
#     body = json.dumps({
#         "inputText": chunk.text
#     })
# elif 'cohere' in self.model_id.lower():
#     # Cohere embed model format
#     body = json.dumps({
#         "texts": [chunk.text],
#         "input_type": "search_document"
#     })
# else:
#     # Generic format - adjust based on your specific model
#     body = json.dumps({
#         "inputText": chunk.text
#     })

# Extract embedding based on model type
# if 'titan' in self.model_id.lower():
#     embedding = response_body.get('embedding', [])
# elif 'cohere' in self.model_id.lower():
#     embedding = response_body.get('embeddings', [[]])[0]
# else:
#     embedding = response_body.get('embedding', [])
