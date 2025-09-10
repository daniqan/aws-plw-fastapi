from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any, List
import pandas as pd
from datetime import datetime

from app.config import settings
from app.services.s3_service import (
    S3Service,
    S3FileNotFoundError,
    S3AccessDeniedError,
    S3CredentialsError,
    InvalidCSVFormatError,
    S3ServiceError
)


app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description=settings.api_description
)


def get_s3_service() -> S3Service:
    """Factory function to create S3Service instance"""
    return S3Service(
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        region_name=settings.aws_region,
        bucket_name=settings.s3_bucket_name,
        endpoint_url=settings.aws_endpoint_url
    )


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint with welcome message"""
    return {"message": "AWS S3 CSV Fetcher API"}


@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint"""
    return {"status": "healthy"}


@app.get("/api/v1/csv/fetch")
async def fetch_csv(
    file_key: str = Query(..., description="S3 key (path) of the CSV file"),
    limit: Optional[int] = Query(None, ge=1, description="Limit number of rows returned"),
    offset: Optional[int] = Query(0, ge=0, description="Number of rows to skip")
) -> Dict[str, Any]:
    """
    Fetch a CSV file from S3 and return its contents as JSON
    
    Args:
        file_key: The S3 key (path) of the CSV file
        limit: Optional limit on number of rows to return
        offset: Optional number of rows to skip from the beginning
    
    Returns:
        JSON response containing the CSV data and metadata
    
    Raises:
        HTTPException: Various HTTP errors based on S3 service exceptions
    """
    try:
        s3_service = get_s3_service()
        df = s3_service.fetch_csv_file(file_key)
        
        # Store original row count
        total_rows = len(df)
        total_columns = len(df.columns)
        
        # Apply offset and limit
        if offset > 0:
            df = df.iloc[offset:]
        
        rows_returned = len(df)
        
        if limit is not None and limit < len(df):
            df = df.iloc[:limit]
            rows_returned = limit
        
        # Convert DataFrame to list of dictionaries
        data = df.to_dict(orient='records')
        
        # Handle datetime serialization
        for record in data:
            for key, value in record.items():
                if isinstance(value, (pd.Timestamp, datetime)):
                    record[key] = value.isoformat()
                elif pd.isna(value):
                    record[key] = None
        
        response = {
            "file_key": file_key,
            "row_count": total_rows,
            "column_count": total_columns,
            "rows_returned": rows_returned,
            "columns": df.columns.tolist(),
            "data": data
        }
        
        return response
        
    except S3FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except S3AccessDeniedError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except S3CredentialsError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except InvalidCSVFormatError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except S3ServiceError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/api/v1/csv/list")
async def list_csv_files(
    prefix: Optional[str] = Query("", description="Prefix to filter files")
) -> Dict[str, Any]:
    """
    List all CSV files in the S3 bucket
    
    Args:
        prefix: Optional prefix to filter files
    
    Returns:
        JSON response containing list of CSV files with metadata
    
    Raises:
        HTTPException: Various HTTP errors based on S3 service exceptions
    """
    try:
        s3_service = get_s3_service()
        files = s3_service.list_csv_files(prefix=prefix)
        
        # Convert datetime objects to strings for JSON serialization
        for file in files:
            if isinstance(file.get('last_modified'), datetime):
                file['last_modified'] = file['last_modified'].isoformat()
        
        return {
            "count": len(files),
            "prefix": prefix,
            "files": files
        }
        
    except S3AccessDeniedError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except S3CredentialsError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except S3ServiceError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload
    )