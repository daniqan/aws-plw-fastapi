from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application configuration settings"""
    
    # AWS Configuration
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str = "us-east-1"
    s3_bucket_name: str
    aws_endpoint_url: Optional[str] = None
    
    # API Configuration
    api_title: str = "AWS S3 CSV Fetcher API"
    api_version: str = "1.0.0"
    api_description: str = "API for fetching CSV files from AWS S3 bucket"
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": False
    }


settings = Settings()