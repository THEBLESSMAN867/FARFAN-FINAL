"""
Predictive system for forecasting and trend analysis
"""

from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
import json
from pathlib import Path


@dataclass
class PredictionResult:
    """Result of a prediction operation"""
    prediction: Union[float, int, str, Dict[str, Any]]
    confidence: float
    model_used: str
    timestamp: datetime
    features_used: List[str]
    metadata: Dict[str, Any]


@dataclass
class TimeSeriesData:
    """Time series data point"""
    timestamp: datetime
    value: Union[float, int]
    features: Dict[str, Any] = None


class PredictiveModel(ABC):
    """Abstract base class for predictive models"""
    
    @abstractmethod
    def train(self, training_data: List[Dict[str, Any]]) -> None:
        """Train the model with data"""
        pass
    
    @abstractmethod
    def predict(self, input_data: Dict[str, Any]) -> PredictionResult:
        """Make prediction on input data"""
        pass
    
    @abstractmethod
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance scores"""
        pass


class SimpleRegressionModel(PredictiveModel):
    """Simple regression model for basic predictions"""
    
    def __init__(self, model_name: str = "simple_regression"):
        self.model_name = model_name
        self.coefficients = {}
        self.intercept = 0.0
        self.feature_names = []
        self.is_trained = False
    
    def train(self, training_data: List[Dict[str, Any]]) -> None:
        """Train simple regression model (placeholder implementation)"""
        if not training_data:
            return
        
        # Extract features and target
        first_sample = training_data[0]
        target_key = "target"
        self.feature_names = [k for k in first_sample.keys() if k != target_key]
        
        # Simple mean-based coefficients (placeholder)
        feature_sums = {name: 0.0 for name in self.feature_names}
        target_sum = 0.0
        
        for sample in training_data:
            for feature in self.feature_names:
                if feature in sample:
                    feature_sums[feature] += float(sample[feature])
            if target_key in sample:
                target_sum += float(sample[target_key])
        
        n_samples = len(training_data)
        if n_samples > 0:
            for feature in self.feature_names:
                self.coefficients[feature] = feature_sums[feature] / (n_samples * 100)  # Simple scaling
            self.intercept = target_sum / n_samples
        
        self.is_trained = True
    
    def predict(self, input_data: Dict[str, Any]) -> PredictionResult:
        """Make prediction using trained model"""
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions")
        
        prediction = self.intercept
        features_used = []
        
        for feature, coefficient in self.coefficients.items():
            if feature in input_data:
                prediction += coefficient * float(input_data[feature])
                features_used.append(feature)
        
        # Simple confidence based on feature coverage
        confidence = len(features_used) / max(1, len(self.feature_names))
        
        return PredictionResult(
            prediction=prediction,
            confidence=confidence,
            model_used=self.model_name,
            timestamp=datetime.now(),
            features_used=features_used,
            metadata={"coefficients": self.coefficients, "intercept": self.intercept}
        )
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance based on coefficient magnitude"""
        if not self.is_trained:
            return {}
        
        total_magnitude = sum(abs(coef) for coef in self.coefficients.values())
        if total_magnitude == 0:
            return {feature: 0.0 for feature in self.coefficients.keys()}
        
        return {
            feature: abs(coef) / total_magnitude 
            for feature, coef in self.coefficients.items()
        }


class TrendAnalyzer:
    """Analyzer for trend detection in time series data"""
    
    def analyze_trend(self, data: List[TimeSeriesData]) -> Dict[str, Any]:
        """Analyze trend in time series data"""
        if len(data) < 2:
            return {"trend": "insufficient_data", "slope": 0, "direction": "unknown"}
        
        # Sort by timestamp
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        
        # Calculate simple slope
        first_point = sorted_data[0]
        last_point = sorted_data[-1]
        
        time_diff = (last_point.timestamp - first_point.timestamp).total_seconds()
        if time_diff == 0:
            return {"trend": "no_change", "slope": 0, "direction": "flat"}
        
        value_diff = last_point.value - first_point.value
        slope = value_diff / time_diff
        
        # Determine trend direction
        if abs(slope) < 1e-6:
            direction = "flat"
            trend = "stable"
        elif slope > 0:
            direction = "increasing"
            trend = "upward"
        else:
            direction = "decreasing" 
            trend = "downward"
        
        # Calculate volatility
        values = [point.value for point in sorted_data]
        mean_value = sum(values) / len(values)
        variance = sum((v - mean_value) ** 2 for v in values) / len(values)
        volatility = variance ** 0.5
        
        return {
            "trend": trend,
            "slope": slope,
            "direction": direction,
            "volatility": volatility,
            "start_value": first_point.value,
            "end_value": last_point.value,
            "change_percent": (value_diff / first_point.value * 100) if first_point.value != 0 else 0
        }


