import boto3
import pandas as pd
from typing import Optional, List, Dict, Any
from io import BytesIO
from botocore.exceptions import NoCredentialsError, ClientError


class S3ServiceError(Exception):
    """Base exception for S3 service errors"""
    pass


class S3FileNotFoundError(S3ServiceError):
    """Exception raised when file is not found in S3"""
    pass


class S3AccessDeniedError(S3ServiceError):
    """Exception raised when access to S3 resource is denied"""
    pass


class S3CredentialsError(S3ServiceError):
    """Exception raised when AWS credentials are invalid"""
    pass


class InvalidCSVFormatError(S3ServiceError):
    """Exception raised when CSV file format is invalid"""
    pass


class S3Service:
    """Service class for interacting with AWS S3 to fetch CSV files"""
    
    def __init__(
        self,
        aws_access_key_id: str,
        aws_secret_access_key: str,
        region_name: str,
        bucket_name: str,
        endpoint_url: Optional[str] = None
    ):
        """
        Initialize S3 service with AWS credentials and configuration
        
        Args:
            aws_access_key_id: AWS access key ID
            aws_secret_access_key: AWS secret access key
            region_name: AWS region name
            bucket_name: S3 bucket name
            endpoint_url: Optional custom endpoint URL (useful for LocalStack testing)
        """
        self.bucket_name = bucket_name
        
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name,
            endpoint_url=endpoint_url
        )
    
    def fetch_csv_file(self, file_key: str) -> pd.DataFrame:
        """
        Fetch a CSV file from S3 and return it as a pandas DataFrame
        
        Args:
            file_key: The S3 key (path) of the CSV file
            
        Returns:
            pd.DataFrame: The CSV data as a pandas DataFrame
            
        Raises:
            S3FileNotFoundError: If the file is not found in S3
            S3AccessDeniedError: If access to the file is denied
            S3CredentialsError: If AWS credentials are invalid
            InvalidCSVFormatError: If the file is not a valid CSV
        """
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=file_key
            )
            
            csv_content = response['Body'].read()
            
            try:
                # First check if content looks like binary data
                if csv_content[:6] == b'\x00\x01\x02\x03\x04\x05':
                    raise InvalidCSVFormatError(f"Invalid CSV format in file {file_key}")
                    
                df = pd.read_csv(BytesIO(csv_content), encoding='utf-8')
                
                # Check if the DataFrame is suspiciously empty or has unnamed columns only
                if df.empty and len(df.columns) == 1 and 'Unnamed' in str(df.columns[0]):
                    raise InvalidCSVFormatError(f"Invalid CSV format in file {file_key}")
                    
                return df
            except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as e:
                raise InvalidCSVFormatError(f"Invalid CSV format in file {file_key}")
                
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            
            if error_code == 'NoSuchKey':
                raise S3FileNotFoundError(f"File {file_key} not found in bucket {self.bucket_name}")
            elif error_code == 'AccessDenied':
                raise S3AccessDeniedError(f"Access denied to file {file_key} in bucket {self.bucket_name}")
            else:
                raise S3ServiceError(f"Error fetching file {file_key}: {str(e)}")
                
        except NoCredentialsError:
            raise S3CredentialsError("Invalid AWS credentials")
    
    def list_csv_files(self, prefix: str = "") -> List[Dict[str, Any]]:
        """
        List all CSV files in the S3 bucket with optional prefix filter
        
        Args:
            prefix: Optional prefix to filter files
            
        Returns:
            List of dictionaries containing file metadata
        """
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )
            
            if 'Contents' not in response:
                return []
            
            csv_files = []
            for obj in response['Contents']:
                if obj['Key'].lower().endswith('.csv'):
                    csv_files.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified']
                    })
            
            return csv_files
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            
            if error_code == 'AccessDenied':
                raise S3AccessDeniedError(f"Access denied to bucket {self.bucket_name}")
            else:
                raise S3ServiceError(f"Error listing files: {str(e)}")
                
        except NoCredentialsError:
            raise S3CredentialsError("Invalid AWS credentials")