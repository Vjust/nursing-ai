import json
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection
from aws_requests_auth.aws_auth import AWSRequestsAuth
import logging
import urllib.parse
import os
from typing import Any, Dict, List


#
# {
#   "create_index": true,
#   "index_name": "custom-index-name"  // optional, defaults to opensearch_index_name
# }


# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

opensearch_endpoint = os.environ["OPENSEARCH_DOMAIN_ENDPOINT"]
aws_region = os.environ["AWS_REGION"]
env_opensearch_index_name = os.environ["OPENSEARCH_INDEX_NAME"]


def lambda_handler(event, context):
    # Initialize client
    client = get_opensearch_client(opensearch_endpoint, aws_region)

    try:
        index_name = ""
        # Check if create_index parameter is present
        #  {
        #   "create_index": true,
        #   "index_name": "custom-index-name"
        # }
        if event.get("create_index"):
            index_name = event.get("index_name")
            response = opensearch_create_index(client, index_name)
            return {"statusCode": 200, "body": response}

        # Check if create_index parameter is present
        #  {
        #   "query_doc_id": document_id,
        # }
        if event.get("query_doc_id"):
            doc_id = event.get("query_doc_id")
            index_name = env_opensearch_index_name
            response = get_document_by_id(client, index_name, doc_id)
            return {"statusCode": 200, "body": response}

        #  {
        #   "query_all_docs": true
        # }
        if event.get("query_all_docs"):
            index_name = env_opensearch_index_name
            response = get_all_docs(client, index_name)
            return {"statusCode": 200, "body": response}

        #  {
        #   "test_ai_model": true
        # }
        if event.get("test_ai_model"):
            response = test_ai_model()
            return {"statusCode": 200, "body": response}

        #  {
        #   "search_docs": "query text"
        #   "model_id": "amazon.titan-embed-text-v1"  // optional, defaults to titan
        # }
        if event.get("search_docs"):
            index_name = env_opensearch_index_name
            query_text = event.get("search_docs")
            model_id = event.get("model_id", "amazon.titan-embed-text-v1")
            logger.info(f"Using model_id: {model_id} for embedding")
            logger.info(f"query: {query_text}")
            response = search_documents(
                client, index_name, query=query_text, model_id=model_id
            )
            return {"statusCode": 200, "body": response}

        #  {
        #   "hybrid_search": "query text"
        # }
        if event.get("hybrid_search"):
            index_name = env_opensearch_index_name
            query_text = event.get("hybrid_search")
            logger.info(f"query: {query_text}")
            response = hybrid_search(client, index_name, query_text=query_text)
            return {"statusCode": 200, "body": json.dumps(response, default=str)}

        ## Caution: This will delete all documents in the index !!!
        ## adding a random string to avoid accidental deletes
        #  {
        #   "clear_all_docs_xxxxx": "xxxxx"
        # }
        if event.get("clear_all_docs_43896734"):
            index_name = env_opensearch_index_name
            response = clear_all_documents(client, index_name, random_string="43896734")
            return {"statusCode": 200, "body": response}

        index_name = event.get("index_name", env_opensearch_index_name)

        # work with the index from env variable
        index_name = env_opensearch_index_name

        # Example document with embedding
        document = {
            "id": "doc-1",
            "title": "Sample Document",
            "content": "This is a sample document for vector search",
            "category": "example",
            "timestamp": "2024-01-01T00:00:00Z",
            "metadata": {"source": "lambda"},
            "embedding": [0.1] * 1536,  # Your actual OpenAI embedding here
        }

        # Index document
        index_response = index_document_with_vector(client, index_name, document)

        # Perform vector search
        search_results = vector_search(client, index_name, [0.1] * 1536, size=5)

        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": "Vector search setup completed",
                    "indexed_document": index_response["_id"],
                    "search_results_count": len(search_results["hits"]["hits"]),
                }
            ),
        }

    except Exception as e:
        logger.error(f"Lambda execution failed: {str(e)}")
        return {"statusCode": 500, "body": json.dumps({"error": str(e)})}


def get_opensearch_client(endpoint: str, region: str) -> OpenSearch:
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


