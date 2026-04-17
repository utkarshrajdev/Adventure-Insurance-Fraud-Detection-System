"""
meta_learner.py
===============
Bayesian-Optimized XGBoost meta-learner that fuses embeddings from all
four base models into a single fraud probability score.

Fusion vector: V_final = [E_visual (512) | E_text (768) | E_telemetry (256) | E_tabular (128)]
Total dimensions: 1664 (base embeddings) + auxiliary signals = up to 2,988

Bayesian optimization uses Optuna to find optimal XGBoost hyperparameters
by maximizing recall (primary metric) while maintaining precision > 85%.
"""

import yaml
import json
import os
import numpy as np
import joblib
from pathlib import Path
from typing import Dict, Optional, Tuple, List

import xgboost as xgb
import optuna
from optuna.samplers import TPESampler
from sklearn.metrics import recall_score, precision_score, roc_auc_score, f1_score
from sklearn.model_selection import StratifiedKFold

# ── Config ───────────────────────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent.parent / "config" / "config.yaml"
with open(CONFIG_PATH) as f:
    CFG = yaml.safe_load(f)

MCFG        = CFG["meta_learner"]
MODELS_DIR  = Path(CFG["paths"]["models_dir"])
TARGET_RECALL    = 0.95
TARGET_PRECISION = 0.85


# ─────────────────────────────────────────────────────────────────────────────
# EMBEDDING FUSION
# ─────────────────────────────────────────────────────────────────────────────

def fuse_embeddings(
    e_visual:    np.ndarray,   # (N, 512)
    e_text:      np.ndarray,   # (N, 768)
    e_telemetry: np.ndarray,   # (N, 256)
    e_tabular:   np.ndarray,   # (N, 128)
    aux_features: Optional[np.ndarray] = None,  # (N, K) optional extra signals
) -> np.ndarray:
    """
    Concatenate all embeddings into the fusion vector V_final.

    V_final = [E_visual | E_text | E_telemetry | E_tabular | aux_features]
    Shape: (N, 1664+) depending on aux_features
    """
    parts = [e_visual, e_text, e_telemetry, e_tabular]
    if aux_features is not None:
        parts.append(aux_features)

    v_final = np.concatenate(parts, axis=1)
    return v_final.astype(np.float32)


# ─────────────────────────────────────────────────────────────────────────────
# BAYESIAN OPTIMIZATION OBJECTIVE
# ─────────────────────────────────────────────────────────────────────────────

class MetaLearnerObjective:
    """
    Optuna objective for Bayesian hyperparameter optimization of XGBoost.
    Optimizes: maximize recall subject to precision >= 0.85
    """

    def __init__(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        n_folds: int = 3,
    ):
        self.X_train = X_train
        self.y_train = y_train
        self.n_folds = n_folds
        self.cv      = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=42)

    def __call__(self, trial: optuna.Trial) -> float:
        # Hyperparameter search space (from config)
        params = {
            "max_depth":        trial.suggest_int("max_depth", 3, 10),
            "learning_rate":    trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "n_estimators":     trial.suggest_int("n_estimators", 100, 1000),
            "subsample":        trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
            "min_child_weight": trial.suggest_int("min_child_weight", 1, 10),
            "reg_alpha":        trial.suggest_float("reg_alpha", 1e-8, 1.0, log=True),
            "reg_lambda":       trial.suggest_float("reg_lambda", 1e-8, 1.0, log=True),
            "scale_pos_weight": MCFG["xgboost_params"]["scale_pos_weight"],
            "objective":        "binary:logistic",
            "eval_metric":      "aucpr",
            "tree_method":      "hist",
            "random_state":     42,
            "n_jobs":           -1,
        }

        recalls    = []
        precisions = []

        for fold, (train_idx, val_idx) in enumerate(
            self.cv.split(self.X_train, self.y_train)
        ):
            X_tr, X_val = self.X_train[train_idx], self.X_train[val_idx]
            y_tr, y_val = self.y_train[train_idx], self.y_train[val_idx]

            model = xgb.XGBClassifier(**params, verbosity=0)
            model.fit(
                X_tr, y_tr,
                eval_set=[(X_val, y_val)],
                early_stopping_rounds=50,
                verbose=False,
            )

            probs = model.predict_proba(X_val)[:, 1]
            # Find threshold that maximizes recall while maintaining precision
            threshold = self._find_optimal_threshold(y_val, probs)
            preds     = (probs >= threshold).astype(int)

            recalls.append(recall_score(y_val, preds, zero_division=0))
            precisions.append(precision_score(y_val, preds, zero_division=0))

        mean_recall    = np.mean(recalls)
        mean_precision = np.mean(precisions)

        # Penalize if precision falls below threshold
        if mean_precision < TARGET_PRECISION:
            return mean_recall - 10 * (TARGET_PRECISION - mean_precision)

        return mean_recall

    @staticmethod
    def _find_optimal_threshold(
        y_true: np.ndarray,
        probs: np.ndarray,
        precision_min: float = TARGET_PRECISION,
    ) -> float:
        """Find threshold maximizing recall subject to minimum precision."""
        best_threshold = 0.5
        best_recall    = 0.0

        for t in np.arange(0.1, 0.9, 0.01):
            preds = (probs >= t).astype(int)
            if preds.sum() == 0:
                continue
            p = precision_score(y_true, preds, zero_division=0)
            r = recall_score(y_true, preds, zero_division=0)
            if p >= precision_min and r > best_recall:
                best_recall    = r
                best_threshold = t

        return best_threshold


