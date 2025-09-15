"""
Resource Allocation Optimization Engine
Implements greedy marginal allocation, convex optimization, and reinforcement learning
"""
import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import asyncio
from abc import ABC, abstractmethod

import cvxpy as cp
from scipy.optimize import minimize, linprog
from dataclasses import dataclass

from app.models.schemas import (
    OptimizationRequest, OptimizationResult, ResourceAllocation, 
    AllocationRecommendation, OptimizationAlgorithm
)

logger = logging.getLogger(__name__)


@dataclass
class ResourceConstraints:
    """Resource constraints for optimization"""
    max_cpu: float
    max_memory: float
    max_gpu: int
    max_storage: float
    max_budget: Optional[float] = None
    min_cpu_per_app: float = 0.1
    min_memory_per_app: float = 0.5
    target_utilization: float = 0.8


@dataclass
class ApplicationProfile:
    """Application resource profile and utility information"""
    application_id: str
    current_allocation: ResourceAllocation
    utility_function: Dict[str, float]  # Coefficients for utility calculation
    priority: float = 1.0
    sla_requirements: Optional[Dict[str, float]] = None
    cost_per_unit: Optional[Dict[str, float]] = None


class OptimizationAlgorithm(ABC):
    """Base class for optimization algorithms"""
    
    def __init__(self, name: str):
        self.name = name
    
    @abstractmethod
    def optimize(self, applications: List[ApplicationProfile], 
                constraints: ResourceConstraints) -> List[ResourceAllocation]:
        """Perform resource allocation optimization"""
        pass
    
    def calculate_utility(self, allocation: ResourceAllocation, 
                         utility_function: Dict[str, float]) -> float:
        """Calculate utility for a given allocation"""
        utility = 0.0
        
        # Linear utility function
        utility += utility_function.get("cpu", 0) * allocation.cpu_cores
        utility += utility_function.get("memory", 0) * allocation.memory_gb
        utility += utility_function.get("gpu", 0) * allocation.gpu_count
        utility += utility_function.get("storage", 0) * (allocation.storage_gb or 0)
        
        # Add interaction terms if present
        if "cpu_memory" in utility_function:
            utility += utility_function["cpu_memory"] * allocation.cpu_cores * allocation.memory_gb
        
        return utility
    
    def calculate_cost(self, allocation: ResourceAllocation, 
                      cost_per_unit: Dict[str, float]) -> float:
        """Calculate cost for a given allocation"""
        cost = 0.0
        cost += cost_per_unit.get("cpu", 0.5) * allocation.cpu_cores
        cost += cost_per_unit.get("memory", 0.3) * allocation.memory_gb
        cost += cost_per_unit.get("gpu", 2.0) * allocation.gpu_count
        cost += cost_per_unit.get("storage", 0.1) * (allocation.storage_gb or 0)
        return cost


