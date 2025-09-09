import logging
import os

import boto3
import weaviate
from botocore.exceptions import ClientError

from fastapi import HTTPException

# Configure logging
logging.basicConfig(level=logging.INFO)


class RAGCollection:
    def __init__(self):
        # Initialize the Weaviate client
        self.client = weaviate.connect_to_local(
            headers={
                "X-AWS-Access-Key": os.getenv("AWS_ACCESS_KEY_ID"),
                "X-AWS-Secret-Key": os.getenv("AWS_SECRET_ACCESS_KEY"),
            }
        )

        # Initialize S3 client with proper configuration
        self.s3_client = boto3.client(
            "s3",
            region_name="us-east-1",  # Adjust to your region
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        )

    def create_presigned_url(self, bucket_name, object_key, expiration=3600):
        """Generate a presigned URL to share an S3 object

        :param bucket_name: string
        :param object_key: string
        :param expiration: Time in seconds for the presigned URL to remain valid
        :return: Presigned URL as string. If error, returns None.
        """

        try:
            # First check if the object exists
            self.s3_client.head_object(Bucket=bucket_name, Key=object_key)

            # Generate a presigned URL for the S3 object
            response = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket_name, "Key": object_key},
                ExpiresIn=expiration,
            )
            logging.info(f"Generated presigned URL for {object_key}")
            return response
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            if error_code == "404":
                logging.warning(
                    f"Object {object_key} not found in bucket {bucket_name}"
                )
            else:
                logging.error(f"Error generating presigned URL for {object_key}: {e}")
            return None
        except Exception as e:
            logging.error(f"Unexpected error generating presigned URL: {e}")
            return None

    async def get_rag_data(self, prompt: str):
        try:
            class_name = "rag_docs"
            collection = self.client.collections.get(class_name)
            generatePrompt = """Based on the following context[retrieved context], " \
            "answer the question: [prompt]"""
            if not collection:
                raise HTTPException(status_code=404, detail="Collection not found")

            response = collection.generate.near_text(
                query=prompt, limit=3, single_prompt=generatePrompt
            )
        except Exception as e:
            logging.error(f"Error in get_rag_data: {e}")
            raise HTTPException(
                status_code=500, detail=f"Error retrieving data: {str(e)}"
            )

        # Process each object and add presigned URLs
        bucket_name = "grady-sample-docs"
        updated_objects = []

        for obj in response.objects:
            try:
                # Create a copy of the object to modify
                updated_obj = obj

                # Check if the object has both docText and source properties
                if (
                    hasattr(obj, "properties")
                    and obj.properties
                    and "docText" in obj.properties
                    and "source" in obj.properties
                ):
                    object_key = obj.properties.get("source", "")
                    if object_key:
                        # Generate presigned URL
                        presigned_url = self.create_presigned_url(
                            bucket_name, object_key
                        )
                        if presigned_url:
                            # Update the object's source property with the presigned URL
                            try:
                                # Update the properties in the response object
                                if hasattr(updated_obj, "properties"):
                                    updated_obj.properties["source"] = presigned_url
                                logging.info(
                                    f"Updated source URL for object {obj.uuid}"
                                )
                            except Exception as e:
                                logging.error(f"Failed to update object property: {e}")
                        else:
                            logging.warning(
                                f"Could not generate presigned URL for {object_key}"
                            )
                    else:
                        logging.info(f"No source key found for object {obj.uuid}")
                else:
                    logging.info(
                        f"Missing required props (docText/source) for object {obj.uuid}"
                    )

                updated_objects.append(updated_obj)
            except Exception as e:
                logging.error(f"Error processing object {obj.uuid}: {e}")
                updated_objects.append(obj)

        # Create a new response with updated objects
        response.objects = updated_objects

        # Return the updated response
        return response

    def close(self):
        """Close the Weaviate client connection"""
        if hasattr(self, "client"):
            self.client.close()
            logging.info("Weaviate client connection closed")


# Export the class
if __name__ == "__main__":
    import asyncio

    async def main():
        get_rag = None
        try:
            get_rag = RAGCollection()
            # Example usage - you would need to provide a prompt
            # result = await get_rag.get_rag_data("Your prompt here")
            # print(result)
        except Exception as e:
            logging.error(f"Error in main: {e}")
        finally:
            # Ensure client is closed
            if get_rag:
                get_rag.close()

    # Run the async main function
    asyncio.run(main())
