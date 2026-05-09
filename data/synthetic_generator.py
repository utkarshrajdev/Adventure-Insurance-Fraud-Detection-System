"""
synthetic_generator.py
======================
Generates high-fidelity synthetic training data for the fraud detection
pipeline, covering all four modalities: visual, textual, telemetry, tabular.

Synthetic strategies (as per project report):
  - Medical/equipment images: noise-augmented tensors (proxy for Stable Diffusion output)
  - Narratives: template-based LLM-style generation
  - GPS logs: physics-based simulation with fraud anomalies
  - Tabular: statistical sampling from realistic distributions
"""

import numpy as np
import pandas as pd
import json
import os
import random
import yaml
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

# ── Load config ──────────────────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent.parent / "config" / "config.yaml"
with open(CONFIG_PATH) as f:
    CFG = yaml.safe_load(f)

SEED = CFG["project"]["seed"]
random.seed(SEED)
np.random.seed(SEED)

N_SAMPLES      = CFG["data"]["synthetic_samples"]
FRAUD_RATIO    = CFG["data"]["fraud_ratio"]
OUTPUT_DIR     = Path(CFG["paths"]["synthetic_dir"])
IMAGE_SIZE     = tuple(CFG["data"]["image_size"])
SEQ_LEN        = CFG["data"]["telemetry_seq_len"]
TAB_FEATURES   = CFG["data"]["tabular_features"]
# 38 total tabular features in final dataset = 31 base numeric + 7 image metadata fields.
IMG_META_FEATURES = 7
BASE_TAB_FEATURES = TAB_FEATURES - IMG_META_FEATURES

# ─────────────────────────────────────────────────────────────────────────────
# NARRATIVE TEMPLATES
# ─────────────────────────────────────────────────────────────────────────────

LEGITIMATE_TEMPLATES = [
    "I was {activity} near {location} when I {incident}. My {equipment} was damaged. "
    "I have {witnesses} who can confirm. Medical treatment was at {hospital}.",

    "During a {activity} expedition on {date}, I suffered {injury} after {incident}. "
    "GPS logs from my {device} clearly show the route. Cost of {equipment} replacement "
    "is enclosed with receipts.",

    "The accident happened unexpectedly while {activity}. Conditions were {conditions}. "
    "I immediately called emergency services. Hospital report is attached.",
]

FRAUDULENT_TEMPLATES = [
    "I was {activity} when suddenly {vague_incident}. I don't remember much after that. "
    "My {expensive_equipment} was completely destroyed. I need full replacement.",

    "Incident occurred {vague_time}. I was alone. My {expensive_equipment} worth "
    "${inflated_value} was lost/damaged. No witnesses were present.",

    "The {activity} accident caused extensive damage to all my {equipment}. "
    "I have lost everything. Please process my claim urgently for the full policy limit.",
]

ACTIVITIES     = ["paragliding", "rock climbing", "backcountry skiing", "white-water rafting",
                  "BASE jumping", "mountaineering", "scuba diving", "kite surfing"]
LOCATIONS      = ["Himalayas", "Alps", "Rockies", "Andes", "Dolomites", "Patagonia"]
INCIDENTS      = ["hit unexpected turbulence", "equipment malfunction", "fell on loose rock",
                  "got caught in a rip current", "suffered a fall"]
HOSPITALS      = ["District General Hospital", "Mountain Rescue Medical Center",
                  "Regional Trauma Unit"]
EQUIPMENT      = ["harness", "helmet", "paraglider", "climbing rope", "skis", "wetsuit",
                  "wing", "carabiner system"]


def generate_narrative(is_fraud: bool) -> str:
    """Generate a synthetic claim narrative."""
    templates = FRAUDULENT_TEMPLATES if is_fraud else LEGITIMATE_TEMPLATES
    template  = random.choice(templates)

    values = {
        "activity":          random.choice(ACTIVITIES),
        "location":          random.choice(LOCATIONS),
        "incident":          random.choice(INCIDENTS),
        "equipment":         random.choice(EQUIPMENT),
        "expensive_equipment": random.choice(EQUIPMENT),
        "witnesses":         f"{random.randint(1,3)} fellow climbers",
        "hospital":          random.choice(HOSPITALS),
        "date":              (datetime.now() - timedelta(days=random.randint(1,90))).strftime("%B %d, %Y"),
        "injury":            random.choice(["a fractured wrist", "torn ligament", "concussion"]),
        "device":            random.choice(["Garmin inReach", "Suunto watch", "FlySkyHy app"]),
        "conditions":        random.choice(["clear", "slightly overcast", "windy"]),
        "vague_incident":    random.choice(["something went wrong", "there was an incident",
                                            "it just happened"]),
        "vague_time":        random.choice(["sometime last month", "a few weeks ago"]),
        "inflated_value":    str(random.randint(5000, 25000)),
    }

    try:
        return template.format(**values)
    except KeyError:
        return template  # Return partial if some keys missing


