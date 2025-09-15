"""
Optimization API Routes
Handles resource allocation optimization and utility functions
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any, Optional
import logging

from app.core.database import get_async_db
from app.services.optimization_service import OptimizationService
from app.models.schemas import (
    OptimizationRequest,
    OptimizationResult,
    UtilityFunction,
    AllocationRecommendation
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/optimize", response_model=OptimizationResult)
async def optimize_resources(
    request: OptimizationRequest,
    db = Depends(get_async_db)
):
    """Run resource optimization algorithm"""
    try:
        optimization_service = OptimizationService(db)
        result = await optimization_service.optimize_allocation(request)
        return result
    except Exception as e:
        logger.error(f"Error optimizing resources: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to optimize resources"
        )


@router.get("/recommendations", response_model=List[AllocationRecommendation])
async def get_recommendations(
    application_id: Optional[str] = None,
    db = Depends(get_async_db)
):
    """Get resource allocation recommendations"""
    try:
        optimization_service = OptimizationService(db)
        recommendations = await optimization_service.get_recommendations(application_id)
        return recommendations
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get recommendations"
        )


@router.get("/utility-functions/{application_id}", response_model=UtilityFunction)
async def get_utility_function(
    application_id: str,
    db = Depends(get_async_db)
):
    """Get utility function for an application"""
    try:
        optimization_service = OptimizationService(db)
        utility_function = await optimization_service.get_utility_function(application_id)
        return utility_function
    except Exception as e:
        logger.error(f"Error getting utility function: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get utility function for {application_id}"
        )


@router.post("/utility-functions/{application_id}/train")
async def train_utility_function(
    application_id: str,
    db = Depends(get_async_db)
):
    """Train utility function for an application"""
    try:
        optimization_service = OptimizationService(db)
        result = await optimization_service.train_utility_function(application_id)
        return {"message": "Utility function training started", "job_id": result}
    except Exception as e:
        logger.error(f"Error training utility function: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to train utility function for {application_id}"
        )


@router.get("/algorithms")
async def get_available_algorithms():
    """Get list of available optimization algorithms"""
    return {
        "algorithms": [
            {
                "name": "greedy_marginal",
                "description": "Greedy marginal allocation algorithm",
                "suitable_for": "Fast optimization with good results"
            },
            {
                "name": "convex_optimization",
                "description": "Convex optimization using CVXPY",
                "suitable_for": "Optimal solutions with constraints"
            },
            {
                "name": "reinforcement_learning",
                "description": "RL-based dynamic optimization",
                "suitable_for": "Adaptive learning over time"
            }
        ]
    }


@router.post("/schedule")
async def schedule_optimization(
    interval_minutes: int = 10,
    db = Depends(get_async_db)
):
    """Schedule automatic optimization"""
    try:
        optimization_service = OptimizationService(db)
        result = await optimization_service.schedule_optimization(interval_minutes)
        return {"message": "Optimization scheduled", "schedule": result}
    except Exception as e:
        logger.error(f"Error scheduling optimization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to schedule optimization"
        )