def opensearch_create_index(client: OpenSearch, index_name: str):
    """
    Create an OpenSearch index with vector search capabilities
    """
    index_mapping = {
        "settings": {
            "number_of_shards": 1,
            "number_of_replicas": 1,
            "index.knn": True,  # Enable k-NN plugin
            "index.knn.algo_param.ef_search": 100,
        },
        "mappings": {
            "properties": {
                "id": {"type": "keyword"},
                "title": {"type": "text"},
                "content": {"type": "text"},
                "category": {"type": "keyword"},
                "timestamp": {"type": "date"},
                "metadata": {"type": "object"},
                "embedding": {
                    "type": "knn_vector",
                    "dimension": 1536,  # OpenAI embedding size
                    "method": {
                        "name": "hnsw",
                        "space_type": "cosinesimil",  # For text embeddings
                        "engine": "lucene",  # Required for OpenSearch 3.x
                        "parameters": {"ef_construction": 256, "m": 16},
                    },
                },
            }
        },
    }

    try:
        if not client.indices.exists(index=index_name):
            response = client.indices.create(index=index_name, body=index_mapping)
            logger.info(f"Index '{index_name}' created successfully: {response}")
            return response
        else:
            logger.info(f"Index '{index_name}' already exists")
            return {"acknowledged": True, "exists": True}

    except Exception as e:
        logger.error(f"Error creating index '{index_name}': {str(e)}")
        raise e


# bulk function
def bulk_insert_documents(client, index_name, documents):
    """
    Bulk insert multiple documents for better performance
    """
    from opensearchpy.helpers import bulk

    actions = []
    for doc in documents:
        action = {
            "_index": index_name,
            "_id": doc.get("id", None),  # Use None to auto-generate ID
            "_source": doc,
        }
        actions.append(action)

    try:
        response = bulk(client, actions)
        return response
    except Exception as e:
        logger.error(f"Bulk insert error: {str(e)}")
        raise


def delete_index(client, index_name, random_string: str) -> dict:
    """
    Delete an index (use with caution)
    """
    try:
        if not random_string or random_string != "43896734":
            raise ValueError("Invalid or missing random string for confirmation")

        if client.indices.exists(index=index_name):
            response = client.indices.delete(index=index_name)
            return response
        else:
            return {"message": f"Index {index_name} does not exist"}
    except Exception as e:
        logger.error(f"Error deleting index: {str(e)}")
        raise


def index_document_with_vector(client: OpenSearch, index_name: str, document: dict):
    """
    Index a document with vector embedding
    """
    try:
        response = client.index(
            index=index_name,
            body=document,
            id=document.get("id"),  # Use document ID if provided
            refresh=True,  # Make document immediately searchable
        )
        logger.info(f"Document indexed successfully: {response['_id']}")
        return response
    except Exception as e:
        logger.error(f"Error indexing document: {str(e)}")
        raise e


def vector_search(
    client: OpenSearch, index_name: str, query_vector: list, size: int = 10
):
    """
    Perform k-NN vector search
    """
    search_body = {
        "size": size,
        "query": {"knn": {"embedding": {"vector": query_vector, "k": size}}},
        "_source": {
            "excludes": ["embedding"]  # Don't return the large embedding vector
        },
    }

    try:
        response = client.search(index=index_name, body=search_body)
        logger.info(
            f"Vector search completed. Found {len(response['hits']['hits'])} results"
        )
        return response
    except Exception as e:
        logger.error(f"Error performing vector search: {str(e)}")
        raise e


def do_query_embedding(text: str) -> List[Any]:
    """Generate embedding using Amazon Titan (same as indexing)"""
    try:
        bedrock_client = boto3.client("bedrock-runtime", region_name=aws_region)

        # Model ID for Claude 3.5 Sonnet
        model_id = "amazon.titan-embed-text-v1"

        body = json.dumps({"inputText": text})
        response = bedrock_client.invoke_model(
            body=body,
            modelId=model_id,
            accept="application/json",
            contentType="application/json",
        )

        response_body = json.loads(response["body"].read())
        return response_body["embedding"]

    except Exception as e:
        logger.error(f"Error generating embedding: {e}")
        raise e