class GreedyMarginalAllocation(OptimizationAlgorithm):
    """Greedy marginal allocation algorithm"""
    
    def __init__(self):
        super().__init__("greedy_marginal")
    
    def optimize(self, applications: List[ApplicationProfile], 
                constraints: ResourceConstraints) -> List[ResourceAllocation]:
        """
        Greedy marginal allocation algorithm
        Iteratively allocates resources to the application with highest marginal utility
        """
        try:
            # Initialize allocations with minimum requirements
            allocations = {}
            for app in applications:
                allocations[app.application_id] = ResourceAllocation(
                    application_id=app.application_id,
                    cpu_cores=constraints.min_cpu_per_app,
                    memory_gb=constraints.min_memory_per_app,
                    gpu_count=0,
                    storage_gb=app.current_allocation.storage_gb or 10.0
                )
            
            # Track remaining resources
            remaining_resources = {
                "cpu": constraints.max_cpu - len(applications) * constraints.min_cpu_per_app,
                "memory": constraints.max_memory - len(applications) * constraints.min_memory_per_app,
                "gpu": constraints.max_gpu,
                "storage": constraints.max_storage - sum(
                    alloc.storage_gb for alloc in allocations.values()
                )
            }
            
            # Resource increment sizes
            increments = {
                "cpu": 0.5,
                "memory": 1.0,
                "gpu": 1,
                "storage": 10.0
            }
            
            # Greedy allocation loop
            total_budget_used = 0.0
            max_iterations = 1000
            iteration = 0
            
            while iteration < max_iterations:
                best_marginal_utility = 0
                best_allocation = None
                best_app = None
                best_resource = None
                
                # Find the best marginal allocation
                for app in applications:
                    current_alloc = allocations[app.application_id]
                    
                    for resource_type in ["cpu", "memory", "gpu", "storage"]:
                        increment = increments[resource_type]
                        
                        # Check if we have enough resources
                        if remaining_resources[resource_type] < increment:
                            continue
                        
                        # Create new allocation with increment
                        new_alloc = self._create_incremented_allocation(
                            current_alloc, resource_type, increment
                        )
                        
                        # Calculate marginal utility
                        current_utility = self.calculate_utility(current_alloc, app.utility_function)
                        new_utility = self.calculate_utility(new_alloc, app.utility_function)
                        marginal_utility = (new_utility - current_utility) / increment
                        
                        # Apply priority weighting
                        weighted_marginal_utility = marginal_utility * app.priority
                        
                        # Check budget constraint
                        if constraints.max_budget:
                            cost_increase = self._calculate_cost_increase(
                                current_alloc, new_alloc, app.cost_per_unit or {}
                            )
                            if total_budget_used + cost_increase > constraints.max_budget:
                                continue
                        
                        # Update best if this is better
                        if weighted_marginal_utility > best_marginal_utility:
                            best_marginal_utility = weighted_marginal_utility
                            best_allocation = new_alloc
                            best_app = app.application_id
                            best_resource = resource_type
                
                # If no improvement found, break
                if best_marginal_utility <= 0 or best_allocation is None:
                    break
                
                # Apply the best allocation
                allocations[best_app] = best_allocation
                remaining_resources[best_resource] -= increments[best_resource]
                
                if constraints.max_budget:
                    cost_increase = self._calculate_cost_increase(
                        allocations[best_app], best_allocation, 
                        next(app.cost_per_unit for app in applications if app.application_id == best_app) or {}
                    )
                    total_budget_used += cost_increase
                
                iteration += 1
            
            # Calculate final costs
            final_allocations = []
            for app in applications:
                allocation = allocations[app.application_id]
                allocation.estimated_cost = self.calculate_cost(
                    allocation, app.cost_per_unit or {}
                )
                final_allocations.append(allocation)
            
            logger.info(f"Greedy allocation completed in {iteration} iterations")
            return final_allocations
            
        except Exception as e:
            logger.error(f"Error in greedy marginal allocation: {e}")
            raise
    
    def _create_incremented_allocation(self, current_alloc: ResourceAllocation, 
                                     resource_type: str, increment: float) -> ResourceAllocation:
        """Create new allocation with incremented resource"""
        new_alloc = ResourceAllocation(
            application_id=current_alloc.application_id,
            cpu_cores=current_alloc.cpu_cores,
            memory_gb=current_alloc.memory_gb,
            gpu_count=current_alloc.gpu_count,
            storage_gb=current_alloc.storage_gb
        )
        
        if resource_type == "cpu":
            new_alloc.cpu_cores += increment
        elif resource_type == "memory":
            new_alloc.memory_gb += increment
        elif resource_type == "gpu":
            new_alloc.gpu_count += int(increment)
        elif resource_type == "storage":
            new_alloc.storage_gb = (new_alloc.storage_gb or 0) + increment
        
        return new_alloc
    
    def _calculate_cost_increase(self, old_alloc: ResourceAllocation, 
                               new_alloc: ResourceAllocation, 
                               cost_per_unit: Dict[str, float]) -> float:
        """Calculate cost increase from allocation change"""
        old_cost = self.calculate_cost(old_alloc, cost_per_unit)
        new_cost = self.calculate_cost(new_alloc, cost_per_unit)
        return new_cost - old_cost


