# AWS S3 CSV Fetcher API

A FastAPI application that fetches CSV files from AWS S3 buckets and provides them via REST API endpoints. Built using Test-Driven Development (TDD) methodology.

## Features

- Fetch CSV files from AWS S3 buckets
- List available CSV files with optional prefix filtering  
- Pagination support (limit/offset)
- Comprehensive error handling
- Docker support
- LocalStack integration for local testing
- 82% test coverage with unit and integration tests

## Requirements

- Python 3.12+
- AWS account with S3 access (or LocalStack for local testing)
- Virtual environment (recommended)

## Installation

1. Clone the repository and navigate to the project directory

2. Create and activate a virtual environment:
```bash
python3 -m venv env
source env/bin/activate  # On Windows: env\Scripts\activate
```

3. Install dependencies:

For production:
```bash
pip install -r requirements.txt
```

For development and testing:
```bash
pip install -r requirements-dev.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your AWS credentials and S3 bucket details
```

## Configuration

Create a `.env` file with the following variables:

```env
AWS_ACCESS_KEY_ID=your_access_key_id
AWS_SECRET_ACCESS_KEY=your_secret_access_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-bucket-name
AWS_ENDPOINT_URL=  # Optional: for LocalStack or custom S3 endpoint
```

## Running the Application

### Local Development

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

### Using Docker

```bash
# Build and run with Docker Compose
docker-compose up

# Or build and run manually
docker build -t aws-csv-api .
docker run -p 8000:8000 --env-file .env aws-csv-api
```

## API Endpoints

### Health Check
- **GET** `/health` - Returns API health status
- **GET** `/` - Returns welcome message

### CSV Operations

#### Fetch CSV File
- **GET** `/api/v1/csv/fetch`
- Query Parameters:
  - `file_key` (required): S3 key/path of the CSV file
  - `limit` (optional): Limit number of rows returned
  - `offset` (optional): Number of rows to skip

Example:
```bash
curl "http://localhost:8000/api/v1/csv/fetch?file_key=data/employees.csv&limit=10&offset=0"
```

#### List CSV Files
- **GET** `/api/v1/csv/list`
- Query Parameters:
  - `prefix` (optional): Filter files by prefix

Example:
```bash
curl "http://localhost:8000/api/v1/csv/list?prefix=reports/"
```

## Testing

Run all tests with coverage:
```bash
pytest --cov=app --cov-report=term-missing
```

Run specific test suites:
```bash
# Unit tests for S3 service
pytest tests/test_s3_service.py -v

# API endpoint tests
pytest tests/test_api.py -v

# Integration tests
pytest tests/test_integration.py -v
```

## Project Structure

```
aws-plw-fastapi/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   └── services/
│       ├── __init__.py
│       └── s3_service.py    # S3 interaction service
├── tests/
│   ├── test_s3_service.py   # S3 service unit tests
│   ├── test_api.py          # API endpoint tests
│   └── test_integration.py  # Integration tests
├── requirements.txt         # Production dependencies
├── requirements-dev.txt     # Development & testing dependencies
├── pytest.ini
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Dependencies

### Production (`requirements.txt`)
- FastAPI - Web framework
- Uvicorn - ASGI server
- Boto3 - AWS SDK
- Pandas - CSV processing
- Pydantic - Data validation
- Python-dotenv - Environment management

### Development (`requirements-dev.txt`)
- All production dependencies
- Pytest - Testing framework
- Pytest-asyncio - Async test support
- Pytest-cov - Coverage reporting
- Httpx - Test client
- Moto - AWS service mocking

## Error Handling

The API provides comprehensive error handling with appropriate HTTP status codes:

- `200 OK`: Successful request
- `401 Unauthorized`: Invalid AWS credentials
- `403 Forbidden`: Access denied to S3 resource
- `404 Not Found`: File not found in S3
- `422 Unprocessable Entity`: Invalid CSV format or request parameters
- `500 Internal Server Error`: Unexpected server errors

## Local Testing with LocalStack

The project includes LocalStack configuration in `docker-compose.yml` for local S3 testing:

```bash
# Start LocalStack
docker-compose up localstack

# Configure your .env to use LocalStack
AWS_ENDPOINT_URL=http://localhost:4566

# Create test bucket and upload files using AWS CLI
aws --endpoint-url=http://localhost:4566 s3 mb s3://test-bucket
aws --endpoint-url=http://localhost:4566 s3 cp test.csv s3://test-bucket/
```

## API Documentation

FastAPI provides automatic interactive API documentation:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## License

MIT