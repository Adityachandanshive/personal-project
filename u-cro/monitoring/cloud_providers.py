"""
Cloud Provider Monitoring Service
Integrates with AWS, GCP, and Azure to collect resource metrics
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json

import boto3
from google.cloud import monitoring_v3
from azure.monitor.query import LogsQueryClient
from azure.identity import DefaultAzureCredential
from kubernetes import client, config

from app.core.config import settings
from app.models.schemas import ResourceMetrics, CloudProvider, ResourceType, HealthStatus
from app.models.database import Application, ResourceMetric, CloudProviderConfiguration


logger = logging.getLogger(__name__)


class CloudProviderMonitor:
    """Base class for cloud provider monitoring"""
    
    def __init__(self, provider_config: Dict[str, Any]):
        self.config = provider_config
        self.provider = provider_config.get("provider")
    
    async def collect_metrics(self, applications: List[str]) -> List[ResourceMetrics]:
        """Collect metrics for applications"""
        raise NotImplementedError
    
    async def get_health_status(self) -> Dict[str, str]:
        """Get health status of the provider connection"""
        raise NotImplementedError


class AWSMonitor(CloudProviderMonitor):
    """AWS CloudWatch monitoring integration"""
    
    def __init__(self, provider_config: Dict[str, Any]):
        super().__init__(provider_config)
        self.session = boto3.Session(
            aws_access_key_id=provider_config.get("access_key_id"),
            aws_secret_access_key=provider_config.get("secret_access_key"),
            region_name=provider_config.get("region", "us-east-1")
        )
        self.cloudwatch = self.session.client("cloudwatch")
        self.ec2 = self.session.client("ec2")
        self.ecs = self.session.client("ecs")
    
    async def collect_metrics(self, applications: List[str]) -> List[ResourceMetrics]:
        """Collect AWS metrics"""
        metrics = []
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(minutes=5)
        
        try:
            for app_id in applications:
                # CPU Utilization
                cpu_metrics = await self._get_cloudwatch_metrics(
                    "AWS/ECS", "CPUUtilization", app_id, start_time, end_time
                )
                for metric in cpu_metrics:
                    metrics.append(ResourceMetrics(
                        application_id=app_id,
                        timestamp=metric["timestamp"],
                        resource_type=ResourceType.CPU,
                        value=metric["value"],
                        unit="percent",
                        utilization=metric["value"]
                    ))
                
                # Memory Utilization
                memory_metrics = await self._get_cloudwatch_metrics(
                    "AWS/ECS", "MemoryUtilization", app_id, start_time, end_time
                )
                for metric in memory_metrics:
                    metrics.append(ResourceMetrics(
                        application_id=app_id,
                        timestamp=metric["timestamp"],
                        resource_type=ResourceType.MEMORY,
                        value=metric["value"],
                        unit="percent",
                        utilization=metric["value"]
                    ))
                
                # Network metrics
                network_metrics = await self._get_cloudwatch_metrics(
                    "AWS/ECS", "NetworkRxBytes", app_id, start_time, end_time
                )
                for metric in network_metrics:
                    metrics.append(ResourceMetrics(
                        application_id=app_id,
                        timestamp=metric["timestamp"],
                        resource_type=ResourceType.NETWORK,
                        value=metric["value"],
                        unit="bytes",
                        utilization=None
                    ))
        
        except Exception as e:
            logger.error(f"Error collecting AWS metrics: {e}")
        
        return metrics
    
    async def _get_cloudwatch_metrics(self, namespace: str, metric_name: str, 
                                    app_id: str, start_time: datetime, 
                                    end_time: datetime) -> List[Dict]:
        """Get metrics from CloudWatch"""
        try:
            response = self.cloudwatch.get_metric_statistics(
                Namespace=namespace,
                MetricName=metric_name,
                Dimensions=[
                    {"Name": "ServiceName", "Value": app_id}
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,  # 5 minutes
                Statistics=["Average", "Maximum"]
            )
            
            metrics = []
            for datapoint in response.get("Datapoints", []):
                metrics.append({
                    "timestamp": datapoint["Timestamp"],
                    "value": datapoint["Average"]
                })
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error getting CloudWatch metrics: {e}")
            return []
    
    async def get_health_status(self) -> Dict[str, str]:
        """Check AWS connection health"""
        try:
            # Test CloudWatch access
            self.cloudwatch.describe_alarms(MaxRecords=1)
            return {"status": "healthy", "provider": "aws"}
        except Exception as e:
            return {"status": "unhealthy", "provider": "aws", "error": str(e)}


class GCPMonitor(CloudProviderMonitor):
    """GCP Stackdriver monitoring integration"""
    
    def __init__(self, provider_config: Dict[str, Any]):
        super().__init__(provider_config)
        self.project_id = provider_config.get("project_id")
        self.client = monitoring_v3.MetricServiceClient()
        self.project_name = f"projects/{self.project_id}"
    
    async def collect_metrics(self, applications: List[str]) -> List[ResourceMetrics]:
        """Collect GCP metrics"""
        metrics = []
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(minutes=5)
        
        try:
            for app_id in applications:
                # CPU metrics
                cpu_metrics = await self._get_gcp_metrics(
                    "compute.googleapis.com/instance/cpu/utilization",
                    app_id, start_time, end_time
                )
                for metric in cpu_metrics:
                    metrics.append(ResourceMetrics(
                        application_id=app_id,
                        timestamp=metric["timestamp"],
                        resource_type=ResourceType.CPU,
                        value=metric["value"] * 100,  # Convert to percentage
                        unit="percent",
                        utilization=metric["value"] * 100
                    ))
                
                # Memory metrics
                memory_metrics = await self._get_gcp_metrics(
                    "compute.googleapis.com/instance/memory/utilization",
                    app_id, start_time, end_time
                )
                for metric in memory_metrics:
                    metrics.append(ResourceMetrics(
                        application_id=app_id,
                        timestamp=metric["timestamp"],
                        resource_type=ResourceType.MEMORY,
                        value=metric["value"] * 100,
                        unit="percent",
                        utilization=metric["value"] * 100
                    ))
        
        except Exception as e:
            logger.error(f"Error collecting GCP metrics: {e}")
        
        return metrics
    
    async def _get_gcp_metrics(self, metric_type: str, app_id: str,
                             start_time: datetime, end_time: datetime) -> List[Dict]:
        """Get metrics from GCP Monitoring"""
        try:
            interval = monitoring_v3.TimeInterval({
                "end_time": {"seconds": int(end_time.timestamp())},
                "start_time": {"seconds": int(start_time.timestamp())},
            })
            
            results = self.client.list_time_series(
                request={
                    "name": self.project_name,
                    "filter": f'metric.type="{metric_type}" AND resource.label.instance_name="{app_id}"',
                    "interval": interval,
                    "view": monitoring_v3.ListTimeSeriesRequest.TimeSeriesView.FULL,
                }
            )
            
            metrics = []
            for result in results:
                for point in result.points:
                    metrics.append({
                        "timestamp": datetime.fromtimestamp(point.interval.end_time.seconds),
                        "value": point.value.double_value or point.value.int64_value
                    })
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error getting GCP metrics: {e}")
            return []
    
    async def get_health_status(self) -> Dict[str, str]:
        """Check GCP connection health"""
        try:
            # Test monitoring client
            list(self.client.list_monitored_resource_descriptors(
                name=self.project_name
            ))
            return {"status": "healthy", "provider": "gcp"}
        except Exception as e:
            return {"status": "unhealthy", "provider": "gcp", "error": str(e)}


class AzureMonitor(CloudProviderMonitor):
    """Azure Monitor integration"""
    
    def __init__(self, provider_config: Dict[str, Any]):
        super().__init__(provider_config)
        self.credential = DefaultAzureCredential()
        self.client = LogsQueryClient(self.credential)
        self.subscription_id = provider_config.get("subscription_id")
    
    async def collect_metrics(self, applications: List[str]) -> List[ResourceMetrics]:
        """Collect Azure metrics"""
        metrics = []
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(minutes=5)
        
        try:
            for app_id in applications:
                # CPU metrics from Azure Monitor
                query = f"""
                Perf
                | where TimeGenerated between (datetime({start_time.isoformat()}) .. datetime({end_time.isoformat()}))
                | where ObjectName == "Processor" and CounterName == "% Processor Time"
                | where Computer contains "{app_id}"
                | summarize avg(CounterValue) by bin(TimeGenerated, 5m)
                """
                
                response = self.client.query_workspace(
                    workspace_id="your-workspace-id",  # Configure in settings
                    query=query,
                    timespan=timedelta(minutes=5)
                )
                
                for row in response.tables[0].rows:
                    metrics.append(ResourceMetrics(
                        application_id=app_id,
                        timestamp=row[0],
                        resource_type=ResourceType.CPU,
                        value=row[1],
                        unit="percent",
                        utilization=row[1]
                    ))
        
        except Exception as e:
            logger.error(f"Error collecting Azure metrics: {e}")
        
        return metrics
    
    async def get_health_status(self) -> Dict[str, str]:
        """Check Azure connection health"""
        try:
            # Test Azure Monitor access
            query = "Heartbeat | take 1"
            self.client.query_workspace(
                workspace_id="your-workspace-id",
                query=query,
                timespan=timedelta(minutes=1)
            )
            return {"status": "healthy", "provider": "azure"}
        except Exception as e:
            return {"status": "unhealthy", "provider": "azure", "error": str(e)}


class KubernetesMonitor:
    """Kubernetes resource monitoring"""
    
    def __init__(self):
        try:
            if settings.KUBECONFIG_PATH:
                config.load_kube_config(config_file=settings.KUBECONFIG_PATH)
            else:
                config.load_incluster_config()
            
            self.v1 = client.CoreV1Api()
            self.metrics_v1beta1 = client.MetricsV1beta1Api()
        except Exception as e:
            logger.error(f"Error initializing Kubernetes client: {e}")
            self.v1 = None
            self.metrics_v1beta1 = None
    
    async def collect_metrics(self, applications: List[str]) -> List[ResourceMetrics]:
        """Collect Kubernetes metrics"""
        if not self.v1 or not self.metrics_v1beta1:
            return []
        
        metrics = []
        try:
            # Get pod metrics
            pod_metrics = self.metrics_v1beta1.list_namespaced_pod_metrics(
                namespace=settings.K8S_NAMESPACE
            )
            
            for pod_metric in pod_metrics.items:
                app_id = pod_metric.metadata.labels.get("app", pod_metric.metadata.name)
                
                if app_id in applications:
                    for container in pod_metric.containers:
                        # CPU metrics
                        cpu_value = self._parse_cpu(container.usage.get("cpu", "0"))
                        metrics.append(ResourceMetrics(
                            application_id=app_id,
                            timestamp=pod_metric.timestamp,
                            resource_type=ResourceType.CPU,
                            value=cpu_value,
                            unit="cores"
                        ))
                        
                        # Memory metrics
                        memory_value = self._parse_memory(container.usage.get("memory", "0"))
                        metrics.append(ResourceMetrics(
                            application_id=app_id,
                            timestamp=pod_metric.timestamp,
                            resource_type=ResourceType.MEMORY,
                            value=memory_value,
                            unit="bytes"
                        ))
        
        except Exception as e:
            logger.error(f"Error collecting Kubernetes metrics: {e}")
        
        return metrics
    
    def _parse_cpu(self, cpu_string: str) -> float:
        """Parse CPU value from Kubernetes format"""
        if cpu_string.endswith("n"):
            return float(cpu_string[:-1]) / 1e9
        elif cpu_string.endswith("u"):
            return float(cpu_string[:-1]) / 1e6
        elif cpu_string.endswith("m"):
            return float(cpu_string[:-1]) / 1000
        else:
            return float(cpu_string)
    
    def _parse_memory(self, memory_string: str) -> float:
        """Parse memory value from Kubernetes format"""
        multipliers = {
            "Ki": 1024,
            "Mi": 1024**2,
            "Gi": 1024**3,
            "K": 1000,
            "M": 1000**2,
            "G": 1000**3
        }
        
        for suffix, multiplier in multipliers.items():
            if memory_string.endswith(suffix):
                return float(memory_string[:-len(suffix)]) * multiplier
        
        return float(memory_string)


class MonitoringService:
    """Main monitoring service that coordinates all providers"""
    
    def __init__(self, db_session=None):
        self.db = db_session
        self.providers = {}
        self.k8s_monitor = KubernetesMonitor()
    
    async def configure_provider(self, provider_type: str, config: Dict[str, Any]):
        """Configure a cloud provider"""
        try:
            if provider_type.lower() == "aws":
                self.providers[provider_type] = AWSMonitor(config)
            elif provider_type.lower() == "gcp":
                self.providers[provider_type] = GCPMonitor(config)
            elif provider_type.lower() == "azure":
                self.providers[provider_type] = AzureMonitor(config)
            else:
                raise ValueError(f"Unsupported provider: {provider_type}")
            
            # Store configuration in database (encrypted)
            # Implementation would include encryption of sensitive data
            logger.info(f"Configured {provider_type} provider")
            return {"status": "configured", "provider": provider_type}
            
        except Exception as e:
            logger.error(f"Error configuring {provider_type}: {e}")
            raise
    
    async def collect_metrics(self) -> Dict[str, int]:
        """Collect metrics from all configured providers"""
        total_metrics = 0
        results = {"providers": {}}
        
        try:
            # Get list of applications
            applications = await self._get_applications()
            app_ids = [app.id for app in applications]
            
            # Collect from cloud providers
            for provider_name, provider in self.providers.items():
                try:
                    metrics = await provider.collect_metrics(app_ids)
                    await self._store_metrics(metrics)
                    results["providers"][provider_name] = len(metrics)
                    total_metrics += len(metrics)
                except Exception as e:
                    logger.error(f"Error collecting from {provider_name}: {e}")
                    results["providers"][provider_name] = 0
            
            # Collect from Kubernetes
            try:
                k8s_metrics = await self.k8s_monitor.collect_metrics(app_ids)
                await self._store_metrics(k8s_metrics)
                results["providers"]["kubernetes"] = len(k8s_metrics)
                total_metrics += len(k8s_metrics)
            except Exception as e:
                logger.error(f"Error collecting from Kubernetes: {e}")
                results["providers"]["kubernetes"] = 0
            
            results["total_metrics"] = total_metrics
            logger.info(f"Collected {total_metrics} metrics")
            return results
            
        except Exception as e:
            logger.error(f"Error in metrics collection: {e}")
            raise
    
    async def get_health_status(self) -> HealthStatus:
        """Get health status of all monitoring components"""
        components = {}
        
        # Check cloud providers
        for provider_name, provider in self.providers.items():
            try:
                status = await provider.get_health_status()
                components[provider_name] = status["status"]
            except Exception as e:
                components[provider_name] = "unhealthy"
        
        # Check Kubernetes
        try:
            if self.k8s_monitor.v1:
                self.k8s_monitor.v1.list_namespace(limit=1)
                components["kubernetes"] = "healthy"
            else:
                components["kubernetes"] = "not_configured"
        except Exception:
            components["kubernetes"] = "unhealthy"
        
        # Determine overall status
        overall_status = "healthy" if all(
            status == "healthy" for status in components.values()
        ) else "degraded"
        
        return HealthStatus(
            status=overall_status,
            components=components,
            last_updated=datetime.utcnow()
        )
    
    async def _get_applications(self) -> List[Application]:
        """Get list of applications from database"""
        # This would use the database session to query applications
        # For now, return empty list
        return []
    
    async def _store_metrics(self, metrics: List[ResourceMetrics]):
        """Store metrics in database"""
        # This would use the database session to store metrics
        # For now, just log
        logger.info(f"Storing {len(metrics)} metrics in database")
        pass
