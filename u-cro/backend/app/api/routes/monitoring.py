"""
Monitoring API Routes
Handles resource usage metrics collection and cloud provider integrations
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging

from app.core.database import get_async_db
from app.services.monitoring_service import MonitoringService
from app.models.schemas import (
    ResourceMetrics,
    CloudProviderConfig,
    MetricsResponse,
    HealthStatus
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthStatus)
async def get_monitoring_health():
    """Get monitoring service health status"""
    try:
        monitoring_service = MonitoringService()
        health = await monitoring_service.get_health_status()
        return health
    except Exception as e:
        logger.error(f"Error getting monitoring health: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get monitoring health status"
        )


@router.get("/metrics/{application_id}", response_model=List[ResourceMetrics])
async def get_application_metrics(
    application_id: str,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db = Depends(get_async_db)
):
    """Get resource metrics for a specific application"""
    try:
        monitoring_service = MonitoringService(db)
        
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=24)
        if not end_time:
            end_time = datetime.utcnow()
            
        metrics = await monitoring_service.get_application_metrics(
            application_id, start_time, end_time
        )
        return metrics
    except Exception as e:
        logger.error(f"Error getting application metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get metrics for application {application_id}"
        )


@router.get("/metrics", response_model=MetricsResponse)
async def get_all_metrics(
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db = Depends(get_async_db)
):
    """Get metrics for all applications"""
    try:
        monitoring_service = MonitoringService(db)
        
        if not start_time:
            start_time = datetime.utcnow() - timedelta(hours=1)
        if not end_time:
            end_time = datetime.utcnow()
            
        metrics = await monitoring_service.get_all_metrics(start_time, end_time)
        return metrics
    except Exception as e:
        logger.error(f"Error getting all metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get metrics"
        )


@router.post("/providers/{provider_type}/configure")
async def configure_cloud_provider(
    provider_type: str,
    config: CloudProviderConfig,
    db = Depends(get_async_db)
):
    """Configure cloud provider integration"""
    try:
        monitoring_service = MonitoringService(db)
        result = await monitoring_service.configure_provider(provider_type, config)
        return {"message": f"{provider_type} provider configured successfully", "config": result}
    except Exception as e:
        logger.error(f"Error configuring {provider_type} provider: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to configure {provider_type} provider"
        )


@router.get("/providers")
async def get_configured_providers(db = Depends(get_async_db)):
    """Get list of configured cloud providers"""
    try:
        monitoring_service = MonitoringService(db)
        providers = await monitoring_service.get_configured_providers()
        return {"providers": providers}
    except Exception as e:
        logger.error(f"Error getting configured providers: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get configured providers"
        )


@router.post("/collect")
async def trigger_metrics_collection(db = Depends(get_async_db)):
    """Manually trigger metrics collection"""
    try:
        monitoring_service = MonitoringService(db)
        result = await monitoring_service.collect_metrics()
        return {"message": "Metrics collection triggered", "collected": result}
    except Exception as e:
        logger.error(f"Error triggering metrics collection: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to trigger metrics collection"
        )
