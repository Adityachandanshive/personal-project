"""
Core Configuration Settings for U-CRO
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "U-CRO"
    DEBUG: bool = False
    VERSION: str = "1.0.0"
    
    # API
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8  # 8 days
    
    # Security
    ALLOWED_HOSTS: List[str] = ["*"]
    ENCRYPTION_KEY: Optional[str] = None
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/ucro"
    REDIS_URL: str = "redis://localhost:6379"
    
    # Cloud Providers
    # AWS
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"
    
    # GCP
    GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = None
    GCP_PROJECT_ID: Optional[str] = None
    
    # Azure
    AZURE_TENANT_ID: Optional[str] = None
    AZURE_CLIENT_ID: Optional[str] = None
    AZURE_CLIENT_SECRET: Optional[str] = None
    AZURE_SUBSCRIPTION_ID: Optional[str] = None
    
    # Kubernetes
    KUBECONFIG_PATH: Optional[str] = None
    K8S_NAMESPACE: str = "default"
    
    # Optimization Settings
    OPTIMIZATION_INTERVAL_MINUTES: int = 10
    MAX_APPLICATIONS: int = 1000
    UTILITY_MODEL_UPDATE_HOURS: int = 24
    
    # Monitoring
    METRICS_RETENTION_DAYS: int = 30
    COLLECTION_INTERVAL_SECONDS: int = 60
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Create global settings instance
settings = Settings()
