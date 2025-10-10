import os
import json
import logging
import urllib.parse
from typing import Any, Dict, List

import boto3
from aws_requests_auth.aws_auth import AWSRequestsAuth
from opensearchpy import OpenSearch, RequestsHttpConnection

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger()
logger.setLevel(logging.INFO)

DIMENSIONS = 1536  # Dimension for 'all-MiniLM-L6-v2' model
TEXT_EMBEDDINGS_MODEL = "amazon.titan-embed-text-v1"
ENCODING_NAME = "cl100k_base"  # OpenAI's encoding for text-embedding models
CHUNK_SIZE = 1000  # Max tokens per chunk
CHUNK_OVERLAP = 200  # Overlap tokens between chunks
AWS_REGION = os.environ["AWS_REGION"]


class OpenSearchService:
    def __init__(self):
        self.host = os.environ["OPENSEARCH_DOMAIN_ENDPOINT"]
        self.region = os.environ["AWS_REGION"]
        self.embeddings_model_id = TEXT_EMBEDDINGS_MODEL
        self.bedrock_client = boto3.client("bedrock-runtime", region_name=self.region)
        self.index_name = os.environ["OPENSEARCH_INDEX_NAME"]
        self.vector_dimension = DIMENSIONS  # Dimension for 'all-MiniLM-L6-v2' model
        self.client = self.get_opensearch_client(self.host, self.region)
        logger.info(
            f"OpenSearchService initialized with host: {self.host}, \
                  region: {self.region}, index: {self.index_name}"
        )

    # TODO - since this is shared between ingestion and fastapi, move to common lib
    def do_query_embedding(self, text: str) -> list:
        """Generate embedding using Amazon Titan (same as indexing)"""
        try:
            body = json.dumps({"inputText": text})
            response = self.bedrock_client.invoke_model(
                body=body,
                modelId=self.embeddings_model_id,
                accept="application/json",
                contentType="application/json",
            )

            response_body = json.loads(response["body"].read())
            return response_body["embedding"]
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise e

    def check_opensearch_index(self, client: OpenSearch, index_name: str) -> bool:
        """
        Check if the specified OpenSearch index exists
        """
        try:
            if client.indices.exists(index=index_name):
                logger.info(f"Index '{index_name}' already exists.")
                return True
            else:
                logger.info(f"Index '{index_name}' does not exist.")
                return False
        except Exception as e:
            logger.error(f"Error checking index existence: {e}")
            raise e

    def get_opensearch_client(self, endpoint: str, region: str) -> OpenSearch:
        """
        Create and return an OpenSearch client with enhanced error handling
        """
        try:
            credentials = boto3.Session().get_credentials()
            if not credentials:
                raise ValueError("Unable to retrieve AWS credentials")

            frozen_creds = credentials.get_frozen_credentials()
            host = urllib.parse.urlparse(endpoint).hostname

            if not host:
                raise ValueError(f"Invalid endpoint URL: {endpoint}")

            logger.info(f"Creating OpenSearch client for host: {host}")

            awsauth = AWSRequestsAuth(
                aws_access_key=frozen_creds.access_key,
                aws_secret_access_key=frozen_creds.secret_key,
                aws_token=frozen_creds.token,
                aws_host=host,
                aws_region=region,
                aws_service="es",
            )

            client = OpenSearch(
                hosts=[{"host": host, "port": 443}],
                http_auth=awsauth,
                use_ssl=True,
                verify_certs=True,
                connection_class=RequestsHttpConnection,
                timeout=30,
                max_retries=3,
                retry_on_timeout=True,
            )

            # Test the connection
            info = client.info()
            logger.info(f"Connected to OpenSearch cluster: {info['version']['number']}")

            return client

        except Exception as e:
            logger.error(f"Failed to create OpenSearch client: {str(e)}")
            raise e

    async def hybrid_search(
        self, query_text: str, top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search (text + vector)
        """

        query_vector = self.do_query_embedding(query_text)
        search_body = {
            "size": top_k,
            "query": {
                "bool": {
                    "should": [
                        {
                            "multi_match": {
                                "query": query_text,
                                "fields": ["content"],
                                "type": "best_fields",
                            }
                        },
                        {"knn": {"embedding": {"vector": query_vector, "k": top_k}}},
                    ],
                    "minimum_should_match": 1,
                }
            },
            "_source": [
                "id",
                "content",
                "category",
                "timestamp",
                "file_key",
                "file_path",
                "chunk_id",
                "metadata",
            ],
        }

        try:
            response = self.client.search(index=self.index_name, body=search_body)
            logger.info(
                f"Hybrid search completed. \
                Found {len(response['hits']['hits'])} results"
            )

            # Format results to show content clearly
            formatted_results = []
            for hit in response["hits"]["hits"]:
                source = hit["_source"]
                formatted_results.append(
                    {
                        "_id": hit["_id"],
                        "file_key": source.get("file_key", ""),
                        "file_path": source.get("file_path", ""),
                        "chunk_id": source.get("chunk_id", ""),
                        "content": source.get("content", ""),
                        "category": source.get("category", ""),
                        "timestamp": source.get("timestamp", ""),
                        "score": hit["_score"],
                        "metadata": source.get("metadata", {}),
                    }
                )

            logger.info(f"Hybrid search results for {query_text}: {formatted_results}")

            # Calculate total hits with fallback
            if "total" in response["hits"]:
                total_hits = response["hits"]["total"]["value"]
            else:
                total_hits = len(response["hits"]["hits"])

            logger.info(f"Total hits for hybrid_search{query_text}: {total_hits}")

            return formatted_results
        except Exception as e:
            logger.error(f"Error performing hybrid search: {str(e)}")
            raise e

    async def search_documents(
        self, query: str, top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search documents using vector similarity"""
        try:
            # Generate query embedding
            query_embedding = self.do_query_embedding(query)

            # Prepare search query
            search_body = {
                "size": top_k,
                "query": {
                    "knn": {
                        "embedding": {  # Changed from "content_vector" to "embedding"
                            "vector": query_embedding,
                            "k": top_k,
                        }
                    }
                },
            }

            # Execute search
            response = self.client.search(index=self.index_name, body=search_body)

            # Process results
            results = []
            for hit in response["hits"]["hits"]:
                source = hit["_source"]
                results.append(
                    {
                        "_id": hit["_id"],
                        "file_path": source.get("file_path", ""),
                        "chunk_id": source.get("chunk_id", ""),
                        "file_key": source.get("file_key", ""),
                        "content": source.get("content", ""),
                        "category": source.get("category", ""),
                        "timestamp": source.get("timestamp", ""),
                        "score": hit["_score"],
                        "metadata": source.get("metadata", {}),
                    }
                )

            return results

        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            raise Exception(f"Failed to search documents: {e}")

    async def get_document_stats(self) -> Dict[str, Any]:
        """Get statistics about indexed documents"""
        try:
            # Get index stats
            stats = self.client.indices.stats(index=self.index_name)

            # Get document count
            count_response = self.client.count(index=self.index_name)
            total_docs = count_response["count"]

            # Get unique documents
            agg_body = {
                "size": 0,
                "aggs": {"unique_documents": {"cardinality": {"field": "document_id"}}},
            }

            agg_response = self.client.search(index=self.index_name, body=agg_body)

            unique_docs = agg_response["aggregations"]["unique_documents"]["value"]

            return {
                "total_chunks": total_docs,
                "unique_documents": int(unique_docs),
                "index_size_bytes": stats["indices"][self.index_name]["total"]["store"][
                    "size_in_bytes"
                ],
            }

        except Exception as e:
            logger.error(f"Error getting document stats: {e}")
            raise Exception(f"Failed to get document stats: {e}")

    async def health_check(self) -> Dict[str, Any]:
        """Check if OpenSearch service is healthy and return detailed status"""
        try:
            logger.info("Performing health check on OpenSearch service")
            if self.client is None:
                logger.error(
                    "OpenSearch client is not initialized; cannot perform health check."
                )
                return {
                    "status": "unhealthy",
                    "client_initialized": False,
                    "error": "OpenSearch client is not initialized",
                }

            # Check cluster health
            health = self.client.cluster.health()
            cluster_status = health["status"]

            # Check if index exists
            if not self.index_name:
                return {
                    "status": "unhealthy",
                    "client_initialized": True,
                    "cluster_status": cluster_status,
                    "index_exists": False,
                    "error": "Index name is not configured",
                }

            index_exists = self.check_opensearch_index(self.client, self.index_name)
            if not index_exists:
                logger.warning(f"Index '{self.index_name}' does not exist.")
                return {
                    "status": "unhealthy",
                    "client_initialized": True,
                    "cluster_status": cluster_status,
                    "index_exists": False,
                    "index_name": self.index_name,
                    "error": f"Index '{self.index_name}' does not exist",
                }

            # Determine overall health
            is_healthy = cluster_status in ["green", "yellow"]

            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "client_initialized": True,
                "cluster_status": cluster_status,
                "index_exists": True,
                "index_name": self.index_name,
                "cluster_name": health.get("cluster_name"),
            }

        except Exception as e:
            logger.error(f"OpenSearch health check failed: {e}")
            return {
                "status": "unhealthy",
                "client_initialized": self.client is not None,
                "error": str(e),
            }

    async def get_document(self, document_id):
        """
        Retrieve a document from OpenSearch by document_id

        Args:
            client: OpenSearch client instance
            index_name: Name of the OpenSearch index
            document_id: The document ID to search for
            (matches _id field in opensearch)

        Returns:
            dict: Document data if found, empty dict if not found
        """
        try:
            # Search by doc_id field (not the OpenSearch document _id)
            search_body = {
                "query": {"term": {"_id": document_id}},
                "_source": {
                    "excludes": ["embedding"]  # Don't return the large embedding vector
                },
            }

            logger.info(
                "Searching for document with _id: %s in index: %s",
                document_id,
                self.index_name,
            )
            response = self.client.search(index=self.index_name, body=search_body)

            hits = response.get("hits", {}).get("hits", [])

            if hits:
                # Return the first match (should be unique)
                document = hits[0]["_source"]
                document["_id"] = hits[0]["_id"]  # Include OpenSearch document ID
                document["_score"] = hits[0]["_score"]
                logger.info(f"Document found with doc_id: {document_id}")
                return document
            else:
                logger.info(f"No document found with doc_id: {document_id}")
                return {}

        except Exception as e:
            logger.error(
                f"Error retrieving document with doc_id {document_id}: {str(e)}"
            )
            raise e
