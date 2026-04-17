"""
tabular_model.py
================
TabNet-based encoder for structured policy/risk features.

TabNet uses sequential attention to select relevant features at each decision
step, providing built-in interpretability (feature importance per-sample).

Input features (38 total) include:
  - Policy history, premium patterns, claim history (6 features)
  - Claimant demographics and experience level (4 features)
  - Incident metadata (timing, location, witnesses) (6 features)
  - Equipment details and documentation quality (3 features)
  - GPS/telemetry meta-features (4 features)
  - Behavioral signals (IP mismatch, claim timing) (7 features)
  - Image metadata (8 features)

Output: 128-dimensional embedding vector
"""

import yaml
from pathlib import Path
from typing import Optional, List, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np

# ── Config ───────────────────────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent.parent / "config" / "config.yaml"
with open(CONFIG_PATH) as f:
    CFG = yaml.safe_load(f)

BCFG = CFG["tabular_model"]


class TabNetStep(nn.Module):
    """
    Single step of TabNet: feature selection via attention + transformation.
    """

    def __init__(
        self,
        input_dim: int,
        n_d: int,
        n_a: int,
        shared_fc: nn.Linear,
        prior_scales: torch.Tensor,
        gamma: float = 1.3,
        epsilon: float = 1e-15,
        momentum: float = 0.02,
    ):
        super().__init__()
        self.n_d     = n_d
        self.n_a     = n_a
        self.gamma   = gamma
        self.epsilon = epsilon

        # Shared + step-specific feature transformers
        self.shared_fc     = shared_fc
        self.step_fc       = nn.Linear(input_dim, n_d + n_a)
        self.step_bn       = nn.BatchNorm1d(n_d + n_a, momentum=momentum)

        # Attentive transformer
        self.attention_fc  = nn.Linear(n_a, input_dim)
        self.attention_bn  = nn.BatchNorm1d(input_dim, momentum=momentum)

    def forward(
        self,
        x: torch.Tensor,
        prior_scales: torch.Tensor,
        h_prior: torch.Tensor,
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Returns: (step_output, h_next, attention_weights)
        """
        # Attentive feature selection
        attn = self.attention_fc(h_prior)
        attn = self.attention_bn(attn)
        attn = attn * prior_scales
        attn = F.softmax(attn, dim=-1)          # (B, input_dim) feature weights

        # Masked input
        masked_x = attn * x                    # (B, input_dim)

        # Feature transformation (shared + step-specific)
        h_shared = self.shared_fc(masked_x)
        h_step   = self.step_fc(masked_x)
        h_step   = self.step_bn(h_step)

        # GLU activation (gate controls information flow)
        h = h_shared + h_step                  # (B, n_d + n_a)
        h = torch.sqrt(torch.tensor(0.5)) * F.glu(
            torch.cat([h, h], dim=-1), dim=-1
        )

        h_d = h[:, :self.n_d]                  # Decision output
        h_a = h[:, self.n_d:]                  # Attention input for next step

        # Update prior scales (penalize re-use of same features)
        prior_scales = prior_scales * (self.gamma - attn)

        return h_d, h_a, attn, prior_scales


class TabNetEncoder(nn.Module):
    """
    TabNet implementation for structured insurance claim features.

    Architecture:
      BN(input)
      → N sequential attention steps (each selects a subset of features)
      → Aggregate step outputs: sum of ReLU(h_d_i)
      → FC → embedding_dim
      → Fraud classifier

    Key properties:
      - Sparse feature selection → explainability
      - Works well with tabular insurance data
      - Built-in feature importance (per-sample attention masks)
    """

    def __init__(
        self,
        input_dim: int    = BCFG["input_dim"],
        embedding_dim: int = BCFG["embedding_dim"],
        n_d: int          = BCFG["n_d"],
        n_a: int          = BCFG["n_a"],
        n_steps: int      = BCFG["n_steps"],
        gamma: float      = BCFG["gamma"],
        momentum: float   = 0.02,
        epsilon: float    = 1e-15,
    ):
        super().__init__()
        self.input_dim     = input_dim
        self.embedding_dim = embedding_dim
        self.n_d           = n_d
        self.n_a           = n_a
        self.n_steps       = n_steps
        self.gamma         = gamma
        self.epsilon       = epsilon

        # Input batch norm
        self.input_bn = nn.BatchNorm1d(input_dim, momentum=momentum)

        # Shared FC across all steps (weight sharing)
        self.shared_fc = nn.Linear(input_dim, n_d + n_a)

        # Initial attention FC
        self.initial_fc = nn.Linear(input_dim, n_a)
        self.initial_bn = nn.BatchNorm1d(n_a, momentum=momentum)

        # Attention steps
        self.steps = nn.ModuleList([
            TabNetStep(
                input_dim=input_dim,
                n_d=n_d,
                n_a=n_a,
                shared_fc=self.shared_fc,
                prior_scales=None,   # passed dynamically
                gamma=gamma,
                epsilon=epsilon,
                momentum=momentum,
            )
            for _ in range(n_steps)
        ])

        # Final embedding
        self.embedding_head = nn.Linear(n_d, embedding_dim)

        # Classifier
        self.classifier = nn.Sequential(
            nn.Linear(embedding_dim, 64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 2),
        )

    def forward(
        self,
        x: torch.Tensor,
        return_embedding: bool = True,
    ) -> dict:
        """
        Args:
            x: (B, input_dim) normalized tabular features
            return_embedding: L2-normalize embedding

        Returns dict:
            embedding:       (B, embedding_dim)
            logits:          (B, 2)
            attention_masks: list of (B, input_dim) — one per step
            feature_importance: (B, input_dim) — mean attention across steps
        """
        B = x.shape[0]

        # Normalize input
        x_bn = self.input_bn(x)                             # (B, input_dim)

        # Initialize prior scales (all ones → no penalty yet)
        prior_scales = torch.ones(B, self.input_dim, device=x.device)

        # Initial hidden attention state
        h_a = self.initial_bn(self.initial_fc(x_bn))       # (B, n_a)

        # Accumulate decision outputs across steps
        aggregated = torch.zeros(B, self.n_d, device=x.device)
        attention_masks = []

        for step in self.steps:
            h_d, h_a, attn, prior_scales = step(x_bn, prior_scales, h_a)
            aggregated += F.relu(h_d)
            attention_masks.append(attn)

        # Feature importance: mean attention across steps
        feature_importance = torch.stack(attention_masks, dim=0).mean(dim=0)  # (B, input_dim)

        # Embedding
        embedding = self.embedding_head(aggregated)         # (B, embedding_dim)
        if return_embedding:
            embedding = F.normalize(embedding, p=2, dim=1)

        # Classifier
        logits = self.classifier(embedding)                 # (B, 2)

        return {
            "embedding":          embedding,
            "logits":             logits,
            "attention_masks":    attention_masks,
            "feature_importance": feature_importance,
        }

    def get_embedding(self, x: torch.Tensor) -> torch.Tensor:
        return self.forward(x)["embedding"]

    def get_feature_importance(self, x: torch.Tensor) -> np.ndarray:
        """Returns per-sample feature importance as numpy array."""
        with torch.no_grad():
            out = self.forward(x, return_embedding=False)
        return out["feature_importance"].cpu().numpy()


def build_tabular_model(device: str = "cpu") -> TabNetEncoder:
    model = TabNetEncoder()
    return model.to(device)


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


if __name__ == "__main__":
    model = build_tabular_model()
    print(f"📊 TabNetEncoder | Trainable params: {count_parameters(model):,}")

    # Smoke test
    dummy = torch.randn(8, 32)   # batch of 8, 32 features
    out   = model(dummy)
    print(f"   Embedding shape        : {out['embedding'].shape}")          # (8, 128)
    print(f"   Logits shape           : {out['logits'].shape}")             # (8, 2)
    print(f"   Feature importance     : {out['feature_importance'].shape}") # (8, 32)
    print("   ✅ TabNetEncoder smoke test passed")
