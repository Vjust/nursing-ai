import json
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection
from aws_requests_auth.aws_auth import AWSRequestsAuth
import logging
import urllib.parse
import numpy as np


# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)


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

def xxxxget_opensearch_client(endpoint: str, region: str) -> OpenSearch:
    """
    Create and return an OpenSearch client
    """
    credentials = boto3.Session().get_credentials().get_frozen_credentials()
    host = urllib.parse.urlparse(endpoint).hostname
    logger.info(f"Creating OpenSearch client for host: {host}")

    awsauth = AWSRequestsAuth(
        aws_access_key=credentials.access_key,
        aws_secret_access_key=credentials.secret_key,
        aws_token=credentials.token,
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
        max_retries=2,
        retry_on_timeout=True
    )

    return client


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

def xxxxopensearch_create_index(client: OpenSearch, index_name: str):
    """
    Create an OpenSearch index with the given mapping
    """



    index_mapping = {
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 1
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
                        "type": "dense_vector",
                        "dims": 1536  # Set this to the dimension of your embeddings
                    }
                }
            }
        }

    if not client.indices.exists(index=index_name):
        response = client.indices.create(
            index=index_name,
            body=index_mapping
        )
        logger.info(f"Index created: {response}")
        return response
    else:
        logger.info(f"Index {index_name} already exists")
        return None


def lambda_handler(event, context):
        # Initialize client
    OPENSEARCH_ENDPOINT = "https://vpc-nursing-ai-dev-r4kuoie2ndedvnghm4hjoneppu.us-east-1.es.amazonaws.com"
    REGION = "us-east-1"  # Replace with your region
    INDEX_NAME = "nursing-ai-index"

    client = get_opensearch_client(OPENSEARCH_ENDPOINT, REGION)
    try:
        # Create index
        index_name = "vector-documents"
        opensearch_create_index(client, index_name)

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

def xxxlambda_handler(event, context):
    """
    Lambda function to create an OpenSearch index and insert documents
    """

    # Configuration - replace with your actual values
    OPENSEARCH_ENDPOINT = "https://vpc-nursing-ai-dev-r4kuoie2ndedvnghm4hjoneppu.us-east-1.es.amazonaws.com"
    REGION = "us-east-1"  # Replace with your region
    INDEX_NAME = "nursing-ai-index"

    try:
        # # Set up AWS authentication
        # credentials = boto3.Session().get_credentials()
        # awsauth = AWSRequestsAuth(credentials, REGION, 'es')

        # # Create OpenSearch client
        client = get_opensearch_client(OPENSEARCH_ENDPOINT, REGION)


        # Test connection
        info = client.info()
        logger.info(f"Connected to OpenSearch cluster: {info}")

        # Create index if it doesn't exist
        if not client.indices.exists(index=INDEX_NAME):
            opensearch_create_index(client, INDEX_NAME)
            logger.info(f"Index created: {response}")
        else:
            logger.info(f"Index {INDEX_NAME} already exists")

        document = {
            "id": "doc-1",
            "title": "Sample Document",
            "content": "This is a sample document for vector search",
            "category": "example",
            "timestamp": "2024-01-01T00:00:00Z",
            "metadata": {"source": "lambda"},
            "embedding": [0.1] * 1536  # Your actual OpenAI embedding here
        }

        # Sample documents to insert
        sample_documents = [
            {
                "id": "doc1",
                "title": "Introduction to OpenSearch",
                "content": "OpenSearch is a distributed search and analytics engine based on Apache Lucene.",
                "category": "documentation",
                "timestamp": "2024-01-15T10:00:00Z",
                "metadata": {
                    "author": "AWS Team",
                    "version": "1.0"
                },
                "embedding": np.random.rand(1536).tolist()  # Example random embedding
            },
            {
                "id": "doc2",
                "title": "Lambda Functions with OpenSearch",
                "content": "This document explains how to integrate AWS Lambda with OpenSearch clusters.",
                "category": "tutorial",
                "timestamp": "2024-01-16T14:30:00Z",
                "metadata": {
                    "author": "Developer",
                    "version": "1.1"
                },
                "embedding": np.random.rand(1536).tolist()  # Example random embedding
            },
            {
                "id": "doc3",
                "title": "VPC Configuration",
                "content": "Setting up OpenSearch within a VPC requires proper security group and subnet configuration.",
                "category": "configuration",
                "timestamp": "2024-01-17T09:15:00Z",
                "metadata": {
                    "author": "DevOps Team",
                    "version": "2.0"
                },
                "embedding": np.random.rand(1536).tolist()  # Example random embedding
            }
        ]

        # Insert documents
        inserted_docs = []
        for doc in sample_documents:
            try:
                response = client.index(
                    index=INDEX_NAME,
                    id=doc["id"],
                    body=doc
                )
                inserted_docs.append({
                    "id": doc["id"],
                    "result": response["result"]
                })
                logger.info(f"Document inserted: {doc['id']} - {response['result']}")
            except Exception as e:
                logger.error(f"Error inserting document {doc['id']}: {str(e)}")
                inserted_docs.append({
                    "id": doc["id"],
                    "error": str(e)
                })

        # Optional: Refresh the index to make documents immediately searchable
        client.indices.refresh(index=INDEX_NAME)

        # Perform a simple search to verify documents were inserted
        search_query = {
            "query": {
                "match_all": {}
            },
            "size": 10
        }

        search_response = client.search(
            index=INDEX_NAME,
            body=search_query
        )

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'OpenSearch operations completed successfully',
                'index_name': INDEX_NAME,
                'documents_inserted': inserted_docs,
                'search_results': {
                    'total_hits': search_response['hits']['total']['value'],
                    'documents': [hit['_source'] for hit in search_response['hits']['hits']]
                }
            }, indent=2)
        }

    except Exception as e:
        logger.error(f"Error in lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e),
                'message': 'Failed to perform OpenSearch operations'
            })
        }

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