class ConvexOptimization(OptimizationAlgorithm):
    """Convex optimization using CVXPY"""
    
    def __init__(self):
        super().__init__("convex_optimization")
    
    def optimize(self, applications: List[ApplicationProfile], 
                constraints: ResourceConstraints) -> List[ResourceAllocation]:
        """
        Solve resource allocation as a convex optimization problem
        """
        try:
            n_apps = len(applications)
            
            # Decision variables
            cpu = cp.Variable(n_apps, pos=True)
            memory = cp.Variable(n_apps, pos=True)
            gpu = cp.Variable(n_apps, integer=True, pos=True)
            storage = cp.Variable(n_apps, pos=True)
            
            # Objective: maximize total utility
            utility_terms = []
            for i, app in enumerate(applications):
                # Linear utility function
                utility = (
                    app.utility_function.get("cpu", 0) * cpu[i] +
                    app.utility_function.get("memory", 0) * memory[i] +
                    app.utility_function.get("gpu", 0) * gpu[i] +
                    app.utility_function.get("storage", 0) * storage[i]
                )
                
                # Apply priority weighting
                utility_terms.append(app.priority * utility)
            
            objective = cp.Maximize(cp.sum(utility_terms))
            
            # Constraints
            constraints_list = [
                # Resource capacity constraints
                cp.sum(cpu) <= constraints.max_cpu,
                cp.sum(memory) <= constraints.max_memory,
                cp.sum(gpu) <= constraints.max_gpu,
                cp.sum(storage) <= constraints.max_storage,
                
                # Minimum resource constraints
                cpu >= constraints.min_cpu_per_app,
                memory >= constraints.min_memory_per_app,
                gpu >= 0,
                storage >= 1.0  # Minimum storage
            ]
            
            # Budget constraint if specified
            if constraints.max_budget:
                cost_terms = []
                for i, app in enumerate(applications):
                    cost_per_unit = app.cost_per_unit or {}
                    cost = (
                        cost_per_unit.get("cpu", 0.5) * cpu[i] +
                        cost_per_unit.get("memory", 0.3) * memory[i] +
                        cost_per_unit.get("gpu", 2.0) * gpu[i] +
                        cost_per_unit.get("storage", 0.1) * storage[i]
                    )
                    cost_terms.append(cost)
                
                constraints_list.append(cp.sum(cost_terms) <= constraints.max_budget)
            
            # SLA constraints
            for i, app in enumerate(applications):
                if app.sla_requirements:
                    if "min_cpu" in app.sla_requirements:
                        constraints_list.append(cpu[i] >= app.sla_requirements["min_cpu"])
                    if "min_memory" in app.sla_requirements:
                        constraints_list.append(memory[i] >= app.sla_requirements["min_memory"])
            
            # Solve the problem
            problem = cp.Problem(objective, constraints_list)
            problem.solve(solver=cp.ECOS_BB, verbose=False)
            
            if problem.status not in ["infeasible", "unbounded"]:
                # Extract solution
                allocations = []
                for i, app in enumerate(applications):
                    allocation = ResourceAllocation(
                        application_id=app.application_id,
                        cpu_cores=float(cpu.value[i]),
                        memory_gb=float(memory.value[i]),
                        gpu_count=int(gpu.value[i]) if gpu.value[i] is not None else 0,
                        storage_gb=float(storage.value[i]) if storage.value[i] is not None else 0,
                        estimated_cost=self.calculate_cost(
                            ResourceAllocation(
                                application_id=app.application_id,
                                cpu_cores=float(cpu.value[i]),
                                memory_gb=float(memory.value[i]),
                                gpu_count=int(gpu.value[i]) if gpu.value[i] is not None else 0,
                                storage_gb=float(storage.value[i]) if storage.value[i] is not None else 0
                            ),
                            app.cost_per_unit or {}
                        )
                    )
                    allocations.append(allocation)
                
                logger.info(f"Convex optimization completed successfully. Optimal value: {problem.value}")
                return allocations
            else:
                logger.error(f"Convex optimization failed: {problem.status}")
                # Fall back to greedy allocation
                greedy_algo = GreedyMarginalAllocation()
                return greedy_algo.optimize(applications, constraints)
                
        except Exception as e:
            logger.error(f"Error in convex optimization: {e}")
            # Fall back to greedy allocation
            greedy_algo = GreedyMarginalAllocation()
            return greedy_algo.optimize(applications, constraints)


