"""
SQLAlchemy Database Models for U-CRO
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from app.core.database import Base


def generate_uuid():
    return str(uuid.uuid4())


class Application(Base):
    __tablename__ = "applications"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    namespace = Column(String, nullable=False, default="default")
    labels = Column(JSON)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    status = Column(String, default="active")
    
    # Relationships
    metrics = relationship("ResourceMetric", back_populates="application", cascade="all, delete-orphan")
    allocations = relationship("AllocationHistory", back_populates="application", cascade="all, delete-orphan")
    utility_functions = relationship("UtilityFunctionModel", back_populates="application", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_app_name_namespace", "name", "namespace"),
        Index("idx_app_status", "status"),
    )


class ResourceMetric(Base):
    __tablename__ = "resource_metrics"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    application_id = Column(String, ForeignKey("applications.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, default=func.now())
    resource_type = Column(String, nullable=False)  # cpu, memory, gpu, storage, network
    value = Column(Float, nullable=False)
    unit = Column(String, nullable=False)
    cost = Column(Float)
    utilization = Column(Float)
    provider = Column(String)  # aws, gcp, azure
    region = Column(String)
    
    # Relationships
    application = relationship("Application", back_populates="metrics")
    
    __table_args__ = (
        Index("idx_metrics_app_timestamp", "application_id", "timestamp"),
        Index("idx_metrics_resource_type", "resource_type"),
        Index("idx_metrics_timestamp", "timestamp"),
    )


class AllocationHistory(Base):
    __tablename__ = "allocation_history"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    application_id = Column(String, ForeignKey("applications.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, default=func.now())
    cpu_cores = Column(Float, nullable=False)
    memory_gb = Column(Float, nullable=False)
    gpu_count = Column(Integer, default=0)
    storage_gb = Column(Float)
    estimated_cost = Column(Float)
    allocation_type = Column(String, default="optimization")  # optimization, manual, rollback
    algorithm_used = Column(String)
    optimization_request_id = Column(String)
    
    # Relationships
    application = relationship("Application", back_populates="allocations")
    
    __table_args__ = (
        Index("idx_allocation_app_timestamp", "application_id", "timestamp"),
        Index("idx_allocation_type", "allocation_type"),
    )


class UtilityFunctionModel(Base):
    __tablename__ = "utility_functions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    application_id = Column(String, ForeignKey("applications.id"), nullable=False)
    coefficients = Column(JSON, nullable=False)
    model_type = Column(String, nullable=False)  # linear, polynomial, neural_network
    accuracy_score = Column(Float)
    last_trained = Column(DateTime, nullable=False, default=func.now())
    training_data_points = Column(Integer, default=0)
    model_data = Column(Text)  # Serialized model
    is_active = Column(Boolean, default=True)
    
    # Relationships
    application = relationship("Application", back_populates="utility_functions")
    
    __table_args__ = (
        Index("idx_utility_app_active", "application_id", "is_active"),
        Index("idx_utility_last_trained", "last_trained"),
    )


class OptimizationRequest(Base):
    __tablename__ = "optimization_requests"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    timestamp = Column(DateTime, nullable=False, default=func.now())
    applications = Column(JSON, nullable=False)  # List of application IDs
    total_budget = Column(Float)
    algorithm = Column(String, nullable=False)
    constraints = Column(JSON)
    target_utilization = Column(Float, default=0.8)
    status = Column(String, default="pending")  # pending, running, completed, failed
    execution_time_seconds = Column(Float)
    total_cost = Column(Float)
    estimated_savings = Column(Float)
    error_message = Column(Text)
    
    # Relationships
    results = relationship("OptimizationResult", back_populates="request", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_opt_request_timestamp", "timestamp"),
        Index("idx_opt_request_status", "status"),
    )


class OptimizationResult(Base):
    __tablename__ = "optimization_results"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    request_id = Column(String, ForeignKey("optimization_requests.id"), nullable=False)
    application_id = Column(String, nullable=False)
    cpu_cores = Column(Float, nullable=False)
    memory_gb = Column(Float, nullable=False)
    gpu_count = Column(Integer, default=0)
    storage_gb = Column(Float)
    estimated_cost = Column(Float)
    utility_score = Column(Float)
    
    # Relationships
    request = relationship("OptimizationRequest", back_populates="results")
    
    __table_args__ = (
        Index("idx_opt_result_request", "request_id"),
        Index("idx_opt_result_app", "application_id"),
    )


class CloudProviderConfiguration(Base):
    __tablename__ = "cloud_provider_configs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    provider = Column(String, nullable=False)  # aws, gcp, azure
    credentials = Column(JSON, nullable=False)  # Encrypted credentials
    region = Column(String)
    project_id = Column(String)
    subscription_id = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index("idx_provider_active", "provider", "is_active"),
    )


class K8sCluster(Base):
    __tablename__ = "k8s_clusters"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    cluster_name = Column(String, nullable=False)
    kubeconfig_path = Column(String)
    namespace = Column(String, default="default")
    api_server_url = Column(String)
    token = Column(Text)  # Encrypted token
    is_active = Column(Boolean, default=True)
    last_health_check = Column(DateTime)
    health_status = Column(String, default="unknown")
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    enforcement_logs = relationship("EnforcementLog", back_populates="cluster", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_cluster_active", "is_active"),
        Index("idx_cluster_health", "health_status"),
    )


class EnforcementLog(Base):
    __tablename__ = "enforcement_logs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    cluster_id = Column(String, ForeignKey("k8s_clusters.id"), nullable=False)
    application_id = Column(String, nullable=False)
    timestamp = Column(DateTime, nullable=False, default=func.now())
    action = Column(String, nullable=False)  # apply, rollback, validate
    status = Column(String, nullable=False)  # success, failed, pending
    previous_allocation = Column(JSON)
    new_allocation = Column(JSON)
    error_message = Column(Text)
    rollback_available = Column(Boolean, default=True)
    dry_run = Column(Boolean, default=False)
    
    # Relationships
    cluster = relationship("K8sCluster", back_populates="enforcement_logs")
    
    __table_args__ = (
        Index("idx_enforcement_app_timestamp", "application_id", "timestamp"),
        Index("idx_enforcement_status", "status"),
        Index("idx_enforcement_action", "action"),
    )


class CostData(Base):
    __tablename__ = "cost_data"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    application_id = Column(String, nullable=False)
    date = Column(DateTime, nullable=False)
    resource_type = Column(String, nullable=False)
    cost = Column(Float, nullable=False)
    currency = Column(String, default="USD")
    provider = Column(String, nullable=False)
    region = Column(String)
    
    __table_args__ = (
        Index("idx_cost_app_date", "application_id", "date"),
        Index("idx_cost_date", "date"),
        Index("idx_cost_provider", "provider"),
    )
