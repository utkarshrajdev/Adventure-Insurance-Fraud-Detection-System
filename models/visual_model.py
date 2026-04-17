"""
visual_model.py
===============
ResNet50-based visual encoder for detecting fraud signals in claim photos.

Processes: injury images, equipment damage photos, scene images
Output:    512-dimensional embedding vector per claim
"""

import yaml
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models
from torchvision.models import ResNet50_Weights

# ── Config ───────────────────────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent.parent / "config" / "config.yaml"
with open(CONFIG_PATH) as f:
    CFG = yaml.safe_load(f)

VCFG = CFG["visual_model"]


class VisualEncoder(nn.Module):
    """
    ResNet50 encoder fine-tuned for fraud image classification.

    Architecture:
      ResNet50 backbone (pretrained on ImageNet)
        └─ Layers 1-3: frozen (transfer learning)
        └─ Layer 4 + FC: fine-tuned
      → Global Average Pooling
      → FC(2048 → 1024) + ReLU + Dropout
      → FC(1024 → embedding_dim)
      → L2-normalized embedding

    Outputs both the embedding and fraud logits.
    """

    def __init__(
        self,
        embedding_dim: int = VCFG["embedding_dim"],
        dropout: float = VCFG["dropout"],
        pretrained: bool = VCFG["pretrained"],
    ):
        super().__init__()
        self.embedding_dim = embedding_dim

        # ── Backbone ──────────────────────────────────────────────────────
        weights   = ResNet50_Weights.DEFAULT if pretrained else None
        backbone  = models.resnet50(weights=weights)

        # Remove final FC layer — keep up to avgpool
        self.backbone = nn.Sequential(*list(backbone.children())[:-1])

        # Freeze early layers for transfer learning
        for name, param in self.backbone.named_parameters():
            layer_num = name.split(".")[0] if name[0].isdigit() else name.split(".")[1]
            if layer_num in ("0", "1", "2", "3", "4", "5"):  # layer1, layer2, layer3
                param.requires_grad = False

        # ── Embedding head ────────────────────────────────────────────────
        self.embedding_head = nn.Sequential(
            nn.Flatten(),
            nn.Linear(2048, 1024),
            nn.BatchNorm1d(1024),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout),
            nn.Linear(1024, embedding_dim),
        )

        # ── Classification head (for pre-training) ────────────────────────
        self.classifier = nn.Sequential(
            nn.Linear(embedding_dim, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout * 0.5),
            nn.Linear(128, 2),
        )

        # ── Fraud-specific attention ───────────────────────────────────────
        # Spatial attention to focus on injury/damage regions
        self.spatial_attention = SpatialAttention(in_channels=2048)

    def forward(
        self,
        x: torch.Tensor,
        return_embedding: bool = True,
    ) -> dict:
        """
        Args:
            x: (B, 3, H, W) image batch
            return_embedding: if True, return L2-normalized embedding

        Returns dict with:
            embedding: (B, embedding_dim)
            logits:    (B, 2)
            attention: (B, 1, H', W') spatial attention map
        """
        # Feature extraction
        features = self.backbone[:-1](x)          # (B, 2048, H', W')
        attn_map = self.spatial_attention(features)
        features = features * attn_map             # Apply attention
        pooled   = self.backbone[-1](features)     # GlobalAvgPool → (B, 2048, 1, 1)

        # Embedding
        embedding = self.embedding_head(pooled)    # (B, embedding_dim)

        if return_embedding:
            embedding = F.normalize(embedding, p=2, dim=1)  # L2 normalize

        # Classification
        logits = self.classifier(embedding)        # (B, 2)

        return {
            "embedding":  embedding,
            "logits":     logits,
            "attention":  attn_map,
        }

    def get_embedding(self, x: torch.Tensor) -> torch.Tensor:
        """Convenience method for ensemble: returns only the embedding."""
        return self.forward(x)["embedding"]


class SpatialAttention(nn.Module):
    """
    Lightweight spatial attention to highlight suspicious image regions
    (e.g., injuries that look inconsistent with claimed activity).
    """

    def __init__(self, in_channels: int = 2048):
        super().__init__()
        self.attention = nn.Sequential(
            nn.Conv2d(in_channels, 256, kernel_size=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 1, kernel_size=1),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.attention(x)


def build_visual_model(device: str = "cpu") -> VisualEncoder:
    """Factory function."""
    model = VisualEncoder()
    return model.to(device)


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


if __name__ == "__main__":
    model = build_visual_model()
    print(f"🖼️  VisualEncoder | Trainable params: {count_parameters(model):,}")

    # Smoke test
    dummy = torch.randn(4, 3, 224, 224)
    out   = model(dummy)
    print(f"   Embedding shape : {out['embedding'].shape}")    # (4, 512)
    print(f"   Logits shape    : {out['logits'].shape}")       # (4, 2)
    print(f"   Attention shape : {out['attention'].shape}")    # (4, 1, H', W')
    print("   ✅ VisualEncoder smoke test passed")
