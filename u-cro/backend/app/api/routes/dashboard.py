"""
Dashboard API Routes
Handles dashboard data, cost visualization, and reporting
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging

from app.core.database import get_async_db
from app.services.dashboard_service import DashboardService
from app.models.schemas import (
    DashboardData,
    CostAnalysis,
    SavingsReport,
    ForecastData
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/overview", response_model=DashboardData)
async def get_dashboard_overview(db = Depends(get_async_db)):
    """Get dashboard overview data"""
    try:
        dashboard_service = DashboardService(db)
        overview = await dashboard_service.get_overview()
        return overview
    except Exception as e:
        logger.error(f"Error getting dashboard overview: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get dashboard overview"
        )


@router.get("/cost-analysis", response_model=CostAnalysis)
async def get_cost_analysis(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db = Depends(get_async_db)
):
    """Get cost analysis data"""
    try:
        dashboard_service = DashboardService(db)
        
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
            
        analysis = await dashboard_service.get_cost_analysis(start_date, end_date)
        return analysis
    except Exception as e:
        logger.error(f"Error getting cost analysis: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get cost analysis"
        )


@router.get("/savings-report", response_model=SavingsReport)
async def get_savings_report(
    period_days: int = 30,
    db = Depends(get_async_db)
):
    """Get savings report"""
    try:
        dashboard_service = DashboardService(db)
        report = await dashboard_service.get_savings_report(period_days)
        return report
    except Exception as e:
        logger.error(f"Error getting savings report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get savings report"
        )


@router.get("/forecast", response_model=ForecastData)
async def get_cost_forecast(
    forecast_days: int = 30,
    db = Depends(get_async_db)
):
    """Get cost forecast"""
    try:
        dashboard_service = DashboardService(db)
        forecast = await dashboard_service.get_cost_forecast(forecast_days)
        return forecast
    except Exception as e:
        logger.error(f"Error getting cost forecast: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get cost forecast"
        )


@router.get("/applications")
async def get_applications_summary(db = Depends(get_async_db)):
    """Get applications summary"""
    try:
        dashboard_service = DashboardService(db)
        summary = await dashboard_service.get_applications_summary()
        return summary
    except Exception as e:
        logger.error(f"Error getting applications summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get applications summary"
        )


@router.get("/real-time-metrics")
async def get_real_time_metrics(db = Depends(get_async_db)):
    """Get real-time metrics for dashboard"""
    try:
        dashboard_service = DashboardService(db)
        metrics = await dashboard_service.get_real_time_metrics()
        return metrics
    except Exception as e:
        logger.error(f"Error getting real-time metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get real-time metrics"
        )


@router.get("/export/{report_type}")
async def export_report(
    report_type: str,
    format: str = "pdf",
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db = Depends(get_async_db)
):
    """Export dashboard reports"""
    try:
        dashboard_service = DashboardService(db)
        
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
            
        export_data = await dashboard_service.export_report(
            report_type, format, start_date, end_date
        )
        return export_data
    except Exception as e:
        logger.error(f"Error exporting report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export {report_type} report"
        )
