"""
preprocessing.py
================
Data loading, normalization, and PyTorch Dataset classes for all four modalities.
"""

import numpy as np
import pandas as pd
import json
import yaml
from pathlib import Path
from typing import Dict, List, Tuple, Optional

import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from transformers import DistilBertTokenizer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

# ── Config ───────────────────────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent.parent / "config" / "config.yaml"
with open(CONFIG_PATH) as f:
    CFG = yaml.safe_load(f)

SEED         = CFG["project"]["seed"]
SEQ_LEN      = CFG["data"]["telemetry_seq_len"]
MAX_TEXT_LEN = CFG["data"]["max_text_length"]
IMAGE_SIZE   = tuple(CFG["data"]["image_size"])
VAL_SPLIT    = CFG["data"]["val_split"]
TEST_SPLIT   = CFG["data"]["test_split"]

SYNTHETIC_DIR = Path(CFG["paths"]["synthetic_dir"])
PROCESSED_DIR = Path(CFG["paths"]["data_dir"])

# Tabular feature columns (all numeric cols excluding claim_id, label, narrative)
TABULAR_COLS = [
    "policy_age_days", "premium_monthly", "coverage_amount",
    "previous_claims_count", "previous_claims_paid", "claim_amount_requested",
    "days_since_policy_start", "claimant_age", "experience_years",
    "certification_level", "num_dependents", "incident_day_of_week",
    "incident_hour", "reported_delay_days", "location_remoteness",
    "num_witnesses", "hospital_visit", "police_report_filed",
    "equipment_age_years", "equipment_purchase_proof", "claimed_equipment_value",
    "gps_data_available", "gps_anomaly_score", "track_duration_minutes",
    "weather_severity", "season", "ip_country_mismatch",
    "claim_submission_hour", "multiple_policies", "referred_by_agent",
    "social_media_check_flag",
    "img_image_count", "img_has_exif", "img_exif_gps_matches_claim",
    "img_image_hash_unique", "img_reverse_image_search_flag",
    "img_injury_visible", "img_equipment_damage_visible",
]


# ─────────────────────────────────────────────────────────────────────────────
# IMAGE TRANSFORMS
# ─────────────────────────────────────────────────────────────────────────────

def get_image_transforms(mode: str = "train") -> transforms.Compose:
    if mode == "train":
        return transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize(IMAGE_SIZE),
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomRotation(15),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.1),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],
                                 std=[0.229, 0.224, 0.225]),
        ])
    else:
        return transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize(IMAGE_SIZE),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],
                                 std=[0.229, 0.224, 0.225]),
        ])


# ─────────────────────────────────────────────────────────────────────────────
# MULTIMODAL DATASET
# ─────────────────────────────────────────────────────────────────────────────

class FraudDataset(Dataset):
    """
    Multimodal dataset returning all four modality inputs plus label.

    Returns dict with keys:
      image      : (3, H, W) float tensor
      input_ids  : (max_text_len,) long tensor
      attention_mask: (max_text_len,) long tensor
      telemetry  : (seq_len, 6) float tensor
      tabular    : (n_tabular_features,) float tensor
      label      : scalar long tensor
      claim_id   : str
    """

    def __init__(
        self,
        df: pd.DataFrame,
        gps_tracks: np.ndarray,
        tokenizer: DistilBertTokenizer,
        scaler: Optional[StandardScaler] = None,
        mode: str = "train",
    ):
        self.df        = df.reset_index(drop=True)
        self.gps       = gps_tracks
        self.tokenizer = tokenizer
        self.mode      = mode
        self.transform = get_image_transforms(mode)

        # Fit or apply scaler on tabular features
        tab_data = df[TABULAR_COLS].values.astype(np.float32)
        if scaler is None:
            self.scaler = StandardScaler()
            self.tab_data = self.scaler.fit_transform(tab_data).astype(np.float32)
        else:
            self.scaler   = scaler
            self.tab_data = scaler.transform(tab_data).astype(np.float32)

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        row = self.df.iloc[idx]

        # ── Image (placeholder noise tensor → replace with real loaded images) ──
        img_np = (np.random.randn(*IMAGE_SIZE, 3) * 255).clip(0, 255).astype(np.uint8)
        image  = self.transform(img_np)

        # ── Text ──────────────────────────────────────────────────────────────
        encoding = self.tokenizer(
            str(row["narrative"]),
            max_length=MAX_TEXT_LEN,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )

        # ── Telemetry ─────────────────────────────────────────────────────────
        telemetry = torch.tensor(self.gps[idx], dtype=torch.float32)

        # ── Tabular ───────────────────────────────────────────────────────────
        tabular = torch.tensor(self.tab_data[idx], dtype=torch.float32)

        # ── Label ─────────────────────────────────────────────────────────────
        label = torch.tensor(int(row["label"]), dtype=torch.long)

        return {
            "image":          image,
            "input_ids":      encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "telemetry":      telemetry,
            "tabular":        tabular,
            "label":          label,
            "claim_id":       str(row["claim_id"]),
        }