# ─────────────────────────────────────────────────────────────────────────────
# GPS / TELEMETRY GENERATION
# ─────────────────────────────────────────────────────────────────────────────

def generate_gps_track(is_fraud: bool, seq_len: int = SEQ_LEN) -> np.ndarray:
    """
    Generate synthetic GPS telemetry as shape (seq_len, 6):
    [lat, lon, altitude_m, speed_kmh, vertical_speed_ms, timestamp_delta_s]

    Fraud patterns:
    - Teleportation: impossible speed between two consecutive points
    - Altitude cliff: sudden impossible altitude jump
    - Static loop: GPS repeats same coordinates (copy-paste evidence)
    """
    base_lat = random.uniform(27.0, 47.0)   # Mountain latitude range
    base_lon = random.uniform(7.0, 85.0)
    base_alt = random.uniform(1000, 4500)

    track = []
    lat, lon, alt = base_lat, base_lon, base_alt
    speed     = random.uniform(20, 60)   # km/h
    timestamp = 0

    for i in range(seq_len):
        timestamp_delta = random.uniform(1, 5)

        if is_fraud:
            anomaly = random.random()
            if i == seq_len // 3 and anomaly < 0.4:
                # Teleportation: impossible jump
                lat += random.uniform(0.5, 2.0)
                speed = random.uniform(400, 900)  # Physically impossible
            elif i == seq_len // 2 and anomaly < 0.3:
                # Altitude cliff
                alt += random.uniform(800, 2000)
            elif anomaly < 0.2:
                # Static (copy-paste) noise
                lat += random.uniform(-0.0001, 0.0001)
                speed = speed  # No change
            else:
                lat += random.uniform(-0.002, 0.002)
                speed = max(0, speed + random.gauss(0, 5))
        else:
            lat += random.uniform(-0.003, 0.003)
            speed = max(0, speed + random.gauss(0, 3))

        lon         += random.uniform(-0.003, 0.003)
        alt         += random.uniform(-30, 30)
        vspeed       = random.gauss(0, 2) if not is_fraud else random.gauss(0, 8)
        timestamp   += timestamp_delta

        track.append([lat, lon, alt, speed, vspeed, timestamp_delta])

    return np.array(track, dtype=np.float32)


# ─────────────────────────────────────────────────────────────────────────────
# TABULAR FEATURES
# ─────────────────────────────────────────────────────────────────────────────

def generate_tabular_features(is_fraud: bool) -> Dict:
    """Generate structured policy/risk features."""
    base = {
        # Policy features
        "policy_age_days":         random.randint(30, 1825) if not is_fraud else random.randint(1, 90),
        "premium_monthly":         random.uniform(50, 500),
        "coverage_amount":         random.choice([50000, 100000, 250000, 500000]),
        "previous_claims_count":   np.random.poisson(0.3) if not is_fraud else np.random.poisson(2.5),
        "previous_claims_paid":    random.uniform(0, 5000) if not is_fraud else random.uniform(10000, 80000),
        "claim_amount_requested":  0,  # Filled below
        "days_since_policy_start": random.randint(30, 365),

        # Claimant features
        "claimant_age":            random.randint(20, 65),
        "experience_years":        random.randint(0, 20),
        "certification_level":     random.randint(0, 3),
        "num_dependents":          random.randint(0, 4),

        # Incident features
        "incident_day_of_week":    random.randint(0, 6),
        "incident_hour":           random.randint(6, 20),
        "reported_delay_days":     random.randint(0, 3) if not is_fraud else random.randint(10, 60),
        "location_remoteness":     random.uniform(0, 1),
        "num_witnesses":           random.randint(0, 5) if not is_fraud else 0,
        "hospital_visit":          1 if not is_fraud else random.randint(0, 1),
        "police_report_filed":     random.randint(0, 1),

        # Equipment features
        "equipment_age_years":     random.uniform(0, 10),
        "equipment_purchase_proof":1 if not is_fraud else random.randint(0, 1),
        "claimed_equipment_value": random.uniform(500, 3000) if not is_fraud else random.uniform(5000, 30000),

        # GPS/Telemetry meta-features
        "gps_data_available":      1 if not is_fraud else random.randint(0, 1),
        "gps_anomaly_score":       random.uniform(0, 0.2) if not is_fraud else random.uniform(0.5, 1.0),
        "track_duration_minutes":  random.uniform(30, 240),

        # Weather & environment
        "weather_severity":        random.uniform(0, 0.5) if not is_fraud else random.uniform(0, 1),
        "season":                  random.randint(0, 3),

        # Behavioral signals
        "ip_country_mismatch":     0 if not is_fraud else random.randint(0, 1),
        "claim_submission_hour":   random.randint(8, 18) if not is_fraud else random.randint(0, 23),
        "multiple_policies":       random.randint(0, 1),
        "referred_by_agent":       random.randint(0, 1),
        "social_media_check_flag": 0 if not is_fraud else random.randint(0, 1),
    }

    # Claim amount correlates with coverage (fraud inflates it)
    base["claim_amount_requested"] = (
        random.uniform(0.1, 0.6) * base["coverage_amount"] if not is_fraud
        else random.uniform(0.8, 1.0) * base["coverage_amount"]
    )

    assert len(base) == BASE_TAB_FEATURES, (
        f"Expected {BASE_TAB_FEATURES} base features, got {len(base)}"
    )
    return base


