from sklearn.ensemble import IsolationForest
import numpy as np

# Global model instance (trained once, reused)
_anomaly_model = None


def _initialize_model():
    """Initialize the anomaly detection model once."""
    global _anomaly_model
    if _anomaly_model is None:
        training_data = np.array([
            [0.50, 0.050, 0.100],
            [0.60, 0.060, 0.120],
            [0.55, 0.055, 0.110],
            [0.52, 0.052, 0.105],
            [0.58, 0.058, 0.115],
            [0.53, 0.053, 0.106],
            [0.57, 0.057, 0.114],
            [0.51, 0.051, 0.102],
            [0.56, 0.056, 0.112],
            [0.54, 0.054, 0.108],
        ])
        _anomaly_model = IsolationForest(contamination=0.1, random_state=42)
        _anomaly_model.fit(training_data)
    return _anomaly_model

def check_anomaly(production, coal, diesel, electricity, total_emissions):
    try:
        # Validate inputs
        if production <= 0:
            return {
                "is_anomaly": True,
                "anomaly_score": 0.0,
                "risk_level": "HIGH RISK",
                "message": "Invalid data: production must be positive."
            }
        
        if any(x < 0 for x in [coal, diesel, electricity, total_emissions]):
            return {
                "is_anomaly": True,
                "anomaly_score": 0.0,
                "risk_level": "HIGH RISK",
                "message": "Invalid data: negative values not allowed."
            }
        
        intensity = total_emissions / production
        fuel_ratio = (coal + diesel) / production
        elec_ratio = electricity / production
        data = np.array([[intensity, fuel_ratio, elec_ratio]])
        
        model = _initialize_model()
        prediction = model.predict(data)
        score = model.score_samples(data)[0]
        is_anomaly = prediction[0] == -1
        
        return {
            "is_anomaly": is_anomaly,
            "anomaly_score": round(float(score), 4),
            "risk_level": "HIGH RISK" if is_anomaly else "LOW RISK — Auto Cleared",
            "message": "Suspicious data detected. Manual verification required." if is_anomaly else "Data normal. Auto-cleared by AI."
        }
    except Exception as e:
        return {
            "is_anomaly": True,
            "anomaly_score": 0.0,
            "risk_level": "HIGH RISK",
            "message": f"Error: {str(e)}"
        }