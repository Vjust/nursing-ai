import json
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection
from aws_requests_auth.aws_auth import AWSRequestsAuth
import logging
import urllib.parse
import os

#
# {
#   "create_index": true,
#   "index_name": "custom-index-name"  // optional, defaults to opensearch_index_name
# }


# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

opensearch_endpoint = os.environ['OPENSEARCH_DOMAIN_ENDPOINT']
aws_region = os.environ['AWS_REGION']
env_opensearch_index_name = os.environ['OPENSEARCH_INDEX_NAME']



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
            return {
                'statusCode': 200,
                'body': response
            }

        # Check if create_index parameter is present
        #  {
        #   "query_doc_id": document_id,
        # }
        if event.get("query_doc_id"):
            doc_id = event.get("query_doc_id")
            index_name = env_opensearch_index_name
            response = get_document_by_id(client, index_name, doc_id)
            return {
                'statusCode': 200,
                'body': response
            }
        if event.get("query_all_docs"):
            index_name = env_opensearch_index_name
            response = get_all_docs(client, index_name)
            return {
                'statusCode': 200,
                'body': response
            }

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
            "embedding": [0.1] * 1536  # Your actual OpenAI embedding here
        }

        # Index document
        index_response = index_document_with_vector(client, index_name, document)

        # Perform vector search
        search_results = vector_search(client, index_name, [0.1] * 1536, size=5)

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Vector search setup completed',
                'indexed_document': index_response['_id'],
                'search_results_count': len(search_results['hits']['hits'])
            })
        }

    except Exception as e:
        logger.error(f"Lambda execution failed: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }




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
            aws_service='es'
        )

        client = OpenSearch(
            hosts=[{'host': host, 'port': 443}],
            http_auth=awsauth,
            use_ssl=True,
            verify_certs=True,
            connection_class=RequestsHttpConnection,
            timeout=30,
            max_retries=3,
            retry_on_timeout=True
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
            "index.knn.algo_param.ef_search": 100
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
                        "parameters": {
                            "ef_construction": 256,
                            "m": 16
                        }
                    }
                }
            }
        }
    }

    try:
        if not client.indices.exists(index=index_name):
            response = client.indices.create(
                index=index_name,
                body=index_mapping
            )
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
            "_source": doc
        }
        actions.append(action)

    try:
        response = bulk(client, actions)
        return response
    except Exception as e:
        logger.error(f"Bulk insert error: {str(e)}")
        raise

def delete_index(client, index_name):
    """
    Delete an index (use with caution)
    """
    try:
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
            id=document.get('id'),  # Use document ID if provided
            refresh=True  # Make document immediately searchable
        )
        logger.info(f"Document indexed successfully: {response['_id']}")
        return response
    except Exception as e:
        logger.error(f"Error indexing document: {str(e)}")
        raise e

def vector_search(client: OpenSearch, index_name: str, query_vector: list, size: int = 10):
    """
    Perform k-NN vector search
    """
    search_body = {
        "size": size,
        "query": {
            "knn": {
                "embedding": {
                    "vector": query_vector,
                    "k": size
                }
            }
        },
        "_source": {
            "excludes": ["embedding"]  # Don't return the large embedding vector
        }
    }

    try:
        response = client.search(
            index=index_name,
            body=search_body
        )
        logger.info(f"Vector search completed. Found {len(response['hits']['hits'])} results")
        return response
    except Exception as e:
        logger.error(f"Error performing vector search: {str(e)}")
        raise e

def hybrid_search(client: OpenSearch, index_name: str, query_text: str, query_vector: list, size: int = 10):
    """
    Perform hybrid search (text + vector)
    """
    search_body = {
        "size": size,
        "query": {
            "bool": {
                "should": [
                    {
                        "multi_match": {
                            "query": query_text,
                            "fields": ["title^2", "content"],
                            "type": "best_fields"
                        }
                    },
                    {
                        "knn": {
                            "embedding": {
                                "vector": query_vector,
                                "k": size
                            }
                        }
                    }
                ],
                "minimum_should_match": 1
            }
        },
        "_source": ["id", "title", "content", "category", "timestamp"]
    }

    try:
        response = client.search(
            index=index_name,
            body=search_body
        )
        logger.info(f"Hybrid search completed. Found {len(response['hits']['hits'])} results")
        return response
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
            "query": {
                "term": {
                    "_id": document_id
                }
            },
            "_source": {
                "excludes": ["embedding"]  # Don't return the large embedding vector
            }
        }

        logger.info(f"Searching for document with doc_id: {document_id} in index: {index_name}")
        response = client.search(
            index=index_name,
            body=search_body
        )

        hits = response.get('hits', {}).get('hits', [])

        if hits:
            # Return the first match (should be unique)
            document = hits[0]['_source']
            document['_id'] = hits[0]['_id']  # Include OpenSearch document ID
            document['_score'] = hits[0]['_score']
            logger.info(f"Document found with doc_id: {document_id}")
            return document
        else:
            logger.info(f"No document found with doc_id: {document_id}")
            return {}

    except Exception as e:
        logger.error(f"Error retrieving document with doc_id {document_id}: {str(e)}")
        raise e

def get_document_by_opensearch_id(client: OpenSearch, index_name: str, opensearch_doc_id: str) -> dict:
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
            _source_excludes=["embedding"]  # Don't return the large embedding vector
        )

        if response.get('found'):
            document = response['_source']
            document['_id'] = response['_id']
            logger.info(f"Document found with OpenSearch _id: {opensearch_doc_id}")
            return document
        else:
            logger.info(f"No document found with OpenSearch _id: {opensearch_doc_id}")
            return {}

    except Exception as e:
        logger.error(f"Error retrieving document with _id {opensearch_doc_id}: {str(e)}")
        return {}

def get_documents_by_file_key(client: OpenSearch, index_name: str, file_key: str) -> list:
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
            "query": {
                "term": {
                    "file_key": file_key
                }
            },
            "_source": {
                "excludes": ["embedding"]  # Don't return the large embedding vector
            },
            "sort": [
                {"chunk_id": {"order": "asc"}}  # Sort by chunk_id if available
            ]
        }

        response = client.search(
            index=index_name,
            body=search_body,
            size=1000  # Adjust based on expected number of chunks per file
        )

        hits = response.get('hits', {}).get('hits', [])
        documents = []

        for hit in hits:
            document = hit['_source']
            document['_id'] = hit['_id']
            document['_score'] = hit['_score']
            documents.append(document)

        logger.info(f"Found {len(documents)} chunks for file_key: {file_key}")
        return documents

    except Exception as e:
        logger.error(f"Error retrieving documents for file_key {file_key}: {str(e)}")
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
            ]
        }

        # Get up to 100 documents
        search_body["size"] = 100
        response = client.search(
            index=index_name,
            body=search_body
        )

        hits = response.get('hits', {})
        total_count = hits.get('total', {}).get('value', 0)
        hit_list = hits.get('hits', [])

        documents = []
        for hit in hit_list:
            document = hit['_source']
            document['_id'] = hit['_id']
            document['_score'] = hit['_score']
            documents.append(document)

        logger.info(f"Retrieved {len(documents)} documents out of {total_count} total in index: {index_name}")

        return {
            "documents": documents,
            "total_count": total_count,
            "returned_count": len(documents)
        }

    except Exception as e:
        logger.error(f"Error retrieving all documents from index {index_name}: {str(e)}")
        raise e
