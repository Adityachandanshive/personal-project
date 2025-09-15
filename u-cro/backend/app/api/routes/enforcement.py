"""
Enforcement API Routes
Handles Kubernetes resource enforcement and rollback mechanisms
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any, Optional
import logging

from app.core.database import get_async_db
from app.services.enforcement_service import EnforcementService
from app.models.schemas import (
    ResourceAllocation,
    EnforcementResult,
    RollbackRequest,
    K8sClusterConfig
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/apply", response_model=EnforcementResult)
async def apply_resource_allocation(
    allocation: ResourceAllocation,
    dry_run: bool = False,
    db = Depends(get_async_db)
):
    """Apply resource allocation to Kubernetes cluster"""
    try:
        enforcement_service = EnforcementService(db)
        result = await enforcement_service.apply_allocation(allocation, dry_run)
        return result
    except Exception as e:
        logger.error(f"Error applying resource allocation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to apply resource allocation"
        )


@router.post("/rollback")
async def rollback_allocation(
    rollback_request: RollbackRequest,
    db = Depends(get_async_db)
):
    """Rollback to previous resource allocation"""
    try:
        enforcement_service = EnforcementService(db)
        result = await enforcement_service.rollback(rollback_request)
        return {"message": "Rollback completed", "result": result}
    except Exception as e:
        logger.error(f"Error rolling back allocation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to rollback allocation"
        )


@router.get("/status/{application_id}")
async def get_enforcement_status(
    application_id: str,
    db = Depends(get_async_db)
):
    """Get enforcement status for an application"""
    try:
        enforcement_service = EnforcementService(db)
        status_info = await enforcement_service.get_status(application_id)
        return status_info
    except Exception as e:
        logger.error(f"Error getting enforcement status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get status for {application_id}"
        )


@router.post("/cluster/configure")
async def configure_k8s_cluster(
    config: K8sClusterConfig,
    db = Depends(get_async_db)
):
    """Configure Kubernetes cluster connection"""
    try:
        enforcement_service = EnforcementService(db)
        result = await enforcement_service.configure_cluster(config)
        return {"message": "Cluster configured successfully", "config": result}
    except Exception as e:
        logger.error(f"Error configuring cluster: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to configure cluster"
        )


@router.get("/cluster/health")
async def get_cluster_health(db = Depends(get_async_db)):
    """Get Kubernetes cluster health status"""
    try:
        enforcement_service = EnforcementService(db)
        health = await enforcement_service.get_cluster_health()
        return health
    except Exception as e:
        logger.error(f"Error getting cluster health: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get cluster health"
        )


@router.get("/history")
async def get_enforcement_history(
    application_id: Optional[str] = None,
    limit: int = 100,
    db = Depends(get_async_db)
):
    """Get enforcement history"""
    try:
        enforcement_service = EnforcementService(db)
        history = await enforcement_service.get_history(application_id, limit)
        return {"history": history}
    except Exception as e:
        logger.error(f"Error getting enforcement history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get enforcement history"
        )


@router.post("/validate")
async def validate_allocation(
    allocation: ResourceAllocation,
    db = Depends(get_async_db)
):
    """Validate resource allocation before applying"""
    try:
        enforcement_service = EnforcementService(db)
        validation = await enforcement_service.validate_allocation(allocation)
        return validation
    except Exception as e:
        logger.error(f"Error validating allocation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to validate allocation"
        )
