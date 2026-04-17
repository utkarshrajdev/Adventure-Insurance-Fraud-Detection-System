"""
train.py
========
Main training script for the fraud detection ensemble.

Modes:
  --mode base    : Train all four base models individually
  --mode meta    : Extract embeddings from trained base models and train XGBoost meta-learner
  --mode full    : Run base + meta in sequence
  --mode single  : Train a specific model (--model visual|text|telemetry|tabular)

Usage:
  python train.py --mode base
  python train.py --mode meta
  python train.py --mode full --epochs 20
"""

import argparse
import time
import yaml
import json
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import CosineAnnealingLR
from pathlib import Path
from typing import Dict, Optional, Tuple
from tqdm import tqdm

# ── Config ───────────────────────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent / "config" / "config.yaml"
with open(CONFIG_PATH) as f:
    CFG = yaml.safe_load(f)

SEED       = CFG["project"]["seed"]
MODELS_DIR = Path(CFG["paths"]["models_dir"])
MODELS_DIR.mkdir(parents=True, exist_ok=True)

torch.manual_seed(SEED)
np.random.seed(SEED)

# Detect device
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"🖥️  Device: {DEVICE}")


# ─────────────────────────────────────────────────────────────────────────────
# LOSS FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

class FocalLoss(nn.Module):
    """
    Focal Loss for handling class imbalance in fraud detection.
    Focuses training on hard-to-classify examples (reduces easy negative contribution).

    FL(p) = -alpha * (1 - p)^gamma * log(p)
    """
    def __init__(self, alpha: float = 0.25, gamma: float = 2.0, reduction: str = "mean"):
        super().__init__()
        self.alpha     = alpha
        self.gamma     = gamma
        self.reduction = reduction
        self.ce        = nn.CrossEntropyLoss(reduction="none")

    def forward(self, inputs: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        ce_loss = self.ce(inputs, targets)
        pt      = torch.exp(-ce_loss)
        focal   = self.alpha * (1 - pt) ** self.gamma * ce_loss

        if self.reduction == "mean":
            return focal.mean()
        elif self.reduction == "sum":
            return focal.sum()
        return focal


# ─────────────────────────────────────────────────────────────────────────────
# TRAINING LOOP
# ─────────────────────────────────────────────────────────────────────────────

class ModelTrainer:
    """Generic trainer for base deep learning models."""

    def __init__(
        self,
        model: nn.Module,
        model_name: str,
        learning_rate: float,
        epochs: int,
        device: str = DEVICE,
        use_focal_loss: bool = True,
    ):
        self.model      = model.to(device)
        self.model_name = model_name
        self.device     = device
        self.epochs     = epochs

        self.criterion = FocalLoss(alpha=0.75, gamma=2.0) if use_focal_loss \
                         else nn.CrossEntropyLoss()
        self.optimizer = optim.AdamW(
            filter(lambda p: p.requires_grad, model.parameters()),
            lr=learning_rate, weight_decay=1e-4
        )
        self.scheduler = CosineAnnealingLR(self.optimizer, T_max=epochs, eta_min=1e-6)

        self.history = {
            "train_loss": [], "val_loss": [],
            "train_recall": [], "val_recall": [],
            "train_precision": [], "val_precision": [],
        }

    def train_epoch(self, dataloader, modality_keys: Dict) -> Dict:
        """Train for one epoch. Returns metrics dict."""
        self.model.train()
        total_loss, all_preds, all_labels = 0.0, [], []

        for batch in tqdm(dataloader, desc=f"  Train", leave=False):
            # Extract modality-specific inputs
            inputs = {k: batch[k].to(self.device) for k in modality_keys if k in batch}
            labels = batch["label"].to(self.device)

            self.optimizer.zero_grad()

            # Forward pass (different models have different signatures)
            out    = self._forward(inputs)
            logits = out["logits"]

            loss = self.criterion(logits, labels)
            loss.backward()

            # Gradient clipping
            nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
            self.optimizer.step()

            total_loss += loss.item()
            preds = logits.argmax(dim=-1).cpu().numpy()
            all_preds.extend(preds)
            all_labels.extend(labels.cpu().numpy())

        return self._compute_metrics(total_loss / len(dataloader), all_preds, all_labels)

    @torch.no_grad()
    def eval_epoch(self, dataloader, modality_keys: Dict) -> Dict:
        """Evaluate one epoch. Returns metrics dict."""
        self.model.eval()
        total_loss, all_preds, all_labels, all_probs = 0.0, [], [], []

        for batch in tqdm(dataloader, desc=f"  Val  ", leave=False):
            inputs = {k: batch[k].to(self.device) for k in modality_keys if k in batch}
            labels = batch["label"].to(self.device)

            out    = self._forward(inputs)
            logits = out["logits"]

            loss   = self.criterion(logits, labels)
            total_loss += loss.item()

            probs  = torch.softmax(logits, dim=-1)[:, 1].cpu().numpy()
            preds  = (probs >= 0.5).astype(int)
            all_preds.extend(preds)
            all_probs.extend(probs)
            all_labels.extend(labels.cpu().numpy())

        return self._compute_metrics(total_loss / len(dataloader), all_preds, all_labels)

    def _forward(self, inputs: Dict) -> Dict:
        """Route inputs to the correct model signature."""
        name = self.model_name.lower()
        if "visual" in name:
            return self.model(inputs["image"])
        elif "text" in name:
            return self.model(inputs["input_ids"], inputs["attention_mask"])
        elif "telemetry" in name:
            return self.model(inputs["telemetry"])
        elif "tabular" in name:
            return self.model(inputs["tabular"])
        else:
            raise ValueError(f"Unknown model type: {self.model_name}")

    def _compute_metrics(self, loss: float, preds: list, labels: list) -> Dict:
        preds  = np.array(preds)
        labels = np.array(labels)

        tp = ((preds == 1) & (labels == 1)).sum()
        fp = ((preds == 1) & (labels == 0)).sum()
        fn = ((preds == 0) & (labels == 1)).sum()

        recall    = tp / (tp + fn + 1e-8)
        precision = tp / (tp + fp + 1e-8)
        f1        = 2 * recall * precision / (recall + precision + 1e-8)

        return {"loss": loss, "recall": recall, "precision": precision, "f1": f1}

    def train(
        self,
        train_loader,
        val_loader,
        modality_keys: Dict,
    ) -> nn.Module:
        """Full training loop."""
        print(f"\n🏋️  Training {self.model_name} for {self.epochs} epochs...")
        best_val_recall = 0.0
        best_state_dict = None

        for epoch in range(1, self.epochs + 1):
            train_metrics = self.train_epoch(train_loader, modality_keys)
            val_metrics   = self.eval_epoch(val_loader, modality_keys)

            self.scheduler.step()

            # Track history
            for split, metrics in [("train", train_metrics), ("val", val_metrics)]:
                self.history[f"{split}_loss"].append(metrics["loss"])
                self.history[f"{split}_recall"].append(metrics["recall"])
                self.history[f"{split}_precision"].append(metrics["precision"])

            print(
                f"  Epoch {epoch:3d}/{self.epochs} | "
                f"Train Loss: {train_metrics['loss']:.4f} | "
                f"Val Recall: {val_metrics['recall']:.4f} | "
                f"Val Precision: {val_metrics['precision']:.4f} | "
                f"Val F1: {val_metrics['f1']:.4f}"
            )

            # Save best by recall
            if val_metrics["recall"] > best_val_recall:
                best_val_recall = val_metrics["recall"]
                best_state_dict = {k: v.clone() for k, v in self.model.state_dict().items()}
                print(f"  ✨ New best recall: {best_val_recall:.4f} — checkpoint saved")

        # Restore best weights
        if best_state_dict:
            self.model.load_state_dict(best_state_dict)

        save_path = MODELS_DIR / f"{self.model_name.lower().replace(' ', '_')}.pt"
        torch.save(self.model.state_dict(), save_path)
        print(f"  💾 Model saved → {save_path}")
        print(f"  🏆 Best Val Recall: {best_val_recall:.4f}")

        return self.model


# ─────────────────────────────────────────────────────────────────────────────
# EMBEDDING EXTRACTOR
# ─────────────────────────────────────────────────────────────────────────────

@torch.no_grad()
def extract_embeddings(
    visual_model,
    text_model,
    telemetry_model,
    tabular_model,
    dataloader,
    device: str = DEVICE,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Extract embeddings from all four base models for the full dataset.
    Used to create training data for the XGBoost meta-learner.

    Returns: (fusion_vectors, labels) as numpy arrays
    """
    print("🔄 Extracting embeddings from base models...")
    for m in [visual_model, text_model, telemetry_model, tabular_model]:
        m.eval()

    all_embeddings = []
    all_labels     = []

    for batch in tqdm(dataloader, desc="  Extracting"):
        # Visual
        img   = batch["image"].to(device)
        e_vis = visual_model.get_embedding(img).cpu().numpy()

        # Text
        ids  = batch["input_ids"].to(device)
        mask = batch["attention_mask"].to(device)
        e_txt = text_model.get_embedding(ids, mask).cpu().numpy()

        # Telemetry
        gps   = batch["telemetry"].to(device)
        e_tel = telemetry_model.get_embedding(gps).cpu().numpy()

        # Tabular
        tab   = batch["tabular"].to(device)
        e_tab = tabular_model.get_embedding(tab).cpu().numpy()

        # Fuse
        from models.meta_learner import fuse_embeddings
        v_final = fuse_embeddings(e_vis, e_txt, e_tel, e_tab)

        all_embeddings.append(v_final)
        all_labels.extend(batch["label"].numpy())

    X = np.vstack(all_embeddings)
    y = np.array(all_labels)
    print(f"  ✅ Embeddings shape: {X.shape} | Labels: {y.sum()} fraud / {(y==0).sum()} legit")
    return X, y


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def train_base_models(args, loaders):
    """Train all four base models."""
    from models.visual_model    import build_visual_model
    from models.text_model      import build_text_model
    from models.telemetry_model import build_telemetry_model
    from models.tabular_model   import build_tabular_model

    models_to_train = {
        "visual_model":    (build_visual_model,    CFG["visual_model"],    ["image"]),
        "text_model":      (build_text_model,      CFG["text_model"],      ["input_ids", "attention_mask"]),
        "telemetry_model": (build_telemetry_model, CFG["telemetry_model"], ["telemetry"]),
        "tabular_model":   (build_tabular_model,   CFG["tabular_model"],   ["tabular"]),
    }

    if args.model and args.model != "all":
        models_to_train = {k: v for k, v in models_to_train.items() if args.model in k}

    trained = {}
    for name, (build_fn, model_cfg, keys) in models_to_train.items():
        model   = build_fn(DEVICE)
        trainer = ModelTrainer(
            model       = model,
            model_name  = name,
            learning_rate = model_cfg["learning_rate"],
            epochs      = args.epochs or model_cfg["epochs"],
            device      = DEVICE,
        )
        trained[name] = trainer.train(
            loaders["train"], loaders["val"],
            modality_keys={k: k for k in keys},
        )
        print()

    return trained


def train_meta_learner(args, loaders, trained_models: Optional[Dict] = None):
    """Extract embeddings and train XGBoost meta-learner."""
    from models.visual_model    import build_visual_model
    from models.text_model      import build_text_model
    from models.telemetry_model import build_telemetry_model
    from models.tabular_model   import build_tabular_model
    from models.meta_learner    import MetaLearner

    # Load or use provided trained models
    def load_model(name, build_fn, path):
        m = build_fn(DEVICE)
        if path.exists():
            m.load_state_dict(torch.load(path, map_location=DEVICE))
            print(f"  📂 Loaded {name} from {path}")
        else:
            print(f"  ⚠️  {name} checkpoint not found — using untrained model")
        return m

    if trained_models:
        visual_m    = trained_models.get("visual_model",    build_visual_model(DEVICE))
        text_m      = trained_models.get("text_model",      build_text_model(DEVICE))
        telemetry_m = trained_models.get("telemetry_model", build_telemetry_model(DEVICE))
        tabular_m   = trained_models.get("tabular_model",   build_tabular_model(DEVICE))
    else:
        print("📂 Loading base model checkpoints...")
        visual_m    = load_model("VisualModel",    build_visual_model,    MODELS_DIR / "visual_model.pt")
        text_m      = load_model("TextModel",      build_text_model,      MODELS_DIR / "text_model.pt")
        telemetry_m = load_model("TelemetryModel", build_telemetry_model, MODELS_DIR / "telemetry_model.pt")
        tabular_m   = load_model("TabularModel",   build_tabular_model,   MODELS_DIR / "tabular_model.pt")

    # Extract embeddings
    X_train, y_train = extract_embeddings(
        visual_m, text_m, telemetry_m, tabular_m, loaders["train"]
    )
    X_val, y_val = extract_embeddings(
        visual_m, text_m, telemetry_m, tabular_m, loaders["val"]
    )
    X_test, y_test = extract_embeddings(
        visual_m, text_m, telemetry_m, tabular_m, loaders["test"]
    )

    # Train meta-learner
    meta = MetaLearner()

    if not args.skip_bayes_opt:
        print("\n🔍 Running Bayesian optimization...")
        meta.optimize(X_train, y_train, n_trials=args.n_trials or 50)
    else:
        print("  ⚡ Skipping Bayesian optimization (--skip-bayes-opt)")

    meta.fit(X_train, y_train, X_val, y_val)

    print("\n📊 Final Test Set Evaluation:")
    results = meta.predict(X_test, y_test)

    meta.save()
    return meta, results


def main():
    parser = argparse.ArgumentParser(
        description="Train Adventure Insurance Fraud Detection Ensemble"
    )
    parser.add_argument("--mode",  choices=["base", "meta", "full"], default="full",
                        help="Training mode")
    parser.add_argument("--model", default="all",
                        help="Specific model to train (visual|text|telemetry|tabular)")
    parser.add_argument("--epochs", type=int, default=None,
                        help="Override epochs from config")
    parser.add_argument("--n-trials", type=int, default=50,
                        help="Bayesian optimization trials for meta-learner")
    parser.add_argument("--skip-bayes-opt", action="store_true",
                        help="Skip Bayesian optimization for quick test")
    parser.add_argument("--generate-data", action="store_true",
                        help="Generate synthetic data before training")
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    print("=" * 60)
    print("🏔️  Adventure Insurance Fraud Detection — Training")
    print("=" * 60)
    print(f"Mode: {args.mode} | Device: {DEVICE}")

    # Generate synthetic data if requested or not available
    synthetic_path = Path(CFG["paths"]["synthetic_dir"]) / "claims.parquet"
    if args.generate_data or not synthetic_path.exists():
        print("\n📊 Generating synthetic dataset...")
        from data.synthetic_generator import generate_dataset
        generate_dataset()

    # Load data
    print("\n📂 Loading data...")
    from data.preprocessing import get_dataloaders
    loaders = get_dataloaders(batch_size=args.batch_size)

    t_start = time.time()
    trained_models = None

    if args.mode in ("base", "full"):
        trained_models = train_base_models(args, loaders)

    if args.mode in ("meta", "full"):
        meta, results = train_meta_learner(args, loaders, trained_models)

    elapsed = time.time() - t_start
    print(f"\n✅ Training complete in {elapsed/60:.1f} minutes")
    print(f"   Models saved to: {MODELS_DIR}")


if __name__ == "__main__":
    main()
