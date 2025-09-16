"""
OpenSearch Upload Lambda Function
Uploads processed text chunks to OpenSearch
"""
import json
import logging
import boto3
from typing import Dict, Any, List
from opensearchpy import OpenSearch, RequestsHttpConnection
from aws_requests_auth.aws_auth import AWSRequestsAuth
from utils import (
    get_environment_variables, 
    log_to_dynamodb, 
    create_response
)

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
session = boto3.Session()
credentials = session.get_credentials()

def get_opensearch_client(opensearch_endpoint: str, region: str) -> OpenSearch:
    """Create OpenSearch client with AWS authentication"""
    try:
        # Get AWS credentials from the session
        aws_credentials = credentials.get_frozen_credentials()
        
        awsauth = AWSRequestsAuth(
            aws_access_key=aws_credentials.access_key,
            aws_secret_access_key=aws_credentials.secret_key,
            aws_host=opensearch_endpoint.replace('https://', ''),
            aws_region=region,
            aws_service='es',
            aws_token=aws_credentials.token
        )
        
        client = OpenSearch(
            hosts=[{'host': opensearch_endpoint.replace('https://', ''), 'port': 443}],
            http_auth=awsauth,
            use_ssl=True,
            verify_certs=True,
            connection_class=RequestsHttpConnection,
            timeout=60,  # Increased from 30 to 60
            max_retries=3,  # Add retry logic
            retry_on_timeout=True
        )
        
        return client
        
    except Exception as e:
        logger.error(f"Failed to create OpenSearch client: {str(e)}")
        raise

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for uploading chunks to OpenSearch
    
    Expected event structure:
    {
        "processed_files": [
            {
                "key": "document1.pdf",
                "checksum": "abc123...",
                "chunks": [
                    {
                        "chunk_id": "document1.pdf_chunk_0",
                        "text": "chunk text...",
                        "embedding": [...],
                        "entities": [...],
                        ...
                    }
                ],
                "metadata": {...}
            }
        ]
    }
    """
    try:
        env_vars = get_environment_variables()
        
        # Check if OpenSearch should be skipped
        if env_vars.get('SKIP_OPENSEARCH', '').lower() == 'true':
            logger.info("Skipping OpenSearch upload (SKIP_OPENSEARCH=true)")
            return create_response(200, {
                'status': 'skipped',
                'message': 'OpenSearch upload skipped',
                'upload_results': [],
                'summary': {
                    'total_files': len(event.get('processed_files', [])),
                    'total_chunks_uploaded': 0,
                    'index_name': 'skipped'
                }
            })
        
        processed_files = event.get('processed_files', [])
        
        logger.info(f"Starting OpenSearch upload for {len(processed_files)} files")
        
        # Create OpenSearch client
        opensearch_client = get_opensearch_client(
            env_vars['OPENSEARCH_ENDPOINT'], 
            env_vars['AWS_REGION']
        )
        
        # Use configurable index name
        index_name = env_vars.get('OPENSEARCH_INDEX_NAME', 'extracted-texts')
        create_index_if_not_exists(opensearch_client, index_name)
        
        upload_results = []
        total_chunks_uploaded = 0
        
        for file_data in processed_files:
            file_key = file_data['key']
            checksum = file_data['checksum']
            chunks = file_data.get('chunks', [])
            
            try:
                # Upload chunks for this file
                file_upload_result = upload_file_chunks(
                    opensearch_client, 
                    index_name, 
                    file_key, 
                    chunks
                )
                
                upload_results.append({
                    'file_key': file_key,
                    'checksum': checksum,
                    'chunks_uploaded': file_upload_result['successful'],
                    'chunks_failed': file_upload_result['failed'],
                    'status': 'success' if file_upload_result['failed'] == 0 else 'partial'
                })
                
                total_chunks_uploaded += file_upload_result['successful']
                
                # Log upload result
                log_to_dynamodb(
                    env_vars['DYNAMODB_TABLE_NAME'],
                    'opensearch_upload',
                    'success' if file_upload_result['failed'] == 0 else 'partial',
                    file_key,
                    checksum,
                    {
                        'chunks_uploaded': file_upload_result['successful'],
                        'chunks_failed': file_upload_result['failed'],
                        'index_name': index_name
                    }
                )
                
                logger.info(f"Uploaded {file_upload_result['successful']} chunks for {file_key}")
                
            except Exception as e:
                logger.error(f"Failed to upload chunks for {file_key}: {str(e)}")
                
                upload_results.append({
                    'file_key': file_key,
                    'checksum': checksum,
                    'chunks_uploaded': 0,
                    'chunks_failed': len(chunks),
                    'status': 'error'
                })
                
                log_to_dynamodb(
                    env_vars['DYNAMODB_TABLE_NAME'],
                    'opensearch_upload',
                    'error',
                    file_key,
                    checksum,
                    {'chunks_failed': len(chunks)},
                    str(e)
                )
        
        logger.info(f"OpenSearch upload completed: {total_chunks_uploaded} total chunks uploaded")
        
        return create_response(200, {
            'status': 'success',
            'message': f'Uploaded {total_chunks_uploaded} chunks to OpenSearch',
            'upload_results': upload_results,
            'summary': {
                'total_files': len(processed_files),
                'total_chunks_uploaded': total_chunks_uploaded,
                'index_name': index_name
            }
        })
        
    except Exception as e:
        logger.error(f"Error in OpenSearch upload handler: {str(e)}")
        return create_response(500, {
            'status': 'error',
            'message': str(e)
        })

def create_index_if_not_exists(client: OpenSearch, index_name: str) -> None:
    """Create OpenSearch index if it doesn't exist"""
    try:
        if not client.indices.exists(index=index_name):
            index_mapping = {
                "mappings": {
                    "properties": {
                        "chunk_id": {"type": "keyword"},
                        "text": {"type": "text", "analyzer": "standard"},
                        "source_file": {"type": "keyword"},
                        "source_checksum": {"type": "keyword"},
                        "chunk_index": {"type": "integer"},
                        "length": {"type": "integer"},
                        "entities": {
                            "type": "nested",
                            "properties": {
                                "text": {"type": "text"},
                                "label": {"type": "keyword"},
                                "start": {"type": "integer"},
                                "end": {"type": "integer"}
                            }
                        },
                        "noun_phrases": {"type": "text"},
                        "sentence_count": {"type": "integer"},
                        "sentences": {"type": "text"},
                        "embedding": {
                            "type": "dense_vector",
                            "dims": 384  # all-MiniLM-L6-v2 dimension
                        },
                        "source_size": {"type": "long"},
                        "content_type": {"type": "keyword"},
                        "processing_timestamp": {"type": "date"}
                    }
                },
                "settings": {
                    "number_of_shards": 1,
                    "number_of_replicas": 1,
                    "analysis": {
                        "analyzer": {
                            "custom_text_analyzer": {
                                "type": "standard",
                                "stopwords": "_english_"
                            }
                        }
                    }
                }
            }
            
            client.indices.create(index=index_name, body=index_mapping)
            logger.info(f"Created OpenSearch index: {index_name}")
        else:
            logger.info(f"OpenSearch index already exists: {index_name}")
            
    except Exception as e:
        logger.error(f"Failed to create OpenSearch index: {str(e)}")
        raise

