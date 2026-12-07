"""
AquaGrid AI - Predictive Micro-Leakage Analytics Engine
Uses rolling statistical features and Isolation Forest for unsupervised anomaly detection.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib

class MicroLeakageDetector:
    def __init__(self, contamination: float = 0.02):
        # Standardize features so PSI, dB, and LPM contribute equally
        self.scaler = StandardScaler()
        # Isolation Forest isolates rare acoustic/pressure anomalies efficiently
        self.model = IsolationForest(
            n_estimators=150,
            contamination=contamination,
            random_state=42
        )

    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute rolling pressure gradients and acoustic-to-flow ratios."""
        df = df.sort_values("time").copy()
        # Sudden negative pressure gradient indicates downstream water loss
        df["pressure_delta"] = df["pressure_psi"].diff().fillna(0.0)
        # Rolling 5-sample acoustic variance captures turbulent micro-leak hiss
        df["acoustic_rolling_std"] = df["acoustic_db"].rolling(window=5, min_periods=1).std().fillna(0.0)
        # Ratio of acoustic energy to flow rate separates normal high usage from leaks
        df["acoustic_flow_ratio"] = df["acoustic_db"] / (df["flow_rate_lpm"] + 1e-5)

        feature_cols = [
            "pressure_psi", "acoustic_db", "flow_rate_lpm",
            "pressure_delta", "acoustic_rolling_std", "acoustic_flow_ratio"
        ]
        return df[feature_cols]

    def train(self, historical_df: pd.DataFrame, model_path: str = "leak_model.joblib") -> None:
        """Fit scaler and Isolation Forest on baseline healthy pipe telemetry."""
        features = self.engineer_features(historical_df)
        scaled = self.scaler.fit_transform(features)
        self.model.fit(scaled)
        joblib.dump({"scaler": self.scaler, "model": self.model}, model_path)
        print(f"[ML] Trained MicroLeakageDetector saved to {model_path}")

    def predict_anomalies(self, live_df: pd.DataFrame) -> pd.DataFrame:
        """Score incoming telemetry window and flag micro-leakage events."""
        features = self.engineer_features(live_df)
        scaled = self.scaler.transform(features)

        results = live_df.copy()
        # IsolationForest returns -1 for anomalies, 1 for normal operation
        results["is_micro_leak"] = self.model.predict(scaled) == -1
        # Lower decision_function scores indicate higher anomaly severity
        results["anomaly_score"] = -self.model.decision_function(scaled)
        return results

# Example execution on synthetic baseline + micro-leak injection
if __name__ == "__main__":
    rng = np.random.default_rng(42)
    baseline = pd.DataFrame({
        "time": pd.date_range("2026-12-07 10:00:00", periods=200, freq="s"),
        "pressure_psi": rng.normal(62.5, 0.5, 200),
        "acoustic_db": rng.normal(24.0, 1.2, 200),
        "flow_rate_lpm": rng.normal(118.0, 2.0, 200),
    })

    detector = MicroLeakageDetector()
    detector.train(baseline)

    # Simulate live window with a micro-leak at index 3
    live_window = baseline.iloc[-10:].copy()
    live_window.iloc[3, live_window.columns.get_loc("pressure_psi")] = 41.2
    live_window.iloc[3, live_window.columns.get_loc("acoustic_db")] = 78.4

    scored = detector.predict_anomalies(live_window)
    leaks = scored[scored["is_micro_leak"]]
    print(f"[ML] Detected {len(leaks)} micro-leakage event(s):\n{leaks[['time', 'pressure_psi', 'acoustic_db', 'anomaly_score']]}")