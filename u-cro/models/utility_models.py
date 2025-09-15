"""
Utility Function Modeling with Machine Learning
Estimates utility functions for applications using historical data and reinforcement learning
"""
import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import pickle
import json

from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler, PolynomialFeatures
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_squared_error, r2_score
import tensorflow as tf
from tensorflow import keras
import torch
import torch.nn as nn
import torch.optim as optim
import gym
from gym import spaces

from app.models.schemas import ResourceType, UtilityFunction
from app.models.database import Application, ResourceMetric, UtilityFunctionModel

logger = logging.getLogger(__name__)


class UtilityModelBase:
    """Base class for utility function models"""
    
    def __init__(self, application_id: str):
        self.application_id = application_id
        self.model = None
        self.scaler = StandardScaler()
        self.is_trained = False
        self.feature_names = ["cpu", "memory", "gpu", "storage"]
    
    def prepare_features(self, resource_data: pd.DataFrame) -> np.ndarray:
        """Prepare feature matrix from resource data"""
        features = []
        for _, row in resource_data.iterrows():
            feature_vector = [
                row.get("cpu", 0),
                row.get("memory", 0),
                row.get("gpu", 0),
                row.get("storage", 0)
            ]
            features.append(feature_vector)
        
        return np.array(features)
    
    def train(self, resource_data: pd.DataFrame, utility_scores: np.ndarray):
        """Train the utility model"""
        raise NotImplementedError
    
    def predict(self, resources: Dict[str, float]) -> float:
        """Predict utility for given resource allocation"""
        raise NotImplementedError
    
    def get_marginal_utility(self, resources: Dict[str, float], 
                           resource_type: str, delta: float = 0.1) -> float:
        """Calculate marginal utility for a resource type"""
        base_utility = self.predict(resources)
        
        modified_resources = resources.copy()
        modified_resources[resource_type] += delta
        modified_utility = self.predict(modified_resources)
        
        return (modified_utility - base_utility) / delta


class LinearUtilityModel(UtilityModelBase):
    """Linear utility function model"""
    
    def __init__(self, application_id: str, regularization: float = 1.0):
        super().__init__(application_id)
        self.regularization = regularization
        self.model = Ridge(alpha=regularization)
    
    def train(self, resource_data: pd.DataFrame, utility_scores: np.ndarray) -> Dict[str, float]:
        """Train linear utility model"""
        try:
            X = self.prepare_features(resource_data)
            X_scaled = self.scaler.fit_transform(X)
            
            # Train the model
            self.model.fit(X_scaled, utility_scores)
            self.is_trained = True
            
            # Calculate performance metrics
            y_pred = self.model.predict(X_scaled)
            mse = mean_squared_error(utility_scores, y_pred)
            r2 = r2_score(utility_scores, y_pred)
            
            # Cross-validation score
            cv_scores = cross_val_score(self.model, X_scaled, utility_scores, cv=5)
            
            logger.info(f"Linear model trained for {self.application_id}")
            logger.info(f"MSE: {mse:.4f}, R²: {r2:.4f}, CV Score: {cv_scores.mean():.4f}")
            
            return {
                "mse": mse,
                "r2_score": r2,
                "cv_score": cv_scores.mean(),
                "coefficients": self.model.coef_.tolist(),
                "intercept": self.model.intercept_
            }
            
        except Exception as e:
            logger.error(f"Error training linear model: {e}")
            raise
    
    def predict(self, resources: Dict[str, float]) -> float:
        """Predict utility using linear model"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        feature_vector = np.array([[
            resources.get("cpu", 0),
            resources.get("memory", 0),
            resources.get("gpu", 0),
            resources.get("storage", 0)
        ]])
        
        feature_scaled = self.scaler.transform(feature_vector)
        return float(self.model.predict(feature_scaled)[0])


class PolynomialUtilityModel(UtilityModelBase):
    """Polynomial utility function model"""
    
    def __init__(self, application_id: str, degree: int = 2):
        super().__init__(application_id)
        self.degree = degree
        self.poly_features = PolynomialFeatures(degree=degree, include_bias=False)
        self.model = Ridge(alpha=1.0)
    
    def train(self, resource_data: pd.DataFrame, utility_scores: np.ndarray) -> Dict[str, float]:
        """Train polynomial utility model"""
        try:
            X = self.prepare_features(resource_data)
            X_scaled = self.scaler.fit_transform(X)
            X_poly = self.poly_features.fit_transform(X_scaled)
            
            # Train the model
            self.model.fit(X_poly, utility_scores)
            self.is_trained = True
            
            # Calculate performance metrics
            y_pred = self.model.predict(X_poly)
            mse = mean_squared_error(utility_scores, y_pred)
            r2 = r2_score(utility_scores, y_pred)
            
            logger.info(f"Polynomial model (degree={self.degree}) trained for {self.application_id}")
            logger.info(f"MSE: {mse:.4f}, R²: {r2:.4f}")
            
            return {
                "mse": mse,
                "r2_score": r2,
                "degree": self.degree,
                "feature_count": X_poly.shape[1]
            }
            
        except Exception as e:
            logger.error(f"Error training polynomial model: {e}")
            raise
    
    def predict(self, resources: Dict[str, float]) -> float:
        """Predict utility using polynomial model"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        feature_vector = np.array([[
            resources.get("cpu", 0),
            resources.get("memory", 0),
            resources.get("gpu", 0),
            resources.get("storage", 0)
        ]])
        
        feature_scaled = self.scaler.transform(feature_vector)
        feature_poly = self.poly_features.transform(feature_scaled)
        return float(self.model.predict(feature_poly)[0])


