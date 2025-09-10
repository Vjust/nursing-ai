#!/usr/bin/env python3
"""
Step Functions Test Runner
A command-line tool to test Step Functions workflow execution
"""
import argparse
import json
import sys
import os
import time
from typing import Dict, Any

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from lambda_function import lambda_handler, get_execution_status

def create_mock_context():
    """Create a mock Lambda context for testing"""
    class MockContext:
        def __init__(self):
            self.aws_request_id = f'test-{int(time.time())}'
            self.function_name = 'test-function'
            self.memory_limit_in_mb = 1024
            self.remaining_time_in_millis = lambda: 300000
    
    return MockContext()

def test_step_functions_trigger(bucket: str, prefix: str = "", max_files: int = 5) -> Dict[str, Any]:
    """Test triggering Step Functions workflow"""
    print(f"🚀 Testing Step Functions trigger...")
    print(f"   Bucket: {bucket}")
    print(f"   Prefix: {prefix}")
    print(f"   Max Files: {max_files}")
    
    # Create test event
    event = {
        "bucket": bucket,
        "prefix": prefix,
        "max_files": max_files,
        "trigger_step_function": True
    }
    
    # Create mock context
    context = create_mock_context()
    
    try:
        # Trigger Step Functions
        response = lambda_handler(event, context)
        
        print(f"✅ Response Status: {response['statusCode']}")
        
        if response['statusCode'] == 200:
            body = json.loads(response['body'])
            print(f"✅ Status: {body['status']}")
            print(f"✅ Message: {body['message']}")
            
            if 'execution_arn' in body:
                execution_arn = body['execution_arn']
                print(f"✅ Execution ARN: {execution_arn}")
                return {
                    'success': True,
                    'execution_arn': execution_arn,
                    'response': body
                }
            else:
                print("❌ No execution ARN in response")
                return {'success': False, 'error': 'No execution ARN'}
        else:
            body = json.loads(response['body'])
            print(f"❌ Error: {body.get('message', 'Unknown error')}")
            return {'success': False, 'error': body.get('message', 'Unknown error')}
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return {'success': False, 'error': str(e)}

def test_direct_pipeline_execution(bucket: str, prefix: str = "", max_files: int = 5) -> Dict[str, Any]:
    """Test direct pipeline execution (without Step Functions)"""
    print(f"🔄 Testing direct pipeline execution...")
    print(f"   Bucket: {bucket}")
    print(f"   Prefix: {prefix}")
    print(f"   Max Files: {max_files}")
    
    # Create test event
    event = {
        "bucket": bucket,
        "prefix": prefix,
        "max_files": max_files,
        "trigger_step_function": False  # Run directly
    }
    
    # Create mock context
    context = create_mock_context()
    
    try:
        # Run pipeline directly
        response = lambda_handler(event, context)
        
        print(f"✅ Response Status: {response['statusCode']}")
        
        if response['statusCode'] == 200:
            body = json.loads(response['body'])
            print(f"✅ Status: {body['status']}")
            print(f"✅ Message: {body['message']}")
            
            if 'summary' in body:
                summary = body['summary']
                print(f"✅ Summary: {json.dumps(summary, indent=2)}")
            
            return {
                'success': True,
                'response': body
            }
        else:
            body = json.loads(response['body'])
            print(f"❌ Error: {body.get('message', 'Unknown error')}")
            return {'success': False, 'error': body.get('message', 'Unknown error')}
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return {'success': False, 'error': str(e)}

def monitor_execution_status(execution_arn: str, max_wait_time: int = 300) -> Dict[str, Any]:
    """Monitor Step Functions execution status"""
    print(f"👀 Monitoring execution status...")
    print(f"   Execution ARN: {execution_arn}")
    print(f"   Max Wait Time: {max_wait_time} seconds")
    
    start_time = time.time()
    
    while time.time() - start_time < max_wait_time:
        try:
            status = get_execution_status(execution_arn)
            
            print(f"📊 Status: {status['status']}")
            
            if status['status'] in ['SUCCEEDED', 'FAILED', 'TIMED_OUT', 'ABORTED']:
                print(f"🏁 Execution completed with status: {status['status']}")
                
                if status['status'] == 'SUCCEEDED':
                    print("✅ Execution succeeded!")
                    if 'output' in status and status['output']:
                        print(f"📄 Output: {json.dumps(status['output'], indent=2)}")
                else:
                    print("❌ Execution failed!")
                    if 'error' in status:
                        print(f"❌ Error: {status['error']}")
                    if 'cause' in status:
                        print(f"❌ Cause: {status['cause']}")
                
                return {
                    'success': status['status'] == 'SUCCEEDED',
                    'status': status['status'],
                    'details': status
                }
            
            # Wait before next check
            time.sleep(10)
            
        except Exception as e:
            print(f"❌ Error checking status: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    print(f"⏰ Timeout reached ({max_wait_time} seconds)")
    return {'success': False, 'error': 'Timeout'}

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Test Step Functions workflow')
    parser.add_argument('--bucket', required=True, help='S3 bucket name')
    parser.add_argument('--prefix', default='', help='S3 prefix (optional)')
    parser.add_argument('--max-files', type=int, default=5, help='Maximum files to process')
    parser.add_argument('--mode', choices=['trigger', 'direct', 'both'], default='both',
                       help='Test mode: trigger Step Functions, run directly, or both')
    parser.add_argument('--monitor', action='store_true', help='Monitor execution status')
    parser.add_argument('--monitor-timeout', type=int, default=300, help='Monitor timeout in seconds')
    
    args = parser.parse_args()
    
    print("🧪 Step Functions Test Runner")
    print("=" * 50)
    
    results = {}
    
    # Test Step Functions trigger
    if args.mode in ['trigger', 'both']:
        print("\n1️⃣ Testing Step Functions Trigger")
        print("-" * 30)
        trigger_result = test_step_functions_trigger(args.bucket, args.prefix, args.max_files)
        results['trigger'] = trigger_result
        
        # Monitor execution if requested and successful
        if args.monitor and trigger_result['success'] and 'execution_arn' in trigger_result:
            print("\n2️⃣ Monitoring Execution")
            print("-" * 30)
            monitor_result = monitor_execution_status(
                trigger_result['execution_arn'], 
                args.monitor_timeout
            )
            results['monitor'] = monitor_result
    
    # Test direct pipeline execution
    if args.mode in ['direct', 'both']:
        print("\n3️⃣ Testing Direct Pipeline Execution")
        print("-" * 30)
        direct_result = test_direct_pipeline_execution(args.bucket, args.prefix, args.max_files)
        results['direct'] = direct_result
    
    # Summary
    print("\n📋 Test Summary")
    print("=" * 50)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result['success'] else "❌ FAIL"
        print(f"{test_name.upper()}: {status}")
        if not result['success'] and 'error' in result:
            print(f"   Error: {result['error']}")
    
    # Overall result
    all_passed = all(result['success'] for result in results.values())
    if all_passed:
        print("\n🎉 All tests passed!")
        sys.exit(0)
    else:
        print("\n💥 Some tests failed!")
        sys.exit(1)

if __name__ == '__main__':
    main()
