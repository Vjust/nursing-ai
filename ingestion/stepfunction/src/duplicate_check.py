"""
Duplicate Detection Lambda Function
Checks for duplicate files using checksum validation
"""
import json
import logging
from typing import Dict, Any, List
from utils import (
    get_environment_variables, 
    check_duplicate_file, 
    log_to_dynamodb, 
    create_response
)

logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for checking duplicate files
    
    Expected event structure:
    {
        "files": [
            {
                "key": "document1.pdf",
                "checksum": "abc123...",
                "size": 1024,
                "content_type": "application/pdf"
            }
        ]
    }
    """
    try:
        env_vars = get_environment_variables()
        files = event.get('files', [])
        
        logger.info(f"Starting duplicate check for {len(files)} files")
        
        unique_files = []
        duplicate_files = []
        
        for file_data in files:
            file_key = file_data['key']
            checksum = file_data['checksum']
            
            try:
                # Check if file already exists
                is_duplicate = check_duplicate_file(env_vars['DYNAMODB_TABLE_NAME'], checksum)
                
                if is_duplicate:
                    duplicate_files.append({
                        'key': file_key,
                        'checksum': checksum,
                        'reason': 'duplicate_checksum'
                    })
                    
                    # Log duplicate detection
                    log_to_dynamodb(
                        env_vars['DYNAMODB_TABLE_NAME'],
                        'duplicate_check',
                        'duplicate_found',
                        file_key,
                        checksum,
                        {
                            'file_size': file_data.get('size', 0),
                            'content_type': file_data.get('content_type', '')
                        }
                    )
                    
                    logger.info(f"Duplicate file detected: {file_key}")
                else:
                    # Add file to unique files (without content for now)
                    unique_file = {
                        'key': file_key,
                        'checksum': checksum,
                        'size': file_data.get('size', 0),
                        'content_type': file_data.get('content_type', ''),
                        'folder': file_data.get('folder', '')
                    }
                    unique_files.append(unique_file)
                    
                    # Log unique file
                    log_to_dynamodb(
                        env_vars['DYNAMODB_TABLE_NAME'],
                        'duplicate_check',
                        'unique_file',
                        file_key,
                        checksum,
                        {
                            'file_size': file_data.get('size', 0),
                            'content_type': file_data.get('content_type', '')
                        }
                    )
                    
            except Exception as e:
                logger.error(f"Error checking duplicate for file {file_key}: {str(e)}")
                log_to_dynamodb(
                    env_vars['DYNAMODB_TABLE_NAME'],
                    'duplicate_check',
                    'error',
                    file_key,
                    checksum,
                    {},
                    str(e)
                )
                # Treat as unique to continue processing
                unique_files.append({
                    'key': file_key,
                    'checksum': checksum,
                    'size': file_data.get('size', 0),
                    'content_type': file_data.get('content_type', ''),
                    'folder': file_data.get('folder', '')
                })
        
        logger.info(f"Duplicate check completed: {len(unique_files)} unique, {len(duplicate_files)} duplicates")
        
        return create_response(200, {
            'status': 'success',
            'message': f'Found {len(unique_files)} unique files and {len(duplicate_files)} duplicates',
            'unique_files': unique_files,
            'duplicate_files': duplicate_files,
            'summary': {
                'total_files': len(files),
                'unique_count': len(unique_files),
                'duplicate_count': len(duplicate_files)
            }
        })
        
    except Exception as e:
        logger.error(f"Error in duplicate check handler: {str(e)}")
        return create_response(500, {
            'status': 'error',
            'message': str(e)
        })

def validate_file_integrity(file_data: Dict[str, Any]) -> bool:
    """
    Validate file integrity by checking if content matches checksum
    """
    try:
        from utils import calculate_file_checksum
        
        file_content = file_data.get('content')
        expected_checksum = file_data.get('checksum')
        
        if not file_content or not expected_checksum:
            return False
        
        # Calculate actual checksum
        actual_checksum = calculate_file_checksum(file_content)
        
        return actual_checksum == expected_checksum
        
    except Exception as e:
        logger.error(f"Error validating file integrity: {str(e)}")
        return False