# ─────────────────────────────────────────────────────────────────────────────
# META-LEARNER CLASS
# ─────────────────────────────────────────────────────────────────────────────

class MetaLearner:
    """
    Bayesian-Optimized XGBoost meta-learner for fraud detection ensemble.

    Usage:
        meta = MetaLearner()
        meta.optimize(X_train, y_train, n_trials=100)
        meta.fit(X_train, y_train)
        results = meta.predict(X_test, y_test)
        meta.save("models/saved/meta_learner.pkl")
    """

    def __init__(self):
        self.model     = None
        self.threshold = 0.5
        self.best_params: Optional[Dict] = None
        self.study: Optional[optuna.Study] = None

    def optimize(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        n_trials: int  = MCFG["bayes_opt"]["n_trials"],
        timeout: int   = 3600,  # 1 hour max
        show_progress: bool = True,
    ) -> Dict:
        """
        Run Bayesian hyperparameter optimization with Optuna.

        Returns best hyperparameters found.
        """
        print(f"🔍 Starting Bayesian optimization ({n_trials} trials)...")

        optuna.logging.set_verbosity(
            optuna.logging.INFO if show_progress else optuna.logging.WARNING
        )

        sampler   = TPESampler(seed=42, n_startup_trials=MCFG["bayes_opt"]["n_startup_trials"])
        self.study = optuna.create_study(
            direction="maximize",
            sampler=sampler,
            study_name="fraud_meta_learner",
        )

        objective = MetaLearnerObjective(X_train, y_train)
        self.study.optimize(objective, n_trials=n_trials, timeout=timeout,
                            show_progress_bar=show_progress)

        self.best_params = self.study.best_params
        print(f"\n✅ Optimization complete!")
        print(f"   Best recall : {self.study.best_value:.4f}")
        print(f"   Best params : {json.dumps(self.best_params, indent=4)}")

        return self.best_params

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val:   Optional[np.ndarray] = None,
        y_val:   Optional[np.ndarray] = None,
    ) -> "MetaLearner":
        """Train final XGBoost model with best (or default) params."""
        params = self.best_params or {
            "max_depth": 6,
            "learning_rate": 0.05,
            "n_estimators": 500,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "min_child_weight": 3,
            "scale_pos_weight": MCFG["xgboost_params"]["scale_pos_weight"],
        }

        params.update({
            "objective":   "binary:logistic",
            "eval_metric": "aucpr",
            "tree_method": "hist",
            "random_state": 42,
            "n_jobs": -1,
        })

        print(f"🏋️  Training final XGBoost meta-learner...")
        self.model = xgb.XGBClassifier(**params, verbosity=1)

        eval_set = [(X_val, y_val)] if X_val is not None else None
        self.model.fit(
            X_train, y_train,
            eval_set=eval_set,
            early_stopping_rounds=50 if eval_set else None,
            verbose=100,
        )

        # Find optimal threshold on validation set
        if X_val is not None:
            probs = self.model.predict_proba(X_val)[:, 1]
            self.threshold = MetaLearnerObjective._find_optimal_threshold(y_val, probs)
            print(f"   Optimal decision threshold: {self.threshold:.3f}")

        return self

    def predict(
        self,
        X: np.ndarray,
        y: Optional[np.ndarray] = None,
        threshold: Optional[float] = None,
    ) -> Dict:
        """
        Predict fraud probability and class labels.

        Returns dict with:
            probs:     (N,) fraud probability
            labels:    (N,) binary predictions
            metrics:   dict of evaluation metrics (if y provided)
        """
        assert self.model is not None, "Model not trained. Call fit() first."

        t     = threshold or self.threshold
        probs = self.model.predict_proba(X)[:, 1]
        preds = (probs >= t).astype(int)

        result = {"probs": probs, "labels": preds, "threshold": t}

        if y is not None:
            result["metrics"] = {
                "recall":    recall_score(y, preds, zero_division=0),
                "precision": precision_score(y, preds, zero_division=0),
                "f1":        f1_score(y, preds, zero_division=0),
                "auc_roc":   roc_auc_score(y, probs),
                "n_fraud_detected": int(preds[y == 1].sum()),
                "n_fraud_total":    int(y.sum()),
                "n_false_positives": int(preds[y == 0].sum()),
            }
            m = result["metrics"]
            print(f"\n📈 Meta-Learner Evaluation:")
            print(f"   Recall    : {m['recall']:.4f}  (target: >{TARGET_RECALL})")
            print(f"   Precision : {m['precision']:.4f}  (target: >{TARGET_PRECISION})")
            print(f"   F1        : {m['f1']:.4f}")
            print(f"   AUC-ROC   : {m['auc_roc']:.4f}")
            print(f"   Detected  : {m['n_fraud_detected']}/{m['n_fraud_total']} fraudulent claims")
            print(f"   False +ve : {m['n_false_positives']}")

            if m["recall"] >= TARGET_RECALL:
                print(f"   ✅ Recall target MET!")
            else:
                print(f"   ❌ Recall target NOT met — consider lowering threshold")

        return result

    def get_feature_importance(self, top_k: int = 30) -> Dict:
        """Return top-k most important embedding dimensions."""
        assert self.model is not None
        importances = self.model.feature_importances_
        top_indices = np.argsort(importances)[::-1][:top_k]
        return {
            "indices":     top_indices.tolist(),
            "importances": importances[top_indices].tolist(),
        }

    def save(self, path: Optional[str] = None) -> str:
        """Save model, threshold, and params."""
        if path is None:
            MODELS_DIR.mkdir(parents=True, exist_ok=True)
            path = str(MODELS_DIR / "meta_learner.pkl")

        joblib.dump({
            "model":       self.model,
            "threshold":   self.threshold,
            "best_params": self.best_params,
        }, path)
        print(f"💾 Meta-learner saved → {path}")
        return path

    @classmethod
    def load(cls, path: str) -> "MetaLearner":
        """Load saved meta-learner."""
        obj = cls()
        data = joblib.load(path)
        obj.model       = data["model"]
        obj.threshold   = data["threshold"]
        obj.best_params = data["best_params"]
        print(f"📂 Meta-learner loaded from {path}")
        return obj


if __name__ == "__main__":
    print("🧠 MetaLearner Smoke Test")

    # Simulate embedding fusion (random data)
    N = 1000
    e_visual    = np.random.randn(N, 512).astype(np.float32)
    e_text      = np.random.randn(N, 768).astype(np.float32)
    e_telemetry = np.random.randn(N, 256).astype(np.float32)
    e_tabular   = np.random.randn(N, 128).astype(np.float32)
    labels      = np.random.randint(0, 2, N)

    X = fuse_embeddings(e_visual, e_text, e_telemetry, e_tabular)
    print(f"   Fusion vector shape: {X.shape}")   # (1000, 1664)

    split       = int(0.8 * N)
    X_tr, X_te  = X[:split], X[split:]
    y_tr, y_te  = labels[:split], labels[split:]

    # Quick fit (no Bayesian opt for smoke test)
    meta = MetaLearner()
    meta.fit(X_tr, y_tr, X_te, y_te)
    results = meta.predict(X_te, y_te)
    print("   ✅ MetaLearner smoke test passed")