class ReinforcementLearningOptimization(OptimizationAlgorithm):
    """Reinforcement Learning based optimization"""
    
    def __init__(self):
        super().__init__("reinforcement_learning")
        self.trained_models = {}  # Store trained models per application
    
    def optimize(self, applications: List[ApplicationProfile], 
                constraints: ResourceConstraints) -> List[ResourceAllocation]:
        """
        Use trained RL models to optimize resource allocation
        """
        try:
            allocations = []
            
            # Get available resources per application (equal distribution as starting point)
            n_apps = len(applications)
            base_cpu_per_app = constraints.max_cpu / n_apps
            base_memory_per_app = constraints.max_memory / n_apps
            base_gpu_per_app = constraints.max_gpu // n_apps
            base_storage_per_app = constraints.max_storage / n_apps
            
            for app in applications:
                # Use RL model if available, otherwise use heuristic
                if app.application_id in self.trained_models:
                    allocation = self._predict_with_rl_model(app, constraints)
                else:
                    # Heuristic allocation based on utility function coefficients
                    allocation = self._heuristic_allocation(
                        app, base_cpu_per_app, base_memory_per_app, 
                        base_gpu_per_app, base_storage_per_app
                    )
                
                allocations.append(allocation)
            
            # Adjust allocations to fit within constraints
            allocations = self._adjust_for_constraints(allocations, constraints)
            
            logger.info("RL-based optimization completed")
            return allocations
            
        except Exception as e:
            logger.error(f"Error in RL optimization: {e}")
            # Fall back to greedy allocation
            greedy_algo = GreedyMarginalAllocation()
            return greedy_algo.optimize(applications, constraints)
    
    def _predict_with_rl_model(self, app: ApplicationProfile, 
                              constraints: ResourceConstraints) -> ResourceAllocation:
        """Use trained RL model to predict allocation"""
        # This would use the actual trained RL model
        # For now, use a simplified heuristic
        return self._heuristic_allocation(
            app, 
            constraints.max_cpu / 4,  # Assume 4 apps
            constraints.max_memory / 4,
            constraints.max_gpu // 4,
            constraints.max_storage / 4
        )
    
    def _heuristic_allocation(self, app: ApplicationProfile, 
                            base_cpu: float, base_memory: float,
                            base_gpu: float, base_storage: float) -> ResourceAllocation:
        """Heuristic allocation based on utility function"""
        # Scale base allocation by utility function coefficients
        cpu_coeff = app.utility_function.get("cpu", 1.0)
        memory_coeff = app.utility_function.get("memory", 1.0)
        gpu_coeff = app.utility_function.get("gpu", 0.5)
        storage_coeff = app.utility_function.get("storage", 0.2)
        
        # Normalize coefficients
        total_coeff = cpu_coeff + memory_coeff + gpu_coeff + storage_coeff
        if total_coeff > 0:
            cpu_scale = cpu_coeff / total_coeff * 2  # Allow some amplification
            memory_scale = memory_coeff / total_coeff * 2
            gpu_scale = gpu_coeff / total_coeff * 2
            storage_scale = storage_coeff / total_coeff * 2
        else:
            cpu_scale = memory_scale = gpu_scale = storage_scale = 1.0
        
        allocation = ResourceAllocation(
            application_id=app.application_id,
            cpu_cores=max(0.5, base_cpu * cpu_scale),
            memory_gb=max(1.0, base_memory * memory_scale),
            gpu_count=max(0, int(base_gpu * gpu_scale)),
            storage_gb=max(10.0, base_storage * storage_scale)
        )
        
        allocation.estimated_cost = self.calculate_cost(allocation, app.cost_per_unit or {})
        return allocation
    
    def _adjust_for_constraints(self, allocations: List[ResourceAllocation], 
                              constraints: ResourceConstraints) -> List[ResourceAllocation]:
        """Adjust allocations to fit within resource constraints"""
        # Calculate total resource usage
        total_cpu = sum(alloc.cpu_cores for alloc in allocations)
        total_memory = sum(alloc.memory_gb for alloc in allocations)
        total_gpu = sum(alloc.gpu_count for alloc in allocations)
        total_storage = sum(alloc.storage_gb or 0 for alloc in allocations)
        
        # Scale down if over limits
        if total_cpu > constraints.max_cpu:
            scale_factor = constraints.max_cpu / total_cpu
            for alloc in allocations:
                alloc.cpu_cores = max(0.1, alloc.cpu_cores * scale_factor)
        
        if total_memory > constraints.max_memory:
            scale_factor = constraints.max_memory / total_memory
            for alloc in allocations:
                alloc.memory_gb = max(0.5, alloc.memory_gb * scale_factor)
        
        if total_gpu > constraints.max_gpu:
            # Reduce GPU allocation proportionally
            gpu_reduction_needed = total_gpu - constraints.max_gpu
            for alloc in allocations:
                if alloc.gpu_count > 0 and gpu_reduction_needed > 0:
                    reduction = min(alloc.gpu_count, gpu_reduction_needed)
                    alloc.gpu_count -= reduction
                    gpu_reduction_needed -= reduction
        
        if total_storage > constraints.max_storage:
            scale_factor = constraints.max_storage / total_storage
            for alloc in allocations:
                alloc.storage_gb = max(10.0, (alloc.storage_gb or 0) * scale_factor)
        
        return allocations


