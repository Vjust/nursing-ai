import json
import boto3
import paramiko
import io
from botocore.exceptions import ClientError

def load_private_key(private_key_str, passphrase=None):
    private_key_str = private_key_str.strip()
    if '\\n' in private_key_str:
        private_key_str = private_key_str.replace('\\n', '\n')
    if not private_key_str.startswith('-----BEGIN'):
        raise ValueError("Private key must start with -----BEGIN")
    key_types = [('RSA', paramiko.RSAKey)]
    last_exception = None
    for key_name, key_class in key_types:
        try:
            private_key_file = io.StringIO(private_key_str)
            key = key_class.from_private_key(private_key_file, password=passphrase)
            return key
        except paramiko.PasswordRequiredException:
            if passphrase is None:
                raise Exception("Private key requires a passphrase, but none provided")
        except Exception as e:
            last_exception = e
            continue
    raise Exception(f"Unable to load private key. Last error: {str(last_exception)}")

def lambda_handler(event, context):
    secrets_client = boto3.client('secretsmanager')
    try:
        hostname_response = secrets_client.get_secret_value(SecretId="---xyz--")
        hostname_secret = json.loads(hostname_response['SecretString'])
        hostname = hostname_secret['host_name']

        privkey_response = secrets_client.get_secret_value(SecretId="---xyz--")
        privkey_secret = json.loads(privkey_response['SecretString'])
        privkey = privkey_secret['---abc---']

        username_response = secrets_client.get_secret_value(SecretId="---xyz--")
        username_secret = json.loads(username_response['SecretString'])
        username = username_secret['username']

        port = 22
        if not all([hostname, username, privkey]):
            missing_fields = []
            if not hostname: missing_fields.append("host/hostname")
            if not username: missing_fields.append("username")
            if not privkey: missing_fields.append("private_key/key")
            raise ValueError(f"Missing required fields in secrets: {', '.join(missing_fields)}")

        ssh_client = paramiko.SSHClient()
        ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = load_private_key(privkey)
        ssh_client.connect(
            hostname=hostname,
            port=port,
            username=username,
            pkey=private_key,
            timeout=30
        )

        sftp_client = ssh_client.open_sftp()
        remote_path = "/"
        files = sftp_client.listdir(remote_path)

        sftp_client.close()
        ssh_client.close()

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'SFTP connection successful',
                'files_found': len(files),
                'files': files[:10]
            })
        }

    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'ResourceNotFoundException':
            print("Secret not found. Make sure 'sftp_hostname' and 'sftp_priv_key' secrets exist")
        else:
            print(f"Error retrieving secrets: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Failed to retrieve credentials from Secrets Manager'})
        }

    except ValueError as e:
        print(f"Configuration error: {e}")
        return {
            'statusCode': 400,
            'body': json.dumps({'error': str(e)})
        }

    except paramiko.AuthenticationException as e:
        print(f"Authentication failed: {e}")
        return {
            'statusCode': 401,
            'body': json.dumps({'error': 'SFTP authentication failed'})
        }

    except paramiko.SSHException as e:
        print(f"SSH connection error: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'SFTP connection failed'})
        }

    except Exception as e:
        print(f"Unexpected error: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'An unexpected error occurred'})
        }
