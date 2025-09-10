import pytest
import boto3
from moto import mock_aws
from fastapi.testclient import TestClient
import pandas as pd
from io import BytesIO
import os


@pytest.fixture
def aws_credentials():
    """Mocked AWS Credentials for moto"""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


@pytest.fixture
def s3_client(aws_credentials):
    """Create mocked S3 client"""
    with mock_aws():
        yield boto3.client("s3", region_name="us-east-1")


@pytest.fixture
def s3_bucket(s3_client):
    """Create a test S3 bucket with sample CSV files"""
    bucket_name = "test-bucket"
    s3_client.create_bucket(Bucket=bucket_name)
    
    # Upload sample CSV files
    csv_data_1 = """id,name,department,salary
1,Alice Johnson,Engineering,85000
2,Bob Smith,Marketing,65000
3,Charlie Brown,Sales,70000
4,Diana Prince,Engineering,90000
5,Edward Norton,HR,60000"""
    
    csv_data_2 = """product_id,product_name,price,stock
101,Laptop,999.99,50
102,Mouse,19.99,200
103,Keyboard,49.99,150
104,Monitor,299.99,75
105,Headphones,79.99,100"""
    
    csv_data_3 = """date,temperature,humidity,location
2024-01-01,22.5,65,New York
2024-01-02,21.8,62,New York
2024-01-03,23.1,68,New York
2024-01-04,20.5,70,New York
2024-01-05,19.8,72,New York"""
    
    # Upload files to S3
    s3_client.put_object(
        Bucket=bucket_name,
        Key="employees.csv",
        Body=csv_data_1.encode()
    )
    
    s3_client.put_object(
        Bucket=bucket_name,
        Key="products/inventory.csv",
        Body=csv_data_2.encode()
    )
    
    s3_client.put_object(
        Bucket=bucket_name,
        Key="weather/data.csv",
        Body=csv_data_3.encode()
    )
    
    # Add an invalid file for testing
    s3_client.put_object(
        Bucket=bucket_name,
        Key="invalid.txt",
        Body=b"This is not a CSV file"
    )
    
    return bucket_name


@pytest.fixture
def test_client(s3_bucket, monkeypatch):
    """Create test client with mocked S3"""
    os.environ["S3_BUCKET_NAME"] = s3_bucket
    
    # Patch the S3Service creation to use moto's mocked S3
    from app.services.s3_service import S3Service
    from app import main
    
    def mock_get_s3_service():
        return S3Service(
            aws_access_key_id="testing",
            aws_secret_access_key="testing", 
            region_name="us-east-1",
            bucket_name=s3_bucket,
            endpoint_url=None  # Use default moto endpoint
        )
    
    monkeypatch.setattr(main, "get_s3_service", mock_get_s3_service)
    
    from app.main import app
    return TestClient(app)