class OptimizationEngine:
    """Main optimization engine that coordinates different algorithms"""
    
    def __init__(self):
        self.algorithms = {
            OptimizationAlgorithm.GREEDY_MARGINAL: GreedyMarginalAllocation(),
            OptimizationAlgorithm.CONVEX_OPTIMIZATION: ConvexOptimization(),
            OptimizationAlgorithm.REINFORCEMENT_LEARNING: ReinforcementLearningOptimization()
        }
    
    async def optimize_allocation(self, request: OptimizationRequest) -> OptimizationResult:
        """Main optimization method"""
        start_time = datetime.utcnow()
        
        try:
            # Get application profiles
            app_profiles = await self._get_application_profiles(request.applications)
            
            # Create constraints
            constraints = ResourceConstraints(
                max_cpu=self._get_total_cpu_capacity(),
                max_memory=self._get_total_memory_capacity(),
                max_gpu=self._get_total_gpu_capacity(),
                max_storage=self._get_total_storage_capacity(),
                max_budget=request.total_budget,
                target_utilization=request.target_utilization or 0.8
            )
            
            # Apply any custom constraints
            if request.constraints:
                constraints = self._apply_custom_constraints(constraints, request.constraints)
            
            # Select and run optimization algorithm
            algorithm = self.algorithms[request.algorithm]
            allocations = algorithm.optimize(app_profiles, constraints)
            
            # Calculate total cost and savings
            total_cost = sum(alloc.estimated_cost or 0 for alloc in allocations)
            current_cost = await self._calculate_current_cost(request.applications)
            estimated_savings = max(0, current_cost - total_cost)
            
            # Calculate execution time
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            result = OptimizationResult(
                request_id=f"opt_{int(start_time.timestamp())}",
                allocations=allocations,
                total_cost=total_cost,
                estimated_savings=estimated_savings,
                algorithm_used=request.algorithm.value,
                execution_time_seconds=execution_time,
                timestamp=datetime.utcnow()
            )
            
            logger.info(f"Optimization completed: {len(allocations)} applications, "
                       f"${estimated_savings:.2f} estimated savings")
            
            return result
            
        except Exception as e:
            logger.error(f"Error in optimization: {e}")
            raise
    
    async def generate_recommendations(self, application_id: Optional[str] = None) -> List[AllocationRecommendation]:
        """Generate allocation recommendations"""
        try:
            if application_id:
                applications = [application_id]
            else:
                applications = await self._get_all_application_ids()
            
            recommendations = []
            
            for app_id in applications:
                # Get current allocation
                current_alloc = await self._get_current_allocation(app_id)
                
                # Get application profile
                app_profiles = await self._get_application_profiles([app_id])
                if not app_profiles:
                    continue
                
                app_profile = app_profiles[0]
                
                # Create constraints for single application optimization
                constraints = ResourceConstraints(
                    max_cpu=current_alloc.cpu_cores * 2,  # Allow 2x current allocation
                    max_memory=current_alloc.memory_gb * 2,
                    max_gpu=current_alloc.gpu_count + 2,
                    max_storage=(current_alloc.storage_gb or 0) * 1.5
                )
                
                # Run optimization
                greedy_algo = GreedyMarginalAllocation()
                optimized_allocations = greedy_algo.optimize([app_profile], constraints)
                
                if optimized_allocations:
                    recommended_alloc = optimized_allocations[0]
                    
                    # Calculate expected savings
                    current_cost = self.algorithms[OptimizationAlgorithm.GREEDY_MARGINAL].calculate_cost(
                        current_alloc, app_profile.cost_per_unit or {}
                    )
                    recommended_cost = recommended_alloc.estimated_cost or 0
                    expected_savings = max(0, current_cost - recommended_cost)
                    
                    # Calculate confidence score (simplified)
                    confidence_score = min(0.95, 0.7 + 0.25 * (expected_savings / max(current_cost, 1)))
                    
                    # Generate reasoning
                    reasoning = self._generate_reasoning(current_alloc, recommended_alloc)
                    
                    recommendation = AllocationRecommendation(
                        application_id=app_id,
                        current_allocation=current_alloc,
                        recommended_allocation=recommended_alloc,
                        expected_savings=expected_savings,
                        confidence_score=confidence_score,
                        reasoning=reasoning
                    )
                    
                    recommendations.append(recommendation)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            raise
    
    def _generate_reasoning(self, current: ResourceAllocation, 
                          recommended: ResourceAllocation) -> str:
        """Generate human-readable reasoning for recommendation"""
        changes = []
        
        if abs(recommended.cpu_cores - current.cpu_cores) > 0.1:
            direction = "increase" if recommended.cpu_cores > current.cpu_cores else "decrease"
            changes.append(f"{direction} CPU from {current.cpu_cores:.1f} to {recommended.cpu_cores:.1f} cores")
        
        if abs(recommended.memory_gb - current.memory_gb) > 0.5:
            direction = "increase" if recommended.memory_gb > current.memory_gb else "decrease"
            changes.append(f"{direction} memory from {current.memory_gb:.1f} to {recommended.memory_gb:.1f} GB")
        
        if recommended.gpu_count != current.gpu_count:
            direction = "increase" if recommended.gpu_count > current.gpu_count else "decrease"
            changes.append(f"{direction} GPU from {current.gpu_count} to {recommended.gpu_count} units")
        
        if changes:
            return f"Recommended to {', '.join(changes)} for optimal cost-performance ratio"
        else:
            return "Current allocation is already optimal"
    
    async def _get_application_profiles(self, application_ids: List[str]) -> List[ApplicationProfile]:
        """Get application profiles from database"""
        # This would query the database for application information
        # For now, return mock data
        profiles = []
        for app_id in application_ids:
            profile = ApplicationProfile(
                application_id=app_id,
                current_allocation=ResourceAllocation(
                    application_id=app_id,
                    cpu_cores=2.0,
                    memory_gb=8.0,
                    gpu_count=0,
                    storage_gb=100.0
                ),
                utility_function={
                    "cpu": 10.0,
                    "memory": 5.0,
                    "gpu": 15.0,
                    "storage": 0.5
                },
                priority=1.0,
                cost_per_unit={
                    "cpu": 0.5,
                    "memory": 0.3,
                    "gpu": 2.0,
                    "storage": 0.1
                }
            )
            profiles.append(profile)
        
        return profiles
    
    def _get_total_cpu_capacity(self) -> float:
        """Get total CPU capacity of the cluster"""
        return 64.0  # Mock value
    
    def _get_total_memory_capacity(self) -> float:
        """Get total memory capacity of the cluster"""
        return 256.0  # Mock value
    
    def _get_total_gpu_capacity(self) -> int:
        """Get total GPU capacity of the cluster"""
        return 8  # Mock value
    
    def _get_total_storage_capacity(self) -> float:
        """Get total storage capacity of the cluster"""
        return 10000.0  # Mock value
    
    def _apply_custom_constraints(self, constraints: ResourceConstraints, 
                                custom_constraints: Dict[str, Any]) -> ResourceConstraints:
        """Apply custom constraints from the request"""
        if "max_cpu_per_app" in custom_constraints:
            # This would modify the constraints based on custom requirements
            pass
        return constraints
    
    async def _calculate_current_cost(self, application_ids: List[str]) -> float:
        """Calculate current cost for applications"""
        # This would calculate the current cost based on current allocations
        return len(application_ids) * 50.0  # Mock value
    
    async def _get_all_application_ids(self) -> List[str]:
        """Get all application IDs"""
        # This would query the database for all applications
        return ["app1", "app2", "app3"]  # Mock data
    
    async def _get_current_allocation(self, application_id: str) -> ResourceAllocation:
        """Get current resource allocation for an application"""
        # This would query the database for current allocation
        return ResourceAllocation(
            application_id=application_id,
            cpu_cores=2.0,
            memory_gb=8.0,
            gpu_count=0,
            storage_gb=100.0,
            estimated_cost=50.0
        )
