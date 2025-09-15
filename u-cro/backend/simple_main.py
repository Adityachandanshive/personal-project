#!/usr/bin/env python3
"""
U-CRO (Utility-Based Cloud Resource Optimizer) - Simple Backend Server
A simplified version of the main application for development and testing.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import uvicorn
import json
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any

# Initialize FastAPI app
app = FastAPI(
    title="U-CRO API",
    description="Utility-Based Cloud Resource Optimizer",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mock data for development
MOCK_APPLICATIONS = [
    {"id": "app-1", "name": "web-frontend", "provider": "aws", "status": "running", "cost": 234.50},
    {"id": "app-2", "name": "api-backend", "provider": "gcp", "status": "running", "cost": 189.30},
    {"id": "app-3", "name": "data-pipeline", "provider": "azure", "status": "stopped", "cost": 56.20},
    {"id": "app-4", "name": "ml-service", "provider": "aws", "status": "running", "cost": 412.80},
]

MOCK_RESOURCES = [
    {"id": "res-1", "name": "web-server-1", "type": "ec2", "provider": "aws", "status": "running", "cost": 89.50},
    {"id": "res-2", "name": "database-main", "type": "rds", "provider": "aws", "status": "running", "cost": 145.00},
    {"id": "res-3", "name": "cache-redis", "type": "lambda", "provider": "gcp", "status": "running", "cost": 23.40},
    {"id": "res-4", "name": "storage-bucket", "type": "storage", "provider": "azure", "status": "running", "cost": 67.80},
]

MOCK_RECOMMENDATIONS = [
    {
        "id": "rec-1",
        "title": "Reduce EC2 Instance Size",
        "description": "Scale down oversized EC2 instances during low traffic periods",
        "type": "cost",
        "priority": "high",
        "provider": "aws",
        "resource": "web-server-1",
        "potential_savings": 234.50,
        "impact": 85
    },
    {
        "id": "rec-2", 
        "title": "Enable Auto-scaling",
        "description": "Implement auto-scaling for better resource utilization",
        "type": "performance",
        "priority": "medium",
        "provider": "gcp",
        "resource": "api-backend",
        "potential_savings": 156.30,
        "impact": 67
    },
    {
        "id": "rec-3",
        "title": "Switch to Spot Instances",
        "description": "Use spot instances for non-critical workloads",
        "type": "cost",
        "priority": "low",
        "provider": "aws",
        "resource": "data-pipeline",
        "potential_savings": 89.40,
        "impact": 45
    }
]

def generate_metrics():
    """Generate mock metrics with realistic values"""
    return {
        "cpu_usage": round(random.uniform(20, 85), 1),
        "memory_usage": round(random.uniform(30, 75), 1),
        "network_io": round(random.uniform(10, 50), 1),
        "disk_usage": round(random.uniform(40, 80), 1),
        "requests_per_minute": random.randint(100, 1000),
        "response_time": round(random.uniform(100, 500), 1)
    }

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "U-CRO API is running!",
        "version": "1.0.0",
        "status": "active",
        "endpoints": {
            "dashboard": "/dashboard",
            "monitoring": "/monitoring/overview",
            "optimization": "/optimization/recommendations",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "u-cro-backend"
    }

@app.get("/dashboard")
async def get_dashboard():
    """Get dashboard data with overview, costs, and recommendations"""
    total_cost = sum(app["cost"] for app in MOCK_APPLICATIONS)
    active_resources = len([app for app in MOCK_APPLICATIONS if app["status"] == "running"])
    
    return {
        "overview": {
            "total_cost": round(total_cost, 2),
            "active_resources": active_resources,
            "efficiency": random.randint(70, 95),
            "last_updated": datetime.now().isoformat()
        },
        "cost_breakdown": {
            "aws": sum(app["cost"] for app in MOCK_APPLICATIONS if app["provider"] == "aws"),
            "gcp": sum(app["cost"] for app in MOCK_APPLICATIONS if app["provider"] == "gcp"),
            "azure": sum(app["cost"] for app in MOCK_APPLICATIONS if app["provider"] == "azure")
        },
        "resources": MOCK_RESOURCES,
        "applications": MOCK_APPLICATIONS,
        "recommendations": MOCK_RECOMMENDATIONS[:3]  # Top 3 recommendations
    }

@app.get("/monitoring/overview")
async def get_monitoring_overview():
    """Get monitoring overview with metrics and alerts"""
    metrics = generate_metrics()
    
    # Generate some mock alerts
    alerts = []
    if metrics["cpu_usage"] > 80:
        alerts.append({
            "severity": "warning",
            "message": "High CPU usage detected",
            "resource": "web-server-1",
            "time": datetime.now().isoformat()
        })
    
    if metrics["memory_usage"] > 70:
        alerts.append({
            "severity": "critical",
            "message": "Memory usage approaching limit",
            "resource": "database-main", 
            "time": datetime.now().isoformat()
        })
    
    return {
        "metrics": metrics,
        "alerts": alerts,
        "performance": {
            "cpu_usage": metrics["cpu_usage"],
            "memory_usage": metrics["memory_usage"],
            "network_io": metrics["network_io"]
        },
        "status": "healthy" if len(alerts) == 0 else "warning"
    }

@app.get("/monitoring/metrics")
async def get_metrics(provider: str = "aws", resource: str = "all"):
    """Get detailed metrics for specific provider/resource"""
    metrics = generate_metrics()
    
    return {
        "provider": provider,
        "resource": resource,
        "timestamp": datetime.now().isoformat(),
        "metrics": metrics,
        "historical": [
            {
                "timestamp": (datetime.now() - timedelta(minutes=i*5)).isoformat(),
                "cpu": round(random.uniform(20, 85), 1),
                "memory": round(random.uniform(30, 75), 1)
            }
            for i in range(12)  # Last hour with 5-minute intervals
        ]
    }

@app.get("/optimization/recommendations")
async def get_recommendations():
    """Get optimization recommendations"""
    return MOCK_RECOMMENDATIONS

@app.post("/optimization/optimize")
async def run_optimization(request: Dict[str, Any]):
    """Run optimization algorithm"""
    applications = request.get("applications", [])
    objectives = request.get("objectives", {})
    constraints = request.get("constraints", {})
    
    # Mock optimization results
    potential_savings = round(random.uniform(500, 2000), 2)
    
    optimized_recommendations = [
        {
            "application": app,
            "action": "scale_down" if random.random() > 0.5 else "migrate",
            "estimated_savings": round(random.uniform(50, 300), 2),
            "confidence": round(random.uniform(70, 95), 1)
        }
        for app in applications
    ]
    
    return {
        "status": "completed",
        "optimization_id": f"opt-{random.randint(1000, 9999)}",
        "potential_savings": potential_savings,
        "recommendations": optimized_recommendations,
        "objectives_met": {
            "cost_reduction": True,
            "performance_maintained": True
        },
        "execution_time": round(random.uniform(5, 30), 1),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/enforcement/status")
async def get_enforcement_status():
    """Get enforcement status"""
    return {
        "enabled": True,
        "active_policies": random.randint(5, 15),
        "last_enforcement": (datetime.now() - timedelta(minutes=random.randint(1, 60))).isoformat(),
        "success_rate": round(random.uniform(85, 98), 1)
    }

@app.post("/enforcement/apply")
async def apply_enforcement(policy: Dict[str, Any]):
    """Apply enforcement policy"""
    return {
        "status": "applied",
        "policy_id": f"pol-{random.randint(1000, 9999)}",
        "affected_resources": random.randint(1, 5),
        "estimated_impact": round(random.uniform(10, 50), 1),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/status")
async def api_status():
    """API status endpoint"""
    return {
        "api_version": "1.0.0",
        "status": "running",
        "uptime": "24h 35m",
        "endpoints_available": 12,
        "last_restart": (datetime.now() - timedelta(hours=24, minutes=35)).isoformat()
    }

if __name__ == "__main__":
    print("🚀 Starting U-CRO Backend Server...")
    print("📊 Dashboard: http://localhost:8001/dashboard")
    print("📖 API Docs: http://localhost:8001/docs")
    print("🔍 Health Check: http://localhost:8001/health")
    print("=" * 50)
    
    uvicorn.run(
        "simple_main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