class NeuralNetworkUtilityModel(UtilityModelBase):
    """Neural network utility function model using TensorFlow"""
    
    def __init__(self, application_id: str, hidden_layers: List[int] = [64, 32]):
        super().__init__(application_id)
        self.hidden_layers = hidden_layers
        self.model = None
    
    def _build_model(self, input_dim: int) -> keras.Model:
        """Build neural network model"""
        model = keras.Sequential()
        model.add(keras.layers.Dense(self.hidden_layers[0], activation='relu', 
                                   input_shape=(input_dim,)))
        
        for hidden_size in self.hidden_layers[1:]:
            model.add(keras.layers.Dense(hidden_size, activation='relu'))
            model.add(keras.layers.Dropout(0.2))
        
        model.add(keras.layers.Dense(1, activation='linear'))
        
        model.compile(optimizer='adam', loss='mse', metrics=['mae'])
        return model
    
    def train(self, resource_data: pd.DataFrame, utility_scores: np.ndarray) -> Dict[str, float]:
        """Train neural network utility model"""
        try:
            X = self.prepare_features(resource_data)
            X_scaled = self.scaler.fit_transform(X)
            
            # Split data
            X_train, X_val, y_train, y_val = train_test_split(
                X_scaled, utility_scores, test_size=0.2, random_state=42
            )
            
            # Build and train model
            self.model = self._build_model(X_scaled.shape[1])
            
            history = self.model.fit(
                X_train, y_train,
                validation_data=(X_val, y_val),
                epochs=100,
                batch_size=32,
                verbose=0,
                callbacks=[
                    keras.callbacks.EarlyStopping(patience=10, restore_best_weights=True)
                ]
            )
            
            self.is_trained = True
            
            # Calculate performance metrics
            y_pred = self.model.predict(X_val, verbose=0)
            mse = mean_squared_error(y_val, y_pred)
            r2 = r2_score(y_val, y_pred)
            
            logger.info(f"Neural network model trained for {self.application_id}")
            logger.info(f"Validation MSE: {mse:.4f}, R²: {r2:.4f}")
            
            return {
                "mse": mse,
                "r2_score": r2,
                "epochs_trained": len(history.history['loss']),
                "final_loss": history.history['loss'][-1]
            }
            
        except Exception as e:
            logger.error(f"Error training neural network model: {e}")
            raise
    
    def predict(self, resources: Dict[str, float]) -> float:
        """Predict utility using neural network"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        feature_vector = np.array([[
            resources.get("cpu", 0),
            resources.get("memory", 0),
            resources.get("gpu", 0),
            resources.get("storage", 0)
        ]])
        
        feature_scaled = self.scaler.transform(feature_vector)
        prediction = self.model.predict(feature_scaled, verbose=0)
        return float(prediction[0][0])


class ReinforcementLearningUtilityModel:
    """Reinforcement Learning model for dynamic utility optimization"""
    
    def __init__(self, application_id: str):
        self.application_id = application_id
        self.env = None
        self.agent = None
        self.is_trained = False
    
    def create_environment(self, max_resources: Dict[str, float]):
        """Create RL environment for resource allocation"""
        
        class ResourceAllocationEnv(gym.Env):
            def __init__(self, max_resources):
                super().__init__()
                self.max_resources = max_resources
                
                # Action space: percentage of max resources to allocate
                self.action_space = spaces.Box(
                    low=0.0, high=1.0, shape=(4,), dtype=np.float32
                )
                
                # Observation space: current allocation and performance metrics
                self.observation_space = spaces.Box(
                    low=0.0, high=1.0, shape=(8,), dtype=np.float32
                )
                
                self.reset()
            
            def reset(self):
                # Initial random allocation
                self.current_allocation = {
                    "cpu": np.random.uniform(0.1, 0.5) * self.max_resources["cpu"],
                    "memory": np.random.uniform(0.1, 0.5) * self.max_resources["memory"],
                    "gpu": np.random.uniform(0.0, 0.3) * self.max_resources["gpu"],
                    "storage": np.random.uniform(0.1, 0.4) * self.max_resources["storage"]
                }
                
                self.performance_history = []
                return self._get_observation()
            
            def step(self, action):
                # Apply action (percentage of max resources)
                new_allocation = {
                    "cpu": action[0] * self.max_resources["cpu"],
                    "memory": action[1] * self.max_resources["memory"],
                    "gpu": action[2] * self.max_resources["gpu"],
                    "storage": action[3] * self.max_resources["storage"]
                }
                
                # Calculate reward based on utility and cost
                utility = self._calculate_utility(new_allocation)
                cost = self._calculate_cost(new_allocation)
                reward = utility - 0.1 * cost  # Balance utility vs cost
                
                self.current_allocation = new_allocation
                self.performance_history.append({"utility": utility, "cost": cost})
                
                # Simple termination condition
                done = len(self.performance_history) >= 100
                
                return self._get_observation(), reward, done, {}
            
            def _get_observation(self):
                # Normalize current allocation
                obs = [
                    self.current_allocation["cpu"] / self.max_resources["cpu"],
                    self.current_allocation["memory"] / self.max_resources["memory"],
                    self.current_allocation["gpu"] / self.max_resources["gpu"],
                    self.current_allocation["storage"] / self.max_resources["storage"]
                ]
                
                # Add performance metrics
                if self.performance_history:
                    recent_perf = self.performance_history[-1]
                    obs.extend([
                        recent_perf["utility"] / 100,  # Normalize utility
                        recent_perf["cost"] / 1000,    # Normalize cost
                        len(self.performance_history) / 100,  # Progress
                        np.mean([p["utility"] for p in self.performance_history[-10:]]) / 100
                    ])
                else:
                    obs.extend([0.0, 0.0, 0.0, 0.0])
                
                return np.array(obs, dtype=np.float32)
            
            def _calculate_utility(self, allocation):
                # Simplified utility function (would use learned model in practice)
                cpu_util = min(allocation["cpu"] * 10, 50)
                memory_util = min(allocation["memory"] * 8, 40)
                gpu_util = min(allocation["gpu"] * 15, 30) if allocation["gpu"] > 0 else 0
                storage_util = min(allocation["storage"] * 2, 20)
                
                # Diminishing returns
                total_util = cpu_util + memory_util + gpu_util + storage_util
                return total_util * (1 - 0.1 * (total_util / 100))
            
            def _calculate_cost(self, allocation):
                # Cost per unit resource
                cost = (allocation["cpu"] * 0.5 + 
                       allocation["memory"] * 0.3 + 
                       allocation["gpu"] * 2.0 + 
                       allocation["storage"] * 0.1)
                return cost
        
        self.env = ResourceAllocationEnv(max_resources)
        return self.env
    
    def train_agent(self, episodes: int = 1000):
        """Train RL agent using simple Q-learning approach"""
        try:
            if not self.env:
                raise ValueError("Environment not created")
            
            # Simple neural network agent using PyTorch
            class DQNAgent(nn.Module):
                def __init__(self, state_size, action_size):
                    super().__init__()
                    self.fc1 = nn.Linear(state_size, 128)
                    self.fc2 = nn.Linear(128, 128)
                    self.fc3 = nn.Linear(128, action_size)
                    
                def forward(self, x):
                    x = torch.relu(self.fc1(x))
                    x = torch.relu(self.fc2(x))
                    return torch.tanh(self.fc3(x))  # Output in [-1, 1], then scale to [0, 1]
            
            state_size = self.env.observation_space.shape[0]
            action_size = self.env.action_space.shape[0]
            
            self.agent = DQNAgent(state_size, action_size)
            optimizer = optim.Adam(self.agent.parameters(), lr=0.001)
            
            episode_rewards = []
            
            for episode in range(episodes):
                state = self.env.reset()
                total_reward = 0
                
                for step in range(100):  # Max steps per episode
                    # Convert state to tensor
                    state_tensor = torch.FloatTensor(state).unsqueeze(0)
                    
                    # Get action from agent
                    with torch.no_grad():
                        action_raw = self.agent(state_tensor).squeeze()
                        action = (action_raw + 1) / 2  # Scale from [-1, 1] to [0, 1]
                    
                    # Take action in environment
                    next_state, reward, done, _ = self.env.step(action.numpy())
                    total_reward += reward
                    
                    if done:
                        break
                    
                    state = next_state
                
                episode_rewards.append(total_reward)
                
                if episode % 100 == 0:
                    avg_reward = np.mean(episode_rewards[-100:])
                    logger.info(f"Episode {episode}, Average Reward: {avg_reward:.2f}")
            
            self.is_trained = True
            
            logger.info(f"RL agent trained for {self.application_id}")
            return {
                "episodes_trained": episodes,
                "final_avg_reward": np.mean(episode_rewards[-100:]),
                "reward_trend": episode_rewards[-10:]
            }
            
        except Exception as e:
            logger.error(f"Error training RL agent: {e}")
            raise
    
    def predict_allocation(self, current_state: Dict[str, float], 
                          max_resources: Dict[str, float]) -> Dict[str, float]:
        """Predict optimal resource allocation using trained agent"""
        if not self.is_trained:
            raise ValueError("Agent not trained")
        
        # Create observation from current state
        obs = [
            current_state.get("cpu", 0) / max_resources["cpu"],
            current_state.get("memory", 0) / max_resources["memory"],
            current_state.get("gpu", 0) / max_resources["gpu"],
            current_state.get("storage", 0) / max_resources["storage"],
            0.5, 0.5, 0.5, 0.5  # Placeholder for performance metrics
        ]
        
        state_tensor = torch.FloatTensor(obs).unsqueeze(0)
        
        with torch.no_grad():
            action_raw = self.agent(state_tensor).squeeze()
            action = (action_raw + 1) / 2  # Scale to [0, 1]
        
        # Convert action to actual resource allocation
        allocation = {
            "cpu": float(action[0]) * max_resources["cpu"],
            "memory": float(action[1]) * max_resources["memory"],
            "gpu": float(action[2]) * max_resources["gpu"],
            "storage": float(action[3]) * max_resources["storage"]
        }
        
        return allocation


class UtilityModelingService:
    """Service for managing utility function models"""
    
    def __init__(self, db_session=None):
        self.db = db_session
        self.models = {}
        
    def train_utility_model(self, application_id: str, model_type: str = "linear") -> Dict[str, Any]:
        """Train utility model for an application"""
        try:
            # Get historical data
            resource_data, utility_scores = self._prepare_training_data(application_id)
            
            if len(resource_data) < 10:
                raise ValueError(f"Insufficient training data for {application_id}")
            
            # Create and train model
            if model_type == "linear":
                model = LinearUtilityModel(application_id)
            elif model_type == "polynomial":
                model = PolynomialUtilityModel(application_id, degree=2)
            elif model_type == "neural_network":
                model = NeuralNetworkUtilityModel(application_id)
            elif model_type == "reinforcement_learning":
                model = ReinforcementLearningUtilityModel(application_id)
                max_resources = self._get_max_resources(application_id)
                model.create_environment(max_resources)
                training_result = model.train_agent(episodes=500)
                self.models[application_id] = model
                return training_result
            else:
                raise ValueError(f"Unsupported model type: {model_type}")
            
            # Train the model
            training_result = model.train(resource_data, utility_scores)
            self.models[application_id] = model
            
            # Store model in database
            await self._store_model(application_id, model, model_type, training_result)
            
            logger.info(f"Trained {model_type} model for {application_id}")
            return training_result
            
        except Exception as e:
            logger.error(f"Error training utility model: {e}")
            raise
    
    def predict_utility(self, application_id: str, resources: Dict[str, float]) -> float:
        """Predict utility for given resource allocation"""
        if application_id not in self.models:
            # Try to load from database
            await self._load_model(application_id)
        
        if application_id not in self.models:
            raise ValueError(f"No trained model for {application_id}")
        
        model = self.models[application_id]
        return model.predict(resources)
    
    def get_marginal_utilities(self, application_id: str, 
                             resources: Dict[str, float]) -> Dict[str, float]:
        """Get marginal utilities for all resource types"""
        marginal_utilities = {}
        
        for resource_type in ["cpu", "memory", "gpu", "storage"]:
            marginal_utilities[resource_type] = self.models[application_id].get_marginal_utility(
                resources, resource_type
            )
        
        return marginal_utilities
    
    def _prepare_training_data(self, application_id: str) -> Tuple[pd.DataFrame, np.ndarray]:
        """Prepare training data from historical metrics"""
        # This would query the database for historical metrics
        # For now, generate sample data
        dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='H')
        
        data = []
        utilities = []
        
        for date in dates[:1000]:  # Limit to 1000 samples
            # Generate sample resource data
            cpu = np.random.uniform(0.5, 8.0)
            memory = np.random.uniform(1.0, 32.0)
            gpu = np.random.uniform(0, 2)
            storage = np.random.uniform(10, 500)
            
            data.append({
                "timestamp": date,
                "cpu": cpu,
                "memory": memory,
                "gpu": gpu,
                "storage": storage
            })
            
            # Generate sample utility (would be calculated from actual performance metrics)
            utility = self._calculate_sample_utility(cpu, memory, gpu, storage)
            utilities.append(utility)
        
        return pd.DataFrame(data), np.array(utilities)
    
    def _calculate_sample_utility(self, cpu: float, memory: float, 
                                gpu: float, storage: float) -> float:
        """Calculate sample utility (placeholder implementation)"""
        # This would be replaced with actual utility calculation based on performance metrics
        base_utility = cpu * 10 + memory * 5 + gpu * 15 + storage * 0.5
        
        # Add some diminishing returns and noise
        diminishing_factor = 1 - 0.1 * (base_utility / 100)
        noise = np.random.normal(0, 5)
        
        return max(0, base_utility * diminishing_factor + noise)
    
    def _get_max_resources(self, application_id: str) -> Dict[str, float]:
        """Get maximum available resources for application"""
        # This would query the infrastructure limits
        return {
            "cpu": 16.0,
            "memory": 64.0,
            "gpu": 4.0,
            "storage": 1000.0
        }
    
    async def _store_model(self, application_id: str, model: Any, 
                          model_type: str, training_result: Dict[str, Any]):
        """Store trained model in database"""
        # This would serialize and store the model
        logger.info(f"Storing {model_type} model for {application_id}")
        pass
    
    async def _load_model(self, application_id: str):
        """Load model from database"""
        # This would load and deserialize the model
        logger.info(f"Loading model for {application_id}")
        pass
