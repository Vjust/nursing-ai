import boto3
import json
import logging
from botocore.exceptions import ClientError, NoCredentialsError
from typing import List, Dict, Any

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class BedrockModelTester:
    def __init__(self, region_name: str = 'us-east-1'):
        """
        Initialize Bedrock client

        Args:
            region_name: AWS region where Bedrock is available
        """
        self.region_name = region_name
        try:
            # Initialize Bedrock clients
            self.bedrock_client = boto3.client('bedrock', region_name=region_name)
            self.bedrock_runtime = boto3.client('bedrock-runtime', region_name=region_name)
            logger.info(f"Bedrock connected. Bedrock clients initialized for region: {region_name}")
        except NoCredentialsError:
            logger.error("AWS credentials not found. Please configure your credentials.")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Bedrock clients: {str(e)}")
            raise

    def list_foundation_models(self) -> List[Dict[str, Any]]:
        """
        List all available foundation models in Bedrock

        Returns:
            List of available models
        """
        try:
            response = self.bedrock_client.list_foundation_models()
            models = response.get('modelSummaries', [])
            logger.info(f"Found {len(models)} foundation models")
            return models
        except ClientError as e:
            logger.error(f"Error listing foundation models: {e}")
            return []

    def search_models_by_name(self, search_terms: List[str]) -> List[Dict[str, Any]]:
        """
        Search for models containing specific terms

        Args:
            search_terms: List of terms to search for in model names/IDs

        Returns:
            List of matching models
        """
        all_models = self.list_foundation_models()
        matching_models = []

        for model in all_models:
            model_id = model.get('modelId', '').lower()
            model_name = model.get('modelName', '').lower()

            for term in search_terms:
                if term.lower() in model_id or term.lower() in model_name:
                    matching_models.append(model)
                    break

        return matching_models

    def check_model_access(self, model_id: str) -> Dict[str, Any]:
        """
        Check if a specific model is accessible

        Args:
            model_id: The model ID to test

        Returns:
            Dictionary with access status and details
        """
        result = {
            'model_id': model_id,
            'accessible': False,
            'error': None,
            'details': {}
        }

        try:
            # Try to get model details
            model_details = self.bedrock_client.get_foundation_model(modelIdentifier=model_id)
            result['accessible'] = True
            result['details'] = {
                'modelName': model_details.get('modelDetails', {}).get('modelName'),
                'providerName': model_details.get('modelDetails', {}).get('providerName'),
                'modelArn': model_details.get('modelDetails', {}).get('modelArn'),
                'inputModalities': model_details.get('modelDetails', {}).get('inputModalities', []),
                'outputModalities': model_details.get('modelDetails', {}).get('outputModalities', []),
                'responseStreamingSupported': model_details.get('modelDetails', {}).get('responseStreamingSupported'),
                'customizationsSupported': model_details.get('modelDetails', {}).get('customizationsSupported', [])
            }
            logger.info(f"✓ Model {model_id} is accessible")

        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            result['error'] = f"{error_code}: {error_message}"
            logger.warning(f"✗ Model {model_id} is not accessible: {result['error']}")

        except Exception as e:
            result['error'] = str(e)
            logger.warning(f"✗ Error checking model {model_id}: {result['error']}")

        return result

    def test_model_invoke(self, model_id: str, test_prompt: str = "Hello, how are you?") -> Dict[str, Any]:
        """
        Test if we can actually invoke a model

        Args:
            model_id: The model ID to test
            test_prompt: Simple test prompt

        Returns:
            Dictionary with invocation results
        """
        result = {
            'model_id': model_id,
            'invocation_successful': False,
            'response': None,
            'error': None
        }

        # Different payload formats for different model types
        payloads = {
            'anthropic': {
                "prompt": f"\n\nHuman: {test_prompt}\n\nAssistant:",
                "max_tokens_to_sample": 100,
                "temperature": 0.7
            },
            'ai21': {
                "prompt": test_prompt,
                "maxTokens": 100,
                "temperature": 0.7
            },
            'meta': {
                "prompt": test_prompt,
                "max_gen_len": 100,
                "temperature": 0.7
            },
            'mistral': {
                "prompt": test_prompt,
                "max_tokens": 100,
                "temperature": 0.7
            },
            'generic': {
                "inputText": test_prompt,
                "textGenerationConfig": {
                    "maxTokenCount": 100,
                    "temperature": 0.7
                }
            }
        }

        # Try different payload formats
        for provider, payload in payloads.items():
            try:
                response = self.bedrock_runtime.invoke_model(
                    modelId=model_id,
                    body=json.dumps(payload),
                    contentType='application/json'
                )

                response_body = json.loads(response['body'].read())
                result['invocation_successful'] = True
                result['response'] = response_body
                result['provider_format'] = provider
                logger.info(f"✓ Successfully invoked {model_id} using {provider} format")
                break

            except ClientError as e:
                error_code = e.response['Error']['Code']
                if error_code == 'ValidationException' and provider != 'generic':
                    # Try next payload format
                    continue
                else:
                    result['error'] = f"{error_code}: {e.response['Error']['Message']}"
                    break
            except Exception as e:
                result['error'] = str(e)
                break

        if not result['invocation_successful'] and not result['error']:
            result['error'] = "All payload formats failed"

        return result