class TestIntegration:
    """Integration tests for the complete API with mocked AWS S3"""
    
    @mock_aws
    def test_fetch_employees_csv(self, test_client, s3_bucket):
        """Test fetching employees CSV file"""
        response = test_client.get("/api/v1/csv/fetch?file_key=employees.csv")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["file_key"] == "employees.csv"
        assert data["row_count"] == 5
        assert data["column_count"] == 4
        assert len(data["data"]) == 5
        assert data["columns"] == ["id", "name", "department", "salary"]
        
        # Check first employee
        first_employee = data["data"][0]
        assert first_employee["id"] == 1
        assert first_employee["name"] == "Alice Johnson"
        assert first_employee["department"] == "Engineering"
        assert first_employee["salary"] == 85000
    
    @mock_aws
    def test_fetch_products_csv_with_prefix(self, test_client, s3_bucket):
        """Test fetching products CSV file with prefix path"""
        response = test_client.get("/api/v1/csv/fetch?file_key=products/inventory.csv")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["file_key"] == "products/inventory.csv"
        assert data["row_count"] == 5
        assert data["column_count"] == 4
        assert len(data["data"]) == 5
        
        # Check product data types
        first_product = data["data"][0]
        assert first_product["product_id"] == 101
        assert first_product["product_name"] == "Laptop"
        assert first_product["price"] == 999.99
        assert first_product["stock"] == 50
    
    @mock_aws
    def test_fetch_csv_with_pagination(self, test_client, s3_bucket):
        """Test fetching CSV with offset and limit"""
        response = test_client.get(
            "/api/v1/csv/fetch?file_key=employees.csv&offset=1&limit=2"
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["row_count"] == 5  # Total rows
        assert data["rows_returned"] == 2  # Limited rows
        assert len(data["data"]) == 2
        
        # Should get Bob and Charlie (skipping Alice)
        assert data["data"][0]["name"] == "Bob Smith"
        assert data["data"][1]["name"] == "Charlie Brown"
    
    @mock_aws
    def test_list_all_csv_files(self, test_client, s3_bucket):
        """Test listing all CSV files in bucket"""
        response = test_client.get("/api/v1/csv/list")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["count"] == 3  # Should not include invalid.txt
        assert data["prefix"] == ""
        
        file_keys = [f["key"] for f in data["files"]]
        assert "employees.csv" in file_keys
        assert "products/inventory.csv" in file_keys
        assert "weather/data.csv" in file_keys
        assert "invalid.txt" not in file_keys
    
    @mock_aws
    def test_list_csv_files_with_prefix(self, test_client, s3_bucket):
        """Test listing CSV files with prefix filter"""
        response = test_client.get("/api/v1/csv/list?prefix=products/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["count"] == 1
        assert data["prefix"] == "products/"
        assert data["files"][0]["key"] == "products/inventory.csv"
    
    @mock_aws
    def test_fetch_nonexistent_file(self, test_client, s3_bucket):
        """Test fetching a file that doesn't exist"""
        response = test_client.get("/api/v1/csv/fetch?file_key=nonexistent.csv")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    @mock_aws
    def test_fetch_weather_data_csv(self, test_client, s3_bucket):
        """Test fetching weather data CSV"""
        response = test_client.get("/api/v1/csv/fetch?file_key=weather/data.csv")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["file_key"] == "weather/data.csv"
        assert data["row_count"] == 5
        assert data["column_count"] == 4
        
        # Check data types
        first_row = data["data"][0]
        assert first_row["date"] == "2024-01-01"
        assert first_row["temperature"] == 22.5
        assert first_row["humidity"] == 65
        assert first_row["location"] == "New York"
    
    @mock_aws
    def test_api_health_check(self, test_client):
        """Test API health check endpoint"""
        response = test_client.get("/health")
        
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}
    
    @mock_aws
    def test_api_root_endpoint(self, test_client):
        """Test API root endpoint"""
        response = test_client.get("/")
        
        assert response.status_code == 200
        assert response.json() == {"message": "AWS S3 CSV Fetcher API"}
    
    @mock_aws
    def test_fetch_csv_with_only_limit(self, test_client, s3_bucket):
        """Test fetching CSV with only limit parameter"""
        response = test_client.get(
            "/api/v1/csv/fetch?file_key=products/inventory.csv&limit=3"
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["row_count"] == 5
        assert data["rows_returned"] == 3
        assert len(data["data"]) == 3
        
        # Should get first 3 products
        product_ids = [p["product_id"] for p in data["data"]]
        assert product_ids == [101, 102, 103]
    
    @mock_aws
    def test_fetch_csv_with_large_offset(self, test_client, s3_bucket):
        """Test fetching CSV with offset larger than row count"""
        response = test_client.get(
            "/api/v1/csv/fetch?file_key=employees.csv&offset=10"
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["row_count"] == 5
        assert data["rows_returned"] == 0
        assert len(data["data"]) == 0
    
    @mock_aws
    def test_list_empty_prefix(self, test_client, s3_bucket):
        """Test listing CSV files with prefix that has no matches"""
        response = test_client.get("/api/v1/csv/list?prefix=nonexistent/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["count"] == 0
        assert data["files"] == []