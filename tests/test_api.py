import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import json


class TestCSVEndpoint:
    """Test suite for CSV fetch API endpoint following TDD principles"""
    
    def test_app_initialization(self):
        """Test that FastAPI app can be initialized"""
        from app.main import app
        from fastapi.testclient import TestClient
        
        client = TestClient(app)
        assert client is not None
    
    def test_root_endpoint(self):
        """Test root endpoint returns welcome message"""
        from app.main import app
        from fastapi.testclient import TestClient
        
        client = TestClient(app)
        response = client.get("/")
        
        assert response.status_code == 200
        assert response.json() == {"message": "AWS S3 CSV Fetcher API"}
    
    def test_health_check_endpoint(self):
        """Test health check endpoint"""
        from app.main import app
        from fastapi.testclient import TestClient
        
        client = TestClient(app)
        response = client.get("/health")
        
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}
    
    @patch('app.main.S3Service')
    def test_fetch_csv_endpoint_success(self, mock_s3_service_class):
        """Test successful CSV fetch from S3"""
        from app.main import app
        from fastapi.testclient import TestClient
        
        # Mock S3 service
        mock_s3_service = Mock()
        mock_s3_service_class.return_value = mock_s3_service
        
        # Create test DataFrame
        test_df = pd.DataFrame({
            'id': [1, 2, 3],
            'name': ['Alice', 'Bob', 'Charlie'],
            'value': [100, 200, 300]
        })
        mock_s3_service.fetch_csv_file.return_value = test_df
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/fetch?file_key=test.csv")
        
        assert response.status_code == 200
        data = response.json()
        assert data['file_key'] == 'test.csv'
        assert data['row_count'] == 3
        assert data['column_count'] == 3
        assert len(data['data']) == 3
        assert data['data'][0] == {'id': 1, 'name': 'Alice', 'value': 100}
    
    @patch('app.main.S3Service')
    def test_fetch_csv_endpoint_file_not_found(self, mock_s3_service_class):
        """Test CSV fetch when file not found"""
        from app.main import app
        from app.services.s3_service import S3FileNotFoundError
        from fastapi.testclient import TestClient
        
        # Mock S3 service to raise FileNotFoundError
        mock_s3_service = Mock()
        mock_s3_service_class.return_value = mock_s3_service
        mock_s3_service.fetch_csv_file.side_effect = S3FileNotFoundError("File not found")
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/fetch?file_key=nonexistent.csv")
        
        assert response.status_code == 404
        assert "not found" in response.json()['detail'].lower()
    
    @patch('app.main.S3Service')
    def test_fetch_csv_endpoint_access_denied(self, mock_s3_service_class):
        """Test CSV fetch when access is denied"""
        from app.main import app
        from app.services.s3_service import S3AccessDeniedError
        from fastapi.testclient import TestClient
        
        # Mock S3 service to raise AccessDeniedError
        mock_s3_service = Mock()
        mock_s3_service_class.return_value = mock_s3_service
        mock_s3_service.fetch_csv_file.side_effect = S3AccessDeniedError("Access denied")
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/fetch?file_key=protected.csv")
        
        assert response.status_code == 403
        assert "access denied" in response.json()['detail'].lower()
    
    @patch('app.main.S3Service')
    def test_fetch_csv_endpoint_invalid_credentials(self, mock_s3_service_class):
        """Test CSV fetch with invalid credentials"""
        from app.main import app
        from app.services.s3_service import S3CredentialsError
        from fastapi.testclient import TestClient
        
        # Mock S3 service to raise CredentialsError
        mock_s3_service = Mock()
        mock_s3_service_class.return_value = mock_s3_service
        mock_s3_service.fetch_csv_file.side_effect = S3CredentialsError("Invalid credentials")
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/fetch?file_key=test.csv")
        
        assert response.status_code == 401
        assert "credentials" in response.json()['detail'].lower()
    
    @patch('app.main.S3Service')
    def test_fetch_csv_endpoint_invalid_format(self, mock_s3_service_class):
        """Test CSV fetch with invalid CSV format"""
        from app.main import app
        from app.services.s3_service import InvalidCSVFormatError
        from fastapi.testclient import TestClient
        
        # Mock S3 service to raise InvalidCSVFormatError
        mock_s3_service = Mock()
        mock_s3_service_class.return_value = mock_s3_service
        mock_s3_service.fetch_csv_file.side_effect = InvalidCSVFormatError("Invalid CSV format")
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/fetch?file_key=invalid.csv")
        
        assert response.status_code == 422
        assert "invalid" in response.json()['detail'].lower()
    
    def test_fetch_csv_endpoint_missing_file_key(self):
        """Test CSV fetch without file_key parameter"""
        from app.main import app
        from fastapi.testclient import TestClient
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/fetch")
        
        assert response.status_code == 422
        assert "field required" in str(response.json()).lower()
    
    @patch('app.main.S3Service')
    def test_list_csv_files_endpoint(self, mock_s3_service_class):
        """Test listing CSV files from S3 bucket"""
        from app.main import app
        from fastapi.testclient import TestClient
        
        # Mock S3 service
        mock_s3_service = Mock()
        mock_s3_service_class.return_value = mock_s3_service
        mock_s3_service.list_csv_files.return_value = [
            {'key': 'data/file1.csv', 'size': 1024, 'last_modified': '2024-01-01T00:00:00'},
            {'key': 'data/file2.csv', 'size': 2048, 'last_modified': '2024-01-02T00:00:00'}
        ]
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/list")
        
        assert response.status_code == 200
        data = response.json()
        assert data['count'] == 2
        assert len(data['files']) == 2
        assert data['files'][0]['key'] == 'data/file1.csv'
    
    @patch('app.main.S3Service')
    def test_list_csv_files_with_prefix(self, mock_s3_service_class):
        """Test listing CSV files with prefix filter"""
        from app.main import app
        from fastapi.testclient import TestClient
        
        # Mock S3 service
        mock_s3_service = Mock()
        mock_s3_service_class.return_value = mock_s3_service
        mock_s3_service.list_csv_files.return_value = [
            {'key': 'reports/2024/file1.csv', 'size': 1024, 'last_modified': '2024-01-01T00:00:00'}
        ]
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/list?prefix=reports/2024/")
        
        assert response.status_code == 200
        data = response.json()
        assert data['count'] == 1
        mock_s3_service.list_csv_files.assert_called_with(prefix="reports/2024/")
    
    @patch('app.main.S3Service')
    def test_fetch_csv_with_limit(self, mock_s3_service_class):
        """Test fetching CSV with row limit"""
        from app.main import app
        from fastapi.testclient import TestClient
        
        # Mock S3 service
        mock_s3_service = Mock()
        mock_s3_service_class.return_value = mock_s3_service
        
        # Create test DataFrame with many rows
        test_df = pd.DataFrame({
            'id': range(1, 101),
            'value': range(100, 200)
        })
        mock_s3_service.fetch_csv_file.return_value = test_df
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/fetch?file_key=large.csv&limit=10")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data['data']) == 10
        assert data['row_count'] == 100  # Total rows
        assert data['rows_returned'] == 10  # Limited rows
    
    @patch('app.main.S3Service')
    def test_fetch_csv_with_offset(self, mock_s3_service_class):
        """Test fetching CSV with offset"""
        from app.main import app
        from fastapi.testclient import TestClient
        
        # Mock S3 service
        mock_s3_service = Mock()
        mock_s3_service_class.return_value = mock_s3_service
        
        # Create test DataFrame
        test_df = pd.DataFrame({
            'id': range(1, 21),
            'value': range(100, 120)
        })
        mock_s3_service.fetch_csv_file.return_value = test_df
        
        client = TestClient(app)
        response = client.get("/api/v1/csv/fetch?file_key=test.csv&offset=10&limit=5")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data['data']) == 5
        assert data['data'][0]['id'] == 11  # First row after offset