# ─────────────────────────────────────────────────────────────────────────────
# IMAGE METADATA (Proxy — actual images come from Stable Diffusion pipeline)
# ─────────────────────────────────────────────────────────────────────────────

def generate_image_metadata(is_fraud: bool) -> Dict:
    """
    In production, images are generated by Stable Diffusion / StyleGAN2-ADA.
    Here we generate metadata and a noise tensor placeholder.
    """
    metadata = {
        "image_count":          random.randint(1, 8) if not is_fraud else random.randint(1, 3),
        "has_exif":             1 if not is_fraud else random.randint(0, 1),
        "exif_gps_matches_claim": 1 if not is_fraud else random.randint(0, 1),
        "image_hash_unique":    1 if not is_fraud else random.randint(0, 1),
        "reverse_image_search_flag": 0 if not is_fraud else random.randint(0, 1),
        "injury_visible":       1 if not is_fraud else random.randint(0, 1),
        "equipment_damage_visible": 1 if not is_fraud else random.randint(0, 1),
    }
    # Placeholder image tensor (224x224x3) — replace with real CNN features
    noise_level = random.uniform(0.1, 0.3) if not is_fraud else random.uniform(0.4, 0.8)
    placeholder_tensor = np.random.randn(*IMAGE_SIZE, 3).astype(np.float32) * noise_level
    return metadata, placeholder_tensor


# ─────────────────────────────────────────────────────────────────────────────
# MAIN GENERATION
# ─────────────────────────────────────────────────────────────────────────────

def generate_dataset(n_samples: int = N_SAMPLES) -> pd.DataFrame:
    """Generate full multimodal synthetic dataset."""
    print(f"🔨 Generating {n_samples} synthetic claims ({FRAUD_RATIO*100:.0f}% fraud)...")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    n_fraud      = int(n_samples * FRAUD_RATIO)
    n_legit      = n_samples - n_fraud
    labels       = [1] * n_fraud + [0] * n_legit
    random.shuffle(labels)

    records      = []
    telemetry    = []
    image_tensors = []

    for i, label in enumerate(labels):
        is_fraud = bool(label)

        # Generate all modalities
        narrative = generate_narrative(is_fraud)
        gps_track = generate_gps_track(is_fraud)
        tabular   = generate_tabular_features(is_fraud)
        img_meta, img_tensor = generate_image_metadata(is_fraud)

        claim_id = f"CLAIM_{i:06d}"
        record   = {
            "claim_id":    claim_id,
            "label":       label,
            "is_fraud":    is_fraud,
            "narrative":   narrative,
            **tabular,
            **{f"img_{k}": v for k, v in img_meta.items()},
        }

        records.append(record)
        telemetry.append({"claim_id": claim_id, "track": gps_track.tolist()})
        image_tensors.append({"claim_id": claim_id})

        if (i + 1) % 1000 == 0:
            print(f"  ✓ Generated {i+1}/{n_samples} claims...")

    # ── Save ──────────────────────────────────────────────────────────────────
    df = pd.DataFrame(records)
    df.to_parquet(OUTPUT_DIR / "claims.parquet", index=False)
    print(f"  💾 Tabular + metadata → {OUTPUT_DIR}/claims.parquet")

    with open(OUTPUT_DIR / "telemetry.json", "w") as f:
        json.dump(telemetry, f)
    print(f"  💾 Telemetry tracks  → {OUTPUT_DIR}/telemetry.json")

    # Save GPS as numpy array
    gps_array = np.array([t["track"] for t in telemetry], dtype=np.float32)
    np.save(OUTPUT_DIR / "gps_tracks.npy", gps_array)
    print(f"  💾 GPS tracks (npy)  → {OUTPUT_DIR}/gps_tracks.npy  shape={gps_array.shape}")

    # Print summary
    fraud_count = df["label"].sum()
    print(f"\n📊 Dataset Summary:")
    print(f"   Total claims   : {len(df)}")
    print(f"   Fraudulent     : {fraud_count} ({fraud_count/len(df)*100:.1f}%)")
    print(f"   Legitimate     : {len(df)-fraud_count}")
    print(f"   Features       : {len(df.columns)}")

    return df


if __name__ == "__main__":
    df = generate_dataset()
    print("\n✅ Synthetic data generation complete!")
    print(df.head(3).to_string())