def main():
    """
    Main function to test GPT OSS models access
    """
    # Models to test
    target_models = ['gpt-oss-120b', 'gpt-oss-20b']

    # You can test different regions where Bedrock is available
    regions_to_test = ['us-east-1', 'us-west-2', 'eu-west-1']

    for region in regions_to_test:
        print(f"\n{'='*60}")
        print(f"Testing region: {region}")
        print(f"{'='*60}")

        try:
            tester = BedrockModelTester(region_name=region)

            # First, list all available models to see what's available
            print(f"\n📋 Listing all available models in {region}:")
            all_models = tester.list_foundation_models()

            if not all_models:
                print("❌ No models found or unable to access Bedrock in this region")
                continue

            # Show first few models as sample
            print(f"Found {len(all_models)} total models. Sample models:")
            for i, model in enumerate(all_models[:5]):
                print(f"  {i+1}. {model.get('modelId')} ({model.get('modelName', 'N/A')})")
            if len(all_models) > 5:
                print(f"  ... and {len(all_models) - 5} more")

            # Search for GPT OSS models specifically
            print(f"\n🔍 Searching for GPT OSS models:")
            search_terms = ['gpt-oss', 'gpt_oss', 'gptoss']
            matching_models = tester.search_models_by_name(search_terms)

            if matching_models:
                print(f"Found {len(matching_models)} matching models:")
                for model in matching_models:
                    print(f"  ✓ {model.get('modelId')} - {model.get('modelName', 'N/A')}")
            else:
                print("❌ No GPT OSS models found")

            # Test specific target models
            print(f"\n🧪 Testing access to target models:")
            for model_id in target_models:
                print(f"\nTesting {model_id}:")

                # Check model access
                access_result = tester.check_model_access(model_id)

                if access_result['accessible']:
                    print(f"  ✅ Access: GRANTED")
                    details = access_result['details']
                    print(f"     Provider: {details.get('providerName', 'N/A')}")
                    print(f"     Input: {', '.join(details.get('inputModalities', []))}")
                    print(f"     Output: {', '.join(details.get('outputModalities', []))}")
                    print(f"     Streaming: {details.get('responseStreamingSupported', 'N/A')}")

                    # Try to invoke the model
                    print(f"  🚀 Testing invocation...")
                    invoke_result = tester.test_model_invoke(model_id)

                    if invoke_result['invocation_successful']:
                        print(f"     ✅ Invocation: SUCCESS")
                        print(f"     Format: {invoke_result.get('provider_format', 'N/A')}")
                    else:
                        print(f"     ❌ Invocation: FAILED")
                        print(f"     Error: {invoke_result.get('error', 'Unknown error')}")
                else:
                    print(f"  ❌ Access: DENIED")
                    print(f"     Error: {access_result.get('error', 'Unknown error')}")

            # Show all available model IDs for reference
            print(f"\n📝 All available model IDs in {region}:")
            for model in sorted(all_models, key=lambda x: x.get('modelId', '')):
                model_id = model.get('modelId', 'N/A')
                provider = model.get('providerName', 'N/A')
                print(f"  {model_id} ({provider})")

        except Exception as e:
            print(f"❌ Failed to test region {region}: {str(e)}")

    print(f"\n{'='*60}")
    print("Testing completed!")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