def upload_file_chunks(
    client: OpenSearch, 
    index_name: str, 
    file_key: str, 
    chunks: List[Dict[str, Any]]
) -> Dict[str, int]:
    """Upload chunks for a single file to OpenSearch"""
    successful = 0
    failed = 0
    
    for chunk in chunks:
        try:
            # Prepare document for indexing
            doc = {
                **chunk,
                'processing_timestamp': json.dumps(dict(), default=str)
            }
            
            # Index the document
            response = client.index(
                index=index_name,
                id=chunk['chunk_id'],
                body=doc
            )
            
            if response.get('result') in ['created', 'updated']:
                successful += 1
            else:
                failed += 1
                logger.warning(f"Unexpected response for chunk {chunk['chunk_id']}: {response}")
                
        except Exception as e:
            failed += 1
            logger.error(f"Failed to upload chunk {chunk.get('chunk_id', 'unknown')}: {str(e)}")
    
    return {'successful': successful, 'failed': failed}

def search_chunks(
    client: OpenSearch, 
    index_name: str, 
    query: str, 
    size: int = 10
) -> List[Dict[str, Any]]:
    """Search for chunks in OpenSearch"""
    try:
        search_body = {
            "query": {
                "multi_match": {
                    "query": query,
                    "fields": ["text^2", "noun_phrases", "entities.text"],
                    "type": "best_fields"
                }
            },
            "size": size,
            "_source": ["chunk_id", "text", "source_file", "entities", "noun_phrases"]
        }
        
        response = client.search(index=index_name, body=search_body)
        
        return [hit['_source'] for hit in response['hits']['hits']]
        
    except Exception as e:
        logger.error(f"Failed to search chunks: {str(e)}")
        return []
