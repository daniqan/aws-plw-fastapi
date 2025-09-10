import pytest
from unittest.mock import Mock, patch, MagicMock
from botocore.exceptions import NoCredentialsError, ClientError
import pandas as pd
from io import BytesIO


class TestS3Service:
    """Test suite for S3Service class following TDD principles"""
    
    def test_s3_service_initialization(self):
        """Test that S3Service can be initialized with required configuration"""
        from app.services.s3_service import S3Service
        
        service = S3Service(
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1",
            bucket_name="test-bucket"
        )
        
        assert service.bucket_name == "test-bucket"
        assert service.s3_client is not None
    
    def test_s3_service_initialization_with_endpoint_url(self):
        """Test S3Service initialization with custom endpoint URL"""
        from app.services.s3_service import S3Service
        
        service = S3Service(
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1",
            bucket_name="test-bucket",
            endpoint_url="http://localhost:4566"
        )
        
        assert service.bucket_name == "test-bucket"
        assert service.s3_client is not None
    
    @patch('app.services.s3_service.boto3.client')
    def test_fetch_csv_file_success(self, mock_boto_client):
        """Test successful CSV file fetch from S3"""
        from app.services.s3_service import S3Service
        
        csv_content = b"id,name,value\n1,test1,100\n2,test2,200"
        
        mock_s3_client = Mock()
        mock_boto_client.return_value = mock_s3_client
        mock_s3_client.get_object.return_value = {
            'Body': BytesIO(csv_content)
        }
        
        service = S3Service(
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1",
            bucket_name="test-bucket"
        )
        
        df = service.fetch_csv_file("test.csv")
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert list(df.columns) == ["id", "name", "value"]
        mock_s3_client.get_object.assert_called_once_with(
            Bucket="test-bucket",
            Key="test.csv"
        )
    
    @patch('app.services.s3_service.boto3.client')
    def test_fetch_csv_file_not_found(self, mock_boto_client):
        """Test handling of file not found error"""
        from app.services.s3_service import S3Service
        from app.services.s3_service import S3FileNotFoundError
        
        mock_s3_client = Mock()
        mock_boto_client.return_value = mock_s3_client
        
        error_response = {'Error': {'Code': 'NoSuchKey'}}
        mock_s3_client.get_object.side_effect = ClientError(error_response, 'GetObject')
        
        service = S3Service(
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1",
            bucket_name="test-bucket"
        )
        
        with pytest.raises(S3FileNotFoundError) as exc_info:
            service.fetch_csv_file("nonexistent.csv")
        
        assert "File nonexistent.csv not found" in str(exc_info.value)
    
    @patch('app.services.s3_service.boto3.client')
    def test_fetch_csv_file_access_denied(self, mock_boto_client):
        """Test handling of access denied error"""
        from app.services.s3_service import S3Service
        from app.services.s3_service import S3AccessDeniedError
        
        mock_s3_client = Mock()
        mock_boto_client.return_value = mock_s3_client
        
        error_response = {'Error': {'Code': 'AccessDenied'}}
        mock_s3_client.get_object.side_effect = ClientError(error_response, 'GetObject')
        
        service = S3Service(
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1",
            bucket_name="test-bucket"
        )
        
        with pytest.raises(S3AccessDeniedError) as exc_info:
            service.fetch_csv_file("protected.csv")
        
        assert "Access denied" in str(exc_info.value)
    
    @patch('app.services.s3_service.boto3.client')
    def test_fetch_csv_file_invalid_credentials(self, mock_boto_client):
        """Test handling of invalid credentials error"""
        from app.services.s3_service import S3Service
        from app.services.s3_service import S3CredentialsError
        
        mock_s3_client = Mock()
        mock_boto_client.return_value = mock_s3_client
        mock_s3_client.get_object.side_effect = NoCredentialsError()
        
        service = S3Service(
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1",
            bucket_name="test-bucket"
        )
        
        with pytest.raises(S3CredentialsError) as exc_info:
            service.fetch_csv_file("test.csv")
        
        assert "Invalid AWS credentials" in str(exc_info.value)
    
    @patch('app.services.s3_service.boto3.client')
    def test_fetch_csv_file_invalid_csv_format(self, mock_boto_client):
        """Test handling of invalid CSV format"""
        from app.services.s3_service import S3Service
        from app.services.s3_service import InvalidCSVFormatError
        
        invalid_content = b"\x00\x01\x02\x03\x04\x05"
        
        mock_s3_client = Mock()
        mock_boto_client.return_value = mock_s3_client
        mock_s3_client.get_object.return_value = {
            'Body': BytesIO(invalid_content)
        }
        
        service = S3Service(
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1",
            bucket_name="test-bucket"
        )
        
        with pytest.raises(InvalidCSVFormatError) as exc_info:
            service.fetch_csv_file("invalid.csv")
        
        assert "Invalid CSV format" in str(exc_info.value)
    
    @patch('app.services.s3_service.boto3.client')
    def test_list_csv_files(self, mock_boto_client):
        """Test listing CSV files in bucket"""
        from app.services.s3_service import S3Service
        
        mock_s3_client = Mock()
        mock_boto_client.return_value = mock_s3_client
        mock_s3_client.list_objects_v2.return_value = {
            'Contents': [
                {'Key': 'data/file1.csv', 'Size': 1024, 'LastModified': '2024-01-01'},
                {'Key': 'data/file2.csv', 'Size': 2048, 'LastModified': '2024-01-02'},
                {'Key': 'data/file3.txt', 'Size': 512, 'LastModified': '2024-01-03'},
            ]
        }
        
        service = S3Service(
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1",
            bucket_name="test-bucket"
        )
        
        csv_files = service.list_csv_files(prefix="data/")
        
        assert len(csv_files) == 2
        assert csv_files[0]['key'] == 'data/file1.csv'
        assert csv_files[1]['key'] == 'data/file2.csv'
        mock_s3_client.list_objects_v2.assert_called_once_with(
            Bucket="test-bucket",
            Prefix="data/"
        )
    
    @patch('app.services.s3_service.boto3.client')
    def test_list_csv_files_empty_bucket(self, mock_boto_client):
        """Test listing CSV files in empty bucket"""
        from app.services.s3_service import S3Service
        
        mock_s3_client = Mock()
        mock_boto_client.return_value = mock_s3_client
        mock_s3_client.list_objects_v2.return_value = {}
        
        service = S3Service(
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1",
            bucket_name="test-bucket"
        )
        
        csv_files = service.list_csv_files()
        
        assert csv_files == []
        mock_s3_client.list_objects_v2.assert_called_once_with(
            Bucket="test-bucket",
            Prefix=""
        )