class ForecastingEngine:
    """Engine for generating forecasts"""
    
    def __init__(self, model: PredictiveModel = None):
        self.model = model or SimpleRegressionModel()
        self.trend_analyzer = TrendAnalyzer()
    
    def train_model(self, training_data: List[Dict[str, Any]]) -> None:
        """Train the forecasting model"""
        self.model.train(training_data)
    
    def generate_forecast(self, 
                         input_data: Dict[str, Any],
                         forecast_periods: int = 1,
                         confidence_interval: float = 0.95) -> List[PredictionResult]:
        """Generate forecast for specified periods"""
        forecasts = []
        current_data = input_data.copy()
        
        for period in range(forecast_periods):
            prediction = self.model.predict(current_data)
            
            # Adjust confidence for longer forecasts
            adjusted_confidence = prediction.confidence * (0.9 ** period)
            prediction.confidence = max(0.1, adjusted_confidence)
            
            forecasts.append(prediction)
            
            # Update current_data for next period (simple approach)
            if isinstance(prediction.prediction, (int, float)):
                current_data["previous_value"] = prediction.prediction
        
        return forecasts
    
    def analyze_historical_performance(self, 
                                     historical_data: List[TimeSeriesData]) -> Dict[str, Any]:
        """Analyze historical performance trends"""
        trend_analysis = self.trend_analyzer.analyze_trend(historical_data)
        
        # Additional metrics
        values = [point.value for point in historical_data]
        if values:
            mean_val = sum(values) / len(values)
            max_val = max(values)
            min_val = min(values)
            
            trend_analysis.update({
                "mean_value": mean_val,
                "max_value": max_val,
                "min_value": min_val,
                "range": max_val - min_val,
                "data_points": len(values)
            })
        
        return trend_analysis


class PredictiveSystem:
    """Main predictive system class"""
    
    def __init__(self, 
                 forecasting_engine: ForecastingEngine = None,
                 model_storage_path: Optional[Path] = None):
        self.forecasting_engine = forecasting_engine or ForecastingEngine()
        self.model_storage_path = model_storage_path or Path("./models")
        self.model_storage_path.mkdir(parents=True, exist_ok=True)
    
    def train_system(self, training_datasets: Dict[str, List[Dict[str, Any]]]) -> None:
        """Train the predictive system with multiple datasets"""
        for dataset_name, data in training_datasets.items():
            print(f"Training on dataset: {dataset_name}")
            self.forecasting_engine.train_model(data)
    
    def predict(self, 
                input_data: Dict[str, Any],
                model_name: str = "default") -> PredictionResult:
        """Make a single prediction"""
        return self.forecasting_engine.model.predict(input_data)
    
    def forecast(self, 
                input_data: Dict[str, Any],
                periods: int = 1,
                model_name: str = "default") -> List[PredictionResult]:
        """Generate multi-period forecast"""
        return self.forecasting_engine.generate_forecast(input_data, periods)
    
    def analyze_trends(self, 
                      time_series_data: List[TimeSeriesData]) -> Dict[str, Any]:
        """Analyze trends in time series data"""
        return self.forecasting_engine.analyze_historical_performance(time_series_data)
    
    def save_model(self, model_name: str) -> None:
        """Save trained model to disk"""
        model_file = self.model_storage_path / f"{model_name}.json"
        
        model_data = {
            "model_type": type(self.forecasting_engine.model).__name__,
            "model_name": model_name,
            "trained_at": datetime.now().isoformat(),
            "model_state": {
                "coefficients": getattr(self.forecasting_engine.model, "coefficients", {}),
                "intercept": getattr(self.forecasting_engine.model, "intercept", 0),
                "feature_names": getattr(self.forecasting_engine.model, "feature_names", []),
                "is_trained": getattr(self.forecasting_engine.model, "is_trained", False)
            }
        }
        
        with open(model_file, 'w') as f:
            json.dump(model_data, f, indent=2)
    
    def load_model(self, model_name: str) -> bool:
        """Load trained model from disk"""
        model_file = self.model_storage_path / f"{model_name}.json"
        
        if not model_file.exists():
            return False
        
        try:
            with open(model_file, 'r') as f:
                model_data = json.load(f)
            
            model_state = model_data["model_state"]
            
            # Restore model state
            if hasattr(self.forecasting_engine.model, "coefficients"):
                self.forecasting_engine.model.coefficients = model_state.get("coefficients", {})
            if hasattr(self.forecasting_engine.model, "intercept"):
                self.forecasting_engine.model.intercept = model_state.get("intercept", 0)
            if hasattr(self.forecasting_engine.model, "feature_names"):
                self.forecasting_engine.model.feature_names = model_state.get("feature_names", [])
            if hasattr(self.forecasting_engine.model, "is_trained"):
                self.forecasting_engine.model.is_trained = model_state.get("is_trained", False)
            
            return True
        except Exception as e:
            print(f"Error loading model {model_name}: {e}")
            return False


# Default system instance
default_predictive_system = PredictiveSystem()

__all__ = [
    "PredictionResult",
    "TimeSeriesData",
    "PredictiveModel",
    "SimpleRegressionModel",
    "TrendAnalyzer",
    "ForecastingEngine", 
    "PredictiveSystem",
    "default_predictive_system"
]