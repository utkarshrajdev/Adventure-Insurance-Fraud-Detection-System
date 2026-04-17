"""
text_model.py
=============
DistilBERT-based encoder for deception and sentiment analysis on
claimant narratives. Detects linguistic fraud signals such as:
  - Vague language and lack of specificity
  - Emotional manipulation patterns
  - Inconsistent timeline language
  - Over-hedging / excessive certainty

Output: 768-dimensional embedding vector per claim narrative
"""

import yaml
from pathlib import Path
from typing import Optional

import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import DistilBertModel, DistilBertConfig

# ── Config ───────────────────────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent.parent / "config" / "config.yaml"
with open(CONFIG_PATH) as f:
    CFG = yaml.safe_load(f)

TCFG = CFG["text_model"]


class TextEncoder(nn.Module):
    """
    DistilBERT encoder with fraud-specific classification head.

    Architecture:
      DistilBERT backbone (pretrained, 66M params → 40% smaller than BERT)
        └─ [CLS] token representation
        └─ Mean-pooled token representations
      → Fusion of CLS + mean pool
      → LayerNorm → Dropout
      → FC(768 → embedding_dim)
      → Fraud classifier head

    Captures deception signals that fraud-related narratives exhibit:
      - Vagueness ("something happened", "I don't remember")
      - Emotional urgency ("I need this resolved NOW")
      - Missing specifics (no witness names, no hospital details)
    """

    def __init__(
        self,
        embedding_dim: int = TCFG["embedding_dim"],
        dropout: float = TCFG["dropout"],
        model_name: str = TCFG["backbone"],
    ):
        super().__init__()
        self.embedding_dim = embedding_dim

        # ── DistilBERT backbone ───────────────────────────────────────────
        self.bert = DistilBertModel.from_pretrained(model_name)

        # Freeze first 4 of 6 transformer layers
        for i, layer in enumerate(self.bert.transformer.layer):
            if i < 4:
                for param in layer.parameters():
                    param.requires_grad = False

        bert_hidden = self.bert.config.hidden_size  # 768

        # ── Pooling & projection ──────────────────────────────────────────
        self.layer_norm  = nn.LayerNorm(bert_hidden * 2)  # CLS + mean pool
        self.dropout     = nn.Dropout(dropout)

        self.projection = nn.Sequential(
            nn.Linear(bert_hidden * 2, bert_hidden),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(bert_hidden, embedding_dim),
        )

        # ── Fraud sentiment head ──────────────────────────────────────────
        # Multi-task: predicts fraud + deception score + urgency score
        self.fraud_head = nn.Sequential(
            nn.Linear(embedding_dim, 256),
            nn.ReLU(),
            nn.Dropout(dropout * 0.5),
            nn.Linear(256, 2),
        )

        # Auxiliary: deception score (regression 0-1)
        self.deception_head = nn.Sequential(
            nn.Linear(embedding_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid(),
        )

    def forward(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor,
        return_embedding: bool = True,
    ) -> dict:
        """
        Args:
            input_ids:      (B, seq_len) tokenized narrative
            attention_mask: (B, seq_len) padding mask
            return_embedding: normalize embedding for ensemble

        Returns dict with:
            embedding:       (B, embedding_dim)
            logits:          (B, 2) fraud classification
            deception_score: (B, 1) continuous deception probability
        """
        # DistilBERT forward
        outputs       = self.bert(input_ids=input_ids,
                                  attention_mask=attention_mask)
        hidden_states = outputs.last_hidden_state  # (B, seq_len, 768)

        # CLS token
        cls_output  = hidden_states[:, 0, :]  # (B, 768)

        # Mean pooling (masked — ignore padding tokens)
        mask_expanded = attention_mask.unsqueeze(-1).float()
        sum_hidden    = (hidden_states * mask_expanded).sum(dim=1)
        mean_pooled   = sum_hidden / mask_expanded.sum(dim=1).clamp(min=1e-9)

        # Concatenate CLS + mean pool
        combined = torch.cat([cls_output, mean_pooled], dim=-1)  # (B, 1536)
        combined = self.layer_norm(combined)
        combined = self.dropout(combined)

        # Project to embedding dim
        embedding = self.projection(combined)  # (B, embedding_dim)

        if return_embedding:
            embedding = F.normalize(embedding, p=2, dim=1)

        # Classification
        logits          = self.fraud_head(embedding)      # (B, 2)
        deception_score = self.deception_head(embedding)  # (B, 1)

        return {
            "embedding":       embedding,
            "logits":          logits,
            "deception_score": deception_score,
        }

    def get_embedding(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor,
    ) -> torch.Tensor:
        """Convenience method for ensemble: returns only the embedding."""
        return self.forward(input_ids, attention_mask)["embedding"]


def build_text_model(device: str = "cpu") -> TextEncoder:
    """Factory function."""
    model = TextEncoder()
    return model.to(device)


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


if __name__ == "__main__":
    from transformers import DistilBertTokenizer

    tokenizer = DistilBertTokenizer.from_pretrained("distilbert-base-uncased")
    model     = build_text_model()
    print(f"📝 TextEncoder | Trainable params: {count_parameters(model):,}")

    # Smoke test
    texts  = [
        "I was paragliding near the Alps when I hit turbulence. My harness was damaged.",
        "Something went wrong. I don't remember much. My expensive wing is destroyed.",
    ]
    enc    = tokenizer(texts, max_length=128, padding="max_length",
                       truncation=True, return_tensors="pt")
    out    = model(enc["input_ids"], enc["attention_mask"])
    print(f"   Embedding shape     : {out['embedding'].shape}")       # (2, 768)
    print(f"   Logits shape        : {out['logits'].shape}")          # (2, 2)
    print(f"   Deception scores    : {out['deception_score'].T}")     # (1, 2)
    print("   ✅ TextEncoder smoke test passed")
