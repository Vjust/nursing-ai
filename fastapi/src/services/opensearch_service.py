import asyncio
import logging
import os
import urllib.parse
from datetime import datetime
from typing import Any, Dict, List

import boto3
from aws_requests_auth.aws_auth import AWSRequestsAuth
from opensearchpy import OpenSearch, RequestsHttpConnection, helpers
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)
# Suppress logs from SentenceTransformer and boto3 credential loading
logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
logging.getLogger("botocore.credentials").setLevel(logging.WARNING)


class OpenSearchService:
    def ensure_client(self):
        if self.client is None:
            self.client = self.create_client()

    def __init__(self):
        # Only set up config, do NOT connect to OpenSearch here
        self.host = os.getenv("OPENSEARCH_HOST")
        self.client = None
        self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
        self.index_name = os.getenv("OPENSEARCH_INDEX")
        self.vector_dimension = 384  # Dimension for 'all-MiniLM-L6-v2' model

    def create_client(self):
        """
        Create and return an OpenSearch client with enhanced error handling
        """
        try:
            credentials = boto3.Session().get_credentials()
            if not credentials:
                raise ValueError("Unable to retrieve AWS credentials")

            frozen_creds = credentials.get_frozen_credentials()
            endpoint = os.getenv("OPENSEARCH_ENDPOINT")
            host = urllib.parse.urlparse(endpoint).hostname
            region = os.getenv("AWS_REGION", "us-east-1")

            if not host:
                raise ValueError("Invalid endpoint URL")

            logger.info("Creating OpenSearch client for host")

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

            # Test the connection (move to async initialize_index)
            return client

        except Exception as e:
            logger.error(f"Failed to create OpenSearch client: {str(e)}")
            raise e

    async def initialize_index(self):
        """Create the OpenSearch index with proper mappings for vector search"""
        try:
            # Connect to OpenSearch here, with timeout and error handling
            self.ensure_client()
            if self.client is None:
                logger.error(
                    "OpenSearch client is not initialized; cannot initialize index."
                )
                raise Exception("OpenSearch client is not initialized")
            # Test the connection
            if self.client is None:
                logger.error("OpenSearch client is not initialized before info() call.")
                raise Exception("OpenSearch client is not initialized")
            try:
                info = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: self.client.info()
                )
                logger.info(
                    f"Connected to OpenSearch cluster: {info['version']['number']}"
                )
            except Exception as e:
                logger.error(f"Failed to connect to OpenSearch cluster: {e}")
                raise Exception(f"Failed to connect to OpenSearch cluster: {e}")

            # Check if index exists
            if self.client is None:
                logger.error(
                    "OpenSearch client is not initialized before indices.exists() call."
                )
                raise Exception("OpenSearch client is not initialized")
            exists = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.client.indices.exists(index=self.index_name)
            )
            if not exists:
                # Define index mapping
                mapping = {
                    "mappings": {
                        "properties": {
                            "document_id": {"type": "keyword"},
                            "filename": {"type": "text"},
                            "content": {"type": "text"},
                            "content_vector": {
                                "type": "knn_vector",
                                "dimension": self.vector_dimension,
                                "method": {
                                    "name": "hnsw",
                                    "space_type": "cosinesimil",
                                    "engine": "nmslib",
                                    "parameters": {"ef_construction": 128, "m": 16},
                                },
                            },
                            "chunk_index": {"type": "integer"},
                            "metadata": {"type": "object"},
                            "upload_date": {"type": "date"},
                            "s3_key": {"type": "keyword"},
                        }
                    },
                    "settings": {
                        "index": {"knn": True, "knn.algo_param.ef_search": 100}
                    },
                }

                # Create index
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.client.indices.create(
                        index=self.index_name, body=mapping
                    ),
                )
                logger.info(f"Created OpenSearch index: {self.index_name}")
            else:
                logger.info(f"OpenSearch index already exists: {self.index_name}")

        except Exception as e:
            logger.error(f"Error initializing OpenSearch index: {e}")
            raise Exception(f"Failed to initialize OpenSearch index: {e}")

    async def index_document_chunks(
        self,
        document_id: str,
        filename: str,
        chunks: List[str],
        metadata: Dict[str, Any],
        s3_key: str,
    ):
        """Index document chunks with embeddings"""
        try:
            self.ensure_client()
            # Generate embeddings for chunks
            embeddings = self.embedding_model.encode(chunks)

            # Prepare documents for bulk indexing
            actions = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                doc = {
                    "_index": self.index_name,
                    "_source": {
                        "document_id": document_id,
                        "filename": filename,
                        "content": chunk,
                        "content_vector": embedding.tolist(),
                        "chunk_index": i,
                        "metadata": metadata,
                        "upload_date": datetime.utcnow().isoformat(),
                        "s3_key": s3_key,
                    },
                }
                actions.append(doc)

            # Bulk index documents
            success, failed = 0, 0
            for ok, result in helpers.bulk(self.client, actions, raise_on_error=False):
                if ok:
                    success += 1
                else:
                    failed += 1
                    logger.error(f"Failed to index document: {result}")

            logger.info(f"Indexed {success} chunks successfully, {failed} failed")
            return success, failed

        except Exception as e:
            logger.error(f"Error indexing document chunks: {e}")
            raise Exception(f"Failed to index document chunks: {e}")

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

    async def delete_document(self, document_id: str) -> bool:
        """Delete all chunks for a specific document"""
        try:
            self.ensure_client()
            if self.client is None:
                logger.error(
                    "OpenSearch client is not initialized; cannot delete document."
                )
                raise Exception("OpenSearch client is not initialized")
            # Delete by query
            delete_body = {"query": {"term": {"document_id": document_id}}}

            response = self.client.delete_by_query(
                index=self.index_name, body=delete_body
            )

            deleted_count = response.get("deleted", 0)
            logger.info(f"Deleted {deleted_count} chunks for document {document_id}")
            return True

        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            raise Exception(f"Failed to delete document: {e}")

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

    async def health_check(self) -> bool:
        """Check if OpenSearch service is healthy"""
        try:
            self.ensure_client()
            if self.client is None:
                logger.error(
                    "OpenSearch client is not initialized; cannot perform health check."
                )
                return False
            # Check cluster health
            health = self.client.cluster.health()
            return health["status"] in ["green", "yellow"]
        except Exception as e:
            logger.error(f"OpenSearch health check failed: {e}")
            return False

    async def clear_index(self):
        """Clear all documents from the index"""
        try:
            self.ensure_client()
            if self.client is None:
                logger.error(
                    "OpenSearch client is not initialized; cannot clear index."
                )
                raise Exception("OpenSearch client is not initialized")
            self.client.indices.delete(index=self.index_name)
            logger.info(f"Deleted index: {self.index_name}")
        except Exception as e:
            logger.error(f"Error clearing index: {e}")
            raise Exception(f"Failed to clear index: {e}")
