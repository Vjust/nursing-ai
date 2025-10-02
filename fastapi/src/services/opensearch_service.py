import logging
import os
import urllib.parse
from typing import Any, Dict, List

# from arrow import get
import boto3
from aws_requests_auth.aws_auth import AWSRequestsAuth
from opensearchpy import OpenSearch, RequestsHttpConnection
from sentence_transformers import SentenceTransformer

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger()
logger.setLevel(logging.INFO)


class OpenSearchService:
    def ensure_client(self):
        logger.info("Ensuring OpenSearch client is initialized")
        self.client = self.get_opensearch_client(self.host, self.region)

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

    def __init__(self):
        # Only set up config, do NOT connect to OpenSearch here
        self.host = os.environ["OPENSEARCH_DOMAIN_ENDPOINT"]
        self.region = os.environ["AWS_REGION"]
        self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
        self.index_name = os.environ["OPENSEARCH_INDEX_NAME"]
        self.vector_dimension = 384  # Dimension for 'all-MiniLM-L6-v2' model
        self.client = self.get_opensearch_client(self.host, self.region)
        logger.info(
            f"OpenSearchService initialized with host: {self.host}, \
                  region: {self.region}, index: {self.index_name}"
        )

    async def search_documents(
        self, query: str, top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search documents using vector similarity"""
        try:
            self.ensure_client()
            if self.client is None:
                logger.error(
                    "OpenSearch client is not initialized; cannot search documents."
                )
                raise Exception("OpenSearch client is not initialized")
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query])[0]

            # Prepare search query
            search_body = {
                "size": top_k,
                "query": {
                    "knn": {
                        "content_vector": {
                            "vector": query_embedding.tolist(),
                            "k": top_k,
                        }
                    }
                },
                "_source": [
                    "document_id",
                    "filename",
                    "content",
                    "chunk_index",
                    "metadata",
                    "s3_key",
                ],
            }

            # Execute search
            response = self.client.search(index=self.index_name, body=search_body)

            # Process results
            results = []
            for hit in response["hits"]["hits"]:
                source = hit["_source"]
                results.append(
                    {
                        "document_id": source["document_id"],
                        "filename": source["filename"],
                        "content": source["content"],
                        "score": hit["_score"],
                        "chunk_index": source["chunk_index"],
                        "metadata": source.get("metadata", {}),
                        "s3_key": source["s3_key"],
                    }
                )

            return results

        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            raise Exception(f"Failed to search documents: {e}")

    async def get_document_stats(self) -> Dict[str, Any]:
        """Get statistics about indexed documents"""
        try:
            self.ensure_client()
            if self.client is None:
                logger.error(
                    "OpenSearch client is not initialized; cannot get document stats."
                )
                raise Exception("OpenSearch client is not initialized")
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
            self.ensure_client()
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
