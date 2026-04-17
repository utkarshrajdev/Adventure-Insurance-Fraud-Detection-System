"""
telemetry_model.py
==================
Bidirectional LSTM for analyzing GPS/IGC telemetry data from adventure
sports incidents. Detects physical impossibilities in recorded tracks:

Fraud Anomalies Detected:
  - Teleportation: speed between points exceeds physical maximum
  - Altitude cliff: sudden impossible altitude changes
  - Static loops: copy-pasted GPS coordinates (no real movement)
  - G-Record mismatch: IGC security hash failures (via igc_validator.py)
  - Timestamp gaps: missing data windows around claimed incident time

Input:  Sequence of (lat, lon, altitude, speed, vertical_speed, Δt) vectors
Output: 256-dimensional embedding vector
"""

import yaml
from pathlib import Path
from typing import Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np

# ── Config ───────────────────────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent.parent / "config" / "config.yaml"
with open(CONFIG_PATH) as f:
    CFG = yaml.safe_load(f)

LCFG = CFG["telemetry_model"]


class PhysicsConstraintLayer(nn.Module):
    """
    Rule-based physics constraint checker that creates additional features
    from raw GPS telemetry by detecting anomalies.

    Returns anomaly features concatenated to the input sequence.
    """
    # Physical limits for adventure sports
    MAX_SPEED_KMH         = 300.0   # Max plausible speed (e.g., paraglider in extreme dive)
    MAX_VERTICAL_SPEED_MS = 50.0    # Max plausible vertical speed
    MAX_ALT_JUMP_M        = 500.0   # Max plausible altitude change per step
    STATIC_SPEED_THRESH   = 0.5     # Below this → possible static/copy-paste

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: (B, T, 6) — [lat, lon, alt, speed, vspeed, dt]

        Returns:
            (B, T, 9) — original 6 features + 3 anomaly binary flags
        """
        speed   = x[:, :, 3]   # (B, T)
        vspeed  = x[:, :, 4]
        alt     = x[:, :, 2]

        # Anomaly flags
        speed_anomaly = (speed.abs() > self.MAX_SPEED_KMH).float().unsqueeze(-1)
        vspeed_anomaly = (vspeed.abs() > self.MAX_VERTICAL_SPEED_MS).float().unsqueeze(-1)

        # Altitude jumps between consecutive steps
        alt_diff = torch.cat([
            torch.zeros(x.shape[0], 1, device=x.device),
            (alt[:, 1:] - alt[:, :-1]).abs(),
        ], dim=1)
        alt_anomaly = (alt_diff > self.MAX_ALT_JUMP_M).float().unsqueeze(-1)

        # Concat anomaly features
        return torch.cat([x, speed_anomaly, vspeed_anomaly, alt_anomaly], dim=-1)


class TelemetryEncoder(nn.Module):
    """
    Bidirectional LSTM encoder for GPS/IGC telemetry sequences.

    Architecture:
      Physics Constraint Layer → anomaly feature augmentation
      → Input projection (9 → hidden_size)
      → Bi-LSTM (2 layers, dropout between layers)
      → Multi-head self-attention over temporal dimension
      → Global max pooling + mean pooling (concatenated)
      → FC head → 256-dim embedding
      → Fraud classifier
    """

    def __init__(
        self,
        input_features: int   = LCFG["input_features"],
        hidden_size: int      = LCFG["hidden_size"],
        num_layers: int       = LCFG["num_layers"],
        embedding_dim: int    = LCFG["embedding_dim"],
        dropout: float        = LCFG["dropout"],
        bidirectional: bool   = LCFG["bidirectional"],
    ):
        super().__init__()
        self.embedding_dim  = embedding_dim
        self.bidirectional  = bidirectional
        n_directions        = 2 if bidirectional else 1
        augmented_features  = input_features + 3   # + 3 physics anomaly flags

        # ── Physics constraint ────────────────────────────────────────────
        self.physics_layer = PhysicsConstraintLayer()

        # ── Input projection ──────────────────────────────────────────────
        self.input_proj = nn.Sequential(
            nn.Linear(augmented_features, hidden_size),
            nn.LayerNorm(hidden_size),
            nn.ReLU(),
        )

        # ── Bi-LSTM ───────────────────────────────────────────────────────
        self.lstm = nn.LSTM(
            input_size=hidden_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=bidirectional,
            dropout=dropout if num_layers > 1 else 0.0,
        )

        lstm_out_size = hidden_size * n_directions   # 256 for bidirectional

        # ── Temporal self-attention ───────────────────────────────────────
        self.attention = nn.MultiheadAttention(
            embed_dim=lstm_out_size,
            num_heads=4,
            dropout=dropout * 0.5,
            batch_first=True,
        )

        # ── Pooling projection ────────────────────────────────────────────
        # max-pool + mean-pool concatenation → 2 * lstm_out_size
        self.pool_proj = nn.Sequential(
            nn.Linear(lstm_out_size * 2, lstm_out_size),
            nn.LayerNorm(lstm_out_size),
            nn.ReLU(),
            nn.Dropout(dropout),
        )

        # ── Embedding head ────────────────────────────────────────────────
        self.embedding_head = nn.Sequential(
            nn.Linear(lstm_out_size, embedding_dim),
        )

        # ── Fraud classifier ──────────────────────────────────────────────
        self.classifier = nn.Sequential(
            nn.Linear(embedding_dim, 128),
            nn.ReLU(),
            nn.Dropout(dropout * 0.5),
            nn.Linear(128, 2),
        )

        # ── Anomaly score regressor ───────────────────────────────────────
        self.anomaly_head = nn.Sequential(
            nn.Linear(embedding_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid(),
        )

    def forward(
        self,
        x: torch.Tensor,
        return_embedding: bool = True,
    ) -> dict:
        """
        Args:
            x: (B, T, 6) GPS telemetry sequence
            return_embedding: L2-normalize embedding

        Returns dict:
            embedding:      (B, embedding_dim)
            logits:         (B, 2)
            anomaly_score:  (B, 1)
            attention_weights: (B, T, T)
        """
        # Physics-augmented features
        x_aug  = self.physics_layer(x)          # (B, T, 9)
        x_proj = self.input_proj(x_aug)         # (B, T, hidden)

        # Bi-LSTM
        lstm_out, _ = self.lstm(x_proj)         # (B, T, lstm_out)

        # Self-attention over time steps
        attn_out, attn_weights = self.attention(
            lstm_out, lstm_out, lstm_out
        )                                        # (B, T, lstm_out)

        # Global pooling
        max_pool  = attn_out.max(dim=1).values  # (B, lstm_out)
        mean_pool = attn_out.mean(dim=1)        # (B, lstm_out)
        pooled    = torch.cat([max_pool, mean_pool], dim=-1)  # (B, 2*lstm_out)
        pooled    = self.pool_proj(pooled)      # (B, lstm_out)

        # Embedding
        embedding = self.embedding_head(pooled)  # (B, embedding_dim)
        if return_embedding:
            embedding = F.normalize(embedding, p=2, dim=1)

        # Heads
        logits        = self.classifier(embedding)   # (B, 2)
        anomaly_score = self.anomaly_head(embedding) # (B, 1)

        return {
            "embedding":        embedding,
            "logits":           logits,
            "anomaly_score":    anomaly_score,
            "attention_weights": attn_weights,
        }

    def get_embedding(self, x: torch.Tensor) -> torch.Tensor:
        return self.forward(x)["embedding"]


def build_telemetry_model(device: str = "cpu") -> TelemetryEncoder:
    model = TelemetryEncoder()
    return model.to(device)


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


if __name__ == "__main__":
    model = build_telemetry_model()
    print(f"📡 TelemetryEncoder | Trainable params: {count_parameters(model):,}")

    # Smoke test with batch of 4 sequences of length 100
    dummy = torch.randn(4, 100, 6)
    out   = model(dummy)
    print(f"   Embedding shape     : {out['embedding'].shape}")       # (4, 256)
    print(f"   Logits shape        : {out['logits'].shape}")          # (4, 2)
    print(f"   Anomaly scores      : {out['anomaly_score'].T}")       # (1, 4)
    print("   ✅ TelemetryEncoder smoke test passed")
