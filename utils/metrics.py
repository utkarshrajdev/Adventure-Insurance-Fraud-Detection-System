"""
metrics.py
==========
Evaluation metrics and live tracking for the fraud detection system.
"""

import numpy as np
import json
import time
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from sklearn.metrics import (
    recall_score, precision_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report,
    precision_recall_curve, roc_curve,
)


@dataclass
class EvaluationResult:
    """Complete evaluation metrics for a model checkpoint."""
    recall:       float
    precision:    float
    f1:           float
    auc_roc:      float
    auc_pr:       float
    accuracy:     float
    specificity:  float
    n_total:      int
    n_fraud:      int
    n_detected:   int
    n_false_pos:  int
    n_false_neg:  int
    threshold:    float
    latency_p50_ms: float = 0.0
    latency_p95_ms: float = 0.0
    latency_p99_ms: float = 0.0

    def passes_targets(self) -> bool:
        return self.recall >= 0.95 and self.precision >= 0.85

    def summary(self) -> str:
        status = "✅ TARGETS MET" if self.passes_targets() else "❌ TARGETS NOT MET"
        return (
            f"\n{'='*55}\n"
            f"EVALUATION SUMMARY — {status}\n"
            f"{'='*55}\n"
            f"  Recall      : {self.recall:.4f}  (target: ≥0.95)\n"
            f"  Precision   : {self.precision:.4f}  (target: ≥0.85)\n"
            f"  F1 Score    : {self.f1:.4f}\n"
            f"  AUC-ROC     : {self.auc_roc:.4f}\n"
            f"  AUC-PR      : {self.auc_pr:.4f}\n"
            f"  Accuracy    : {self.accuracy:.4f}\n"
            f"\n  Fraud detected  : {self.n_detected}/{self.n_fraud}\n"
            f"  False positives : {self.n_false_pos}\n"
            f"  False negatives : {self.n_false_neg}\n"
            f"\n  Latency P50 : {self.latency_p50_ms:.1f}ms\n"
            f"  Latency P95 : {self.latency_p95_ms:.1f}ms\n"
            f"  Latency P99 : {self.latency_p99_ms:.1f}ms\n"
            f"{'='*55}\n"
        )


def evaluate_model(
    y_true: np.ndarray,
    y_probs: np.ndarray,
    threshold: float = 0.5,
    latencies_ms: Optional[List[float]] = None,
) -> EvaluationResult:
    """
    Comprehensive model evaluation.

    Args:
        y_true:       True binary labels
        y_probs:      Predicted fraud probabilities
        threshold:    Classification threshold
        latencies_ms: List of per-claim inference latencies
    """
    y_pred = (y_probs >= threshold).astype(int)

    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())

    recall      = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    precision   = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    f1          = 2 * recall * precision / (recall + precision) if (recall + precision) > 0 else 0.0
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    accuracy    = (tp + tn) / len(y_true)

    try:
        auc_roc = roc_auc_score(y_true, y_probs)
    except Exception:
        auc_roc = 0.0

    try:
        p_curve, r_curve, _ = precision_recall_curve(y_true, y_probs)
        auc_pr = float(np.trapz(p_curve, r_curve))
    except Exception:
        auc_pr = 0.0

    # Latency percentiles
    lat = np.array(latencies_ms) if latencies_ms else np.array([0.0])
    p50 = float(np.percentile(lat, 50))
    p95 = float(np.percentile(lat, 95))
    p99 = float(np.percentile(lat, 99))

    return EvaluationResult(
        recall       = round(recall, 6),
        precision    = round(precision, 6),
        f1           = round(f1, 6),
        auc_roc      = round(auc_roc, 6),
        auc_pr       = round(auc_pr, 6),
        accuracy     = round(accuracy, 6),
        specificity  = round(specificity, 6),
        n_total      = len(y_true),
        n_fraud      = int(y_true.sum()),
        n_detected   = tp,
        n_false_pos  = fp,
        n_false_neg  = fn,
        threshold    = threshold,
        latency_p50_ms = p50,
        latency_p95_ms = p95,
        latency_p99_ms = p99,
    )


def find_optimal_threshold(
    y_true: np.ndarray,
    y_probs: np.ndarray,
    recall_min: float = 0.95,
    precision_min: float = 0.85,
) -> float:
    """Find the threshold that achieves recall_min while maximizing precision."""
    best_t = 0.5
    best_precision = 0.0

    for t in np.arange(0.05, 0.95, 0.01):
        preds = (y_probs >= t).astype(int)
        if preds.sum() == 0:
            continue
        r = recall_score(y_true, preds, zero_division=0)
        p = precision_score(y_true, preds, zero_division=0)
        if r >= recall_min and p > best_precision:
            best_precision = p
            best_t = t

    return best_t


class MetricsTracker:
    """Live metrics tracker for deployed inference service."""

    def __init__(self, window_size: int = 1000):
        self.window_size = window_size
        self.predictions: List[Dict] = []
        self.start_time  = time.time()

    def record(
        self,
        fraud_prob: float,
        latency_ms: float,
        claim_id:   str,
        true_label: Optional[int] = None,
    ):
        self.predictions.append({
            "claim_id":   claim_id,
            "fraud_prob": fraud_prob,
            "latency_ms": latency_ms,
            "timestamp":  time.time(),
            "true_label": true_label,
        })
        # Keep rolling window
        if len(self.predictions) > self.window_size:
            self.predictions = self.predictions[-self.window_size:]

    def get_summary(self) -> Dict:
        if not self.predictions:
            return {"status": "no_predictions"}

        latencies   = [p["latency_ms"] for p in self.predictions]
        fraud_probs = [p["fraud_prob"] for p in self.predictions]
        flagged     = sum(1 for p in fraud_probs if p >= 0.5)

        return {
            "total_predictions":      len(self.predictions),
            "flagged_as_fraud":        flagged,
            "flag_rate":              f"{flagged/len(self.predictions):.2%}",
            "latency_p50_ms":         round(np.percentile(latencies, 50), 2),
            "latency_p95_ms":         round(np.percentile(latencies, 95), 2),
            "latency_p99_ms":         round(np.percentile(latencies, 99), 2),
            "latency_max_ms":         round(max(latencies), 2),
            "latency_target_met":     np.percentile(latencies, 95) < 100,
            "avg_fraud_probability":  round(np.mean(fraud_probs), 4),
            "uptime_seconds":         round(time.time() - self.start_time),
        }
