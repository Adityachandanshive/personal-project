"""
Pydantic Schemas for U-CRO API
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
from enum import Enum


class CloudProvider(str, Enum):
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"


class ResourceType(str, Enum):
    CPU = "cpu"
    MEMORY = "memory"
    GPU = "gpu"
    STORAGE = "storage"
    NETWORK = "network"


class OptimizationAlgorithm(str, Enum):
    GREEDY_MARGINAL = "greedy_marginal"
    CONVEX_OPTIMIZATION = "convex_optimization"
    REINFORCEMENT_LEARNING = "reinforcement_learning"


# Base schemas
class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# Resource Metrics
class ResourceMetrics(BaseSchema):
    id: Optional[str] = None
    application_id: str
    timestamp: datetime
    resource_type: ResourceType
    value: float
    unit: str
    cost: Optional[float] = None
    utilization: Optional[float] = None


class MetricsResponse(BaseSchema):
    metrics: List[ResourceMetrics]
    total_count: int
    time_range: Dict[str, datetime]


# Cloud Provider Configuration
class CloudProviderConfig(BaseSchema):
    provider: CloudProvider
    credentials: Dict[str, Any]
    region: Optional[str] = None
    project_id: Optional[str] = None
    subscription_id: Optional[str] = None


# Health Status
class HealthStatus(BaseSchema):
    status: str
    components: Dict[str, str]
    last_updated: datetime


# Optimization
class OptimizationRequest(BaseSchema):
    applications: List[str]
    total_budget: Optional[float] = None
    algorithm: OptimizationAlgorithm = OptimizationAlgorithm.GREEDY_MARGINAL
    constraints: Optional[Dict[str, Any]] = None
    target_utilization: Optional[float] = 0.8


class ResourceAllocation(BaseSchema):
    application_id: str
    cpu_cores: float
    memory_gb: float
    gpu_count: Optional[int] = 0
    storage_gb: Optional[float] = None
    estimated_cost: Optional[float] = None


class OptimizationResult(BaseSchema):
    request_id: str
    allocations: List[ResourceAllocation]
    total_cost: float
    estimated_savings: float
    algorithm_used: str
    execution_time_seconds: float
    timestamp: datetime


class AllocationRecommendation(BaseSchema):
    application_id: str
    current_allocation: ResourceAllocation
    recommended_allocation: ResourceAllocation
    expected_savings: float
    confidence_score: float
    reasoning: str


# Utility Functions
class UtilityFunction(BaseSchema):
    application_id: str
    coefficients: Dict[str, float]
    model_type: str
    accuracy_score: Optional[float] = None
    last_trained: datetime
    training_data_points: int


# Dashboard
class CostBreakdown(BaseSchema):
    resource_type: ResourceType
    current_cost: float
    optimized_cost: float
    savings: float


class DashboardData(BaseSchema):
    total_applications: int
    total_current_cost: float
    total_optimized_cost: float
    total_savings: float
    savings_percentage: float
    cost_breakdown: List[CostBreakdown]
    last_optimization: Optional[datetime] = None


class CostAnalysis(BaseSchema):
    period_start: datetime
    period_end: datetime
    total_cost: float
    cost_by_application: Dict[str, float]
    cost_by_resource: Dict[str, float]
    cost_trend: List[Dict[str, Any]]


class SavingsReport(BaseSchema):
    period_days: int
    total_savings: float
    average_daily_savings: float
    peak_savings_day: datetime
    savings_by_application: Dict[str, float]
    recommendations_implemented: int


class ForecastData(BaseSchema):
    forecast_period_days: int
    projected_cost_without_optimization: float
    projected_cost_with_optimization: float
    projected_savings: float
    confidence_interval: Dict[str, float]


# Enforcement
class K8sClusterConfig(BaseSchema):
    cluster_name: str
    kubeconfig_path: Optional[str] = None
    namespace: str = "default"
    api_server_url: Optional[str] = None
    token: Optional[str] = None


class EnforcementResult(BaseSchema):
    request_id: str
    application_id: str
    status: str
    applied_at: datetime
    previous_allocation: Optional[ResourceAllocation] = None
    new_allocation: ResourceAllocation
    rollback_available: bool


class RollbackRequest(BaseSchema):
    application_id: str
    target_timestamp: Optional[datetime] = None
    reason: str


# Applications
class Application(BaseSchema):
    id: str
    name: str
    namespace: str
    labels: Optional[Dict[str, str]] = None
    created_at: datetime
    status: str
    current_allocation: Optional[ResourceAllocation] = None


# Monitoring
class MonitoringConfig(BaseSchema):
    collection_interval_seconds: int = 60
    retention_days: int = 30
    enabled_providers: List[CloudProvider]
    alert_thresholds: Optional[Dict[str, float]] = None