# ─────────────────────────────────────────────────────────────────────────────
# DATA LOADING HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def load_raw_data() -> Tuple[pd.DataFrame, np.ndarray]:
    """Load claims parquet and GPS numpy array."""
    df  = pd.read_parquet(SYNTHETIC_DIR / "claims.parquet")
    gps = np.load(SYNTHETIC_DIR / "gps_tracks.npy")
    print(f"📂 Loaded {len(df)} claims, GPS shape: {gps.shape}")
    return df, gps


def split_data(
    df: pd.DataFrame,
    gps: np.ndarray,
) -> Tuple:
    """Stratified train / val / test split."""
    indices  = np.arange(len(df))
    labels   = df["label"].values

    # First: train vs. temp
    train_idx, temp_idx = train_test_split(
        indices, test_size=(VAL_SPLIT + TEST_SPLIT),
        stratify=labels, random_state=SEED
    )
    # Then: val vs. test from temp
    val_frac = VAL_SPLIT / (VAL_SPLIT + TEST_SPLIT)
    val_idx, test_idx = train_test_split(
        temp_idx, test_size=(1 - val_frac),
        stratify=labels[temp_idx], random_state=SEED
    )

    return (
        df.iloc[train_idx], gps[train_idx],
        df.iloc[val_idx],   gps[val_idx],
        df.iloc[test_idx],  gps[test_idx],
    )


def get_dataloaders(batch_size: int = 32) -> Dict[str, DataLoader]:
    """Full data pipeline → returns train/val/test DataLoaders."""
    df, gps = load_raw_data()

    tokenizer = DistilBertTokenizer.from_pretrained(
        CFG["text_model"]["backbone"]
    )

    train_df, train_gps, val_df, val_gps, test_df, test_gps = split_data(df, gps)

    train_ds = FraudDataset(train_df, train_gps, tokenizer, mode="train")
    val_ds   = FraudDataset(val_df,   val_gps,   tokenizer,
                            scaler=train_ds.scaler, mode="val")
    test_ds  = FraudDataset(test_df,  test_gps,  tokenizer,
                            scaler=train_ds.scaler, mode="test")

    print(f"📊 Splits — Train: {len(train_ds)} | Val: {len(val_ds)} | Test: {len(test_ds)}")

    return {
        "train": DataLoader(train_ds, batch_size=batch_size,
                            shuffle=True,  num_workers=4, pin_memory=True),
        "val":   DataLoader(val_ds,   batch_size=batch_size,
                            shuffle=False, num_workers=4, pin_memory=True),
        "test":  DataLoader(test_ds,  batch_size=batch_size,
                            shuffle=False, num_workers=4, pin_memory=True),
        "scaler": train_ds.scaler,
        "tokenizer": tokenizer,
    }