def hybrid_search(
    client: OpenSearch,
    index_name: str,
    query_text: str,
    size: int = 10,
):
    """
    Perform hybrid search (text + vector)
    """

    query_vector = do_query_embedding(query_text)
    search_body = {
        "size": size,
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
                    {"knn": {"embedding": {"vector": query_vector, "k": size}}},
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
        response = client.search(index=index_name, body=search_body)
        logger.info(
            f"Hybrid search completed. Found {len(response['hits']['hits'])} results"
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

        # Calculate total hits with fallback
        if "total" in response["hits"]:
            total_hits = response["hits"]["total"]["value"]
        else:
            total_hits = len(response["hits"]["hits"])

        return {
            "total_hits": total_hits,
            "results": formatted_results,
        }
    except Exception as e:
        logger.error(f"Error performing hybrid search: {str(e)}")
        raise e


def get_document_by_id(client: OpenSearch, index_name: str, document_id: str) -> dict:
    """
    Retrieve a document from OpenSearch by document_id

    Args:
        client: OpenSearch client instance
        index_name: Name of the OpenSearch index
        document_id: The document ID to search for (matches doc_id field in your documents)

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
            f"Searching for document with doc_id: {document_id} in index: {index_name}"
        )
        response = client.search(index=index_name, body=search_body)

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
        logger.error(f"Error retrieving document with doc_id {document_id}: {str(e)}")
        raise e


def get_document_by_opensearch_id(
    client: OpenSearch, index_name: str, opensearch_doc_id: str
) -> dict:
    """
    Retrieve a document from OpenSearch by its internal OpenSearch document _id

    Args:
        client: OpenSearch client instance
        index_name: Name of the OpenSearch index
        opensearch_doc_id: The OpenSearch internal document _id

    Returns:
        dict: Document data if found, empty dict if not found
    """
    try:
        response = client.get(
            index=index_name,
            id=opensearch_doc_id,
            _source_excludes=["embedding"],  # Don't return the large embedding vector
        )

        if response.get("found"):
            document = response["_source"]
            document["_id"] = response["_id"]
            logger.info(f"Document found with OpenSearch _id: {opensearch_doc_id}")
            return document
        else:
            logger.info(f"No document found with OpenSearch _id: {opensearch_doc_id}")
            return {}

    except Exception as e:
        logger.error(
            f"Error retrieving document with _id {opensearch_doc_id}: {str(e)}"
        )
        return {}


def get_documents_by_file_key(
    client: OpenSearch, index_name: str, file_key: str
) -> list:
    """
    Retrieve all document chunks from a specific file

    Args:
        client: OpenSearch client instance
        index_name: Name of the OpenSearch index
        file_key: The file key to search for

    Returns:
        list: List of document chunks from the file
    """
    try:
        search_body = {
            "query": {"term": {"file_key": file_key}},
            "_source": {
                "excludes": ["embedding"]  # Don't return the large embedding vector
            },
            "sort": [
                {"chunk_id": {"order": "asc"}}  # Sort by chunk_id if available
            ],
        }

        response = client.search(
            index=index_name,
            body=search_body,
            size=1000,  # Adjust based on expected number of chunks per file
        )

        hits = response.get("hits", {}).get("hits", [])
        documents = []

        for hit in hits:
            document = hit["_source"]
            document["_id"] = hit["_id"]
            document["_score"] = hit["_score"]
            documents.append(document)

        logger.info(f"Found {len(documents)} chunks for file_key: {file_key}")
        return documents

    except Exception as e:
        logger.error(f"Error retrieving documents for file_key {file_key}: {str(e)}")
        raise e


def test_ai_model() -> str:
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

    # Invoke the model
    response = bedrock_runtime.invoke_model(modelId=model_id, body=request_body)

    # Parse and print the response
    response_body = json.loads(response["body"].read())
    answer = response_body["content"][0]["text"]

    return response_body


def get_doc_stats(client: OpenSearch, index_name: str) -> dict:
    """
    Get document statistics for the specified index.

    Args:
        client: OpenSearch client instance
        index_name: Name of the OpenSearch index

    Returns:
        dict: Contains statistics about the documents in the index
    """
    try:
        # Get index stats
        stats = client.indices.stats(index=index_name)

        # Get document count
        count_response = client.count(index=index_name)
        total_docs = count_response["count"]

        # Get unique file_keys using aggregation
        agg_body = {
            "size": 0,
            "aggs": {
                "unique_files": {"cardinality": {"field": "file_key.keyword"}},
                "categories": {"terms": {"field": "category.keyword", "size": 10}},
                "file_types": {"terms": {"field": "file_key.keyword", "size": 20}},
            },
        }

        agg_response = client.search(index=index_name, body=agg_body)

        unique_files = agg_response["aggregations"]["unique_files"]["value"]
        categories = agg_response["aggregations"]["categories"]["buckets"]
        file_types = agg_response["aggregations"]["file_types"]["buckets"]

        # Get index size
        index_size = stats["indices"][index_name]["total"]["store"]["size_in_bytes"]

        logger.info(f"Retrieved statistics for index: {index_name}")

        return {
            "total_chunks": total_docs,
            "unique_documents": int(unique_files),
            "index_size_bytes": index_size,
            "categories": [
                {"name": cat["key"], "count": cat["doc_count"]} for cat in categories
            ],
            "files": [
                {"name": file["key"], "chunk_count": file["doc_count"]}
                for file in file_types
            ],
        }

    except Exception as e:
        logger.error(f"Error getting document stats from index {index_name}: {str(e)}")
        raise e


def get_all_docs(client: OpenSearch, index_name: str) -> dict:
    """
    Retrieve up to 100 documents from the specified index

    Args:
        client: OpenSearch client instance
        index_name: Name of the OpenSearch index

    Returns:
        dict: Contains 'documents' (list of up to 100 docs) and 'total_count' (total docs in index)
    """
    try:
        search_body = {
            "query": {
                "match_all": {}  # Get all documents
            },
            "_source": {
                "excludes": ["embedding"]  # Don't return the large embedding vector
            },
            "sort": [
                {"timestamp": {"order": "desc"}}  # Sort by timestamp, newest first
            ],
        }

        # Get up to 100 documents
        search_body["size"] = 100
        response = client.search(index=index_name, body=search_body)

        hits = response.get("hits", {})
        total_count = hits.get("total", {}).get("value", 0)
        hit_list = hits.get("hits", [])

        documents = []
        for hit in hit_list:
            document = hit["_source"]
            document["_id"] = hit["_id"]
            document["_score"] = hit["_score"]
            documents.append(document)

        logger.info(
            f"Retrieved {len(documents)} documents out of {total_count} total in index: {index_name}"
        )

        return {
            "documents": documents,
            "total_count": total_count,
            "returned_count": len(documents),
        }

    except Exception as e:
        logger.error(
            f"Error retrieving all documents from index {index_name}: {str(e)}"
        )
        raise e


def clear_all_documents(
    client: OpenSearch, index_name: str, random_string: str
) -> dict:
    """
    Delete all documents from an index while keeping the index structure

    Args:
        client: OpenSearch client instance
        index_name: Name of the OpenSearch index to clear

    Returns:
        dict: Response from the delete operation
    """
    try:
        if not random_string or random_string != "43896734":
            raise ValueError("Invalid or missing random string for confirmation")

        # Check if index exists
        if not client.indices.exists(index=index_name):
            return {"error": f"Index '{index_name}' does not exist"}

        # Delete all documents using delete_by_query
        delete_body = {
            "query": {
                "match_all": {}  # Match all documents
            }
        }

        response = client.delete_by_query(
            index=index_name,
            body=delete_body,
            refresh=True,  # Refresh immediately to make changes visible
        )

        deleted_count = response.get("deleted", 0)
        logger.info(f"Cleared {deleted_count} documents from index '{index_name}'")

        return {
            "success": True,
            "deleted_count": deleted_count,
            "took": response.get("took"),
            "message": f"Successfully cleared {deleted_count} documents from index '{index_name}'",
        }

    except Exception as e:
        logger.error(f"Error clearing documents from index '{index_name}': {str(e)}")
        raise e


# a tool to test the search function independently
def search_documents(
    client: OpenSearch, index_name: str, query: str, model_id: str, top_k: int = 5
) -> List[Dict[str, Any]]:
    """Search documents using vector similarity"""
    try:
        # Generate query embedding
        query_embedding = do_query_embedding(query, model_id=model_id)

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
        response = client.search(index=index_name, body=search_body)

        # Process results
        results = []
        for hit in response["hits"]["hits"]:
            source = hit["_source"]
            results.append(
                {
                    "_id": hit["_id"],
                    # "document_id": source.get("id", ""),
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
