"""
inference.py
============
Real-time fraud detection inference endpoint.

Supports:
  1. Single claim REST API (FastAPI)
  2. Batch prediction from file
  3. AWS Kinesis stream consumer
  4. CLI for quick testing

Target: <100ms per-claim inference latency

API Endpoints:
  POST /predict        — Predict single claim
  POST /predict/batch  — Predict multiple claims
  GET  /health         — Health check + model status
  GET  /metrics        — Current model performance metrics
"""

import time
import json
import argparse
import numpy as np
import torch
from pathlib import Path
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from pipeline.ensemble import FraudDetectionEnsemble, ClaimInput, FraudDecision
from utils.metrics     import MetricsTracker
from utils.logger      import get_logger

# ── Config ───────────────────────────────────────────────────────────────────
import yaml
CONFIG_PATH = Path(__file__).parent / "config" / "config.yaml"
with open(CONFIG_PATH) as f:
    CFG = yaml.safe_load(f)

logger = get_logger("inference")


# ─────────────────────────────────────────────────────────────────────────────
# REQUEST / RESPONSE SCHEMAS
# ─────────────────────────────────────────────────────────────────────────────

class TabularFeatures(BaseModel):
    """Structured tabular features for a claim."""
    policy_age_days:          float = 365
    premium_monthly:          float = 150.0
    coverage_amount:          float = 100000.0
    previous_claims_count:    int   = 0
    previous_claims_paid:     float = 0.0
    claim_amount_requested:   float = 50000.0
    days_since_policy_start:  int   = 180
    claimant_age:             int   = 35
    experience_years:         int   = 5
    certification_level:      int   = 2
    num_dependents:           int   = 1
    incident_day_of_week:     int   = 5
    incident_hour:            int   = 14
    reported_delay_days:      int   = 2
    location_remoteness:      float = 0.7
    num_witnesses:            int   = 1
    hospital_visit:           int   = 1
    police_report_filed:      int   = 0
    equipment_age_years:      float = 2.0
    equipment_purchase_proof: int   = 1
    claimed_equipment_value:  float = 2500.0
    gps_data_available:       int   = 1
    gps_anomaly_score:        float = 0.1
    track_duration_minutes:   float = 90.0
    weather_severity:         float = 0.3
    season:                   int   = 2
    ip_country_mismatch:      int   = 0
    claim_submission_hour:    int   = 10
    multiple_policies:        int   = 0
    referred_by_agent:        int   = 0
    social_media_check_flag:  int   = 0
    img_image_count:          int   = 4
    img_has_exif:             int   = 1
    img_exif_gps_matches_claim: int = 1
    img_image_hash_unique:    int   = 1
    img_reverse_image_search_flag: int = 0
    img_injury_visible:       int   = 1
    img_equipment_damage_visible: int = 1


class ClaimRequest(BaseModel):
    """API request payload for a single claim prediction."""
    claim_id:         str
    narrative:        Optional[str]           = None
    tabular_features: Optional[TabularFeatures] = None
    gps_track:        Optional[List[List[float]]] = Field(
        None, description="GPS track as list of [lat, lon, alt, speed, vspeed, dt] rows"
    )
    igc_content:      Optional[str]           = None
    # Note: images submitted as base64 in production; omitted here for simplicity


class FraudResponse(BaseModel):
    """API response for fraud prediction."""
    claim_id:           str
    fraud_probability:  float
    is_fraud:           bool
    risk_tier:          str
    confidence:         float
    latency_ms:         float
    recommended_action: str
    per_modality:       Dict[str, float]
    igc_tamper_prob:    float
    igc_flags:          List[str]
    top_fraud_signals:  List[Dict]
    adjuster_notes:     str


class BatchRequest(BaseModel):
    claims: List[ClaimRequest]


class HealthResponse(BaseModel):
    status:       str
    models_loaded: bool
    device:       str
    version:      str


# ─────────────────────────────────────────────────────────────────────────────
# APP SETUP
# ─────────────────────────────────────────────────────────────────────────────

app     = FastAPI(
    title       = "Adventure Insurance Fraud Detection API",
    description = "Real-time multimodal fraud detection for adventure sports insurance claims",
    version     = "1.0.0",
    docs_url    = "/docs",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins  = ["*"],
    allow_methods  = ["*"],
    allow_headers  = ["*"],
)

# Global ensemble instance
ensemble: Optional[FraudDetectionEnsemble] = None
metrics_tracker = MetricsTracker()


@app.on_event("startup")
async def startup_event():
    """Load models on server startup."""
    global ensemble
    logger.info("🚀 Starting fraud detection service...")
    device   = "cuda" if torch.cuda.is_available() else "cpu"
    ensemble = FraudDetectionEnsemble(device=device, use_quantization=True)
    ensemble.load_models()
    logger.info("✅ Fraud detection service ready")


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status        = "healthy",
        models_loaded = ensemble is not None and ensemble._models_loaded,
        device        = "cuda" if torch.cuda.is_available() else "cpu",
        version       = "1.0.0",
    )


@app.get("/metrics")
async def get_metrics():
    """Return current model performance metrics."""
    return metrics_tracker.get_summary()


@app.post("/predict", response_model=FraudResponse)
async def predict_claim(
    request: ClaimRequest,
    background_tasks: BackgroundTasks,
) -> FraudResponse:
    """
    Predict fraud probability for a single insurance claim.

    Returns fraud probability, risk tier, and top fraud signals.
    Target latency: < 100ms
    """
    if ensemble is None:
        raise HTTPException(status_code=503, detail="Models not loaded")

    try:
        claim = _build_claim_input(request)
        decision = ensemble.predict_single(claim)

        # Track in background
        background_tasks.add_task(
            metrics_tracker.record,
            fraud_prob = decision.fraud_probability,
            latency_ms = decision.latency_ms,
            claim_id   = decision.claim_id,
        )

        return _decision_to_response(decision)

    except Exception as e:
        logger.error(f"Prediction error for {request.claim_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/predict/batch", response_model=List[FraudResponse])
async def predict_batch(request: BatchRequest) -> List[FraudResponse]:
    """
    Predict fraud probability for multiple claims.
    Max batch size: 100 claims.
    """
    if ensemble is None:
        raise HTTPException(status_code=503, detail="Models not loaded")

    if len(request.claims) > 100:
        raise HTTPException(status_code=400, detail="Max batch size is 100")

    claims    = [_build_claim_input(r) for r in request.claims]
    decisions = ensemble.predict_batch(claims)
    return [_decision_to_response(d) for d in decisions]


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _build_claim_input(request: ClaimRequest) -> ClaimInput:
    """Convert API request to ClaimInput for the ensemble."""
    # Tabular features
    tabular_tensor = None
    if request.tabular_features:
        tab_dict      = request.tabular_features.dict()
        tabular_array = np.array(list(tab_dict.values()), dtype=np.float32)
        tabular_tensor = torch.tensor(tabular_array, dtype=torch.float32)

    # GPS track
    gps_tensor = None
    if request.gps_track:
        gps_array  = np.array(request.gps_track, dtype=np.float32)
        # Pad or truncate to SEQ_LEN
        seq_len = CFG["data"]["telemetry_seq_len"]
        if len(gps_array) < seq_len:
            pad = np.zeros((seq_len - len(gps_array), gps_array.shape[1]))
            gps_array = np.vstack([gps_array, pad])
        else:
            gps_array = gps_array[:seq_len]
        gps_tensor = torch.tensor(gps_array, dtype=torch.float32)

    # Text tokenization
    input_ids, attention_mask = None, None
    if request.narrative:
        from transformers import DistilBertTokenizer
        tokenizer = DistilBertTokenizer.from_pretrained("distilbert-base-uncased")
        enc       = tokenizer(
            request.narrative,
            max_length  = CFG["data"]["max_text_length"],
            padding     = "max_length",
            truncation  = True,
            return_tensors = "pt",
        )
        input_ids      = enc["input_ids"].squeeze(0)
        attention_mask = enc["attention_mask"].squeeze(0)

    return ClaimInput(
        claim_id       = request.claim_id,
        narrative      = request.narrative,
        tabular        = tabular_tensor,
        gps_track      = gps_tensor,
        input_ids      = input_ids,
        attention_mask = attention_mask,
        igc_content    = request.igc_content,
    )


def _decision_to_response(decision: FraudDecision) -> FraudResponse:
    return FraudResponse(
        claim_id           = decision.claim_id,
        fraud_probability  = round(decision.fraud_probability, 4),
        is_fraud           = decision.is_fraud,
        risk_tier          = decision.risk_tier,
        confidence         = round(decision.confidence, 4),
        latency_ms         = round(decision.latency_ms, 2),
        recommended_action = decision.recommended_action,
        per_modality       = {
            "visual":    round(decision.visual_fraud_prob, 4),
            "text":      round(decision.text_fraud_prob, 4),
            "telemetry": round(decision.telemetry_fraud_prob, 4),
            "tabular":   round(decision.tabular_fraud_prob, 4),
        },
        igc_tamper_prob  = round(decision.igc_tamper_prob, 4),
        igc_flags        = decision.igc_flags,
        top_fraud_signals = decision.top_fraud_signals,
        adjuster_notes   = decision.adjuster_notes,
    )


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def run_cli_prediction(args):
    """Run a test prediction from the command line."""
    print("🔍 Running CLI fraud prediction...")
    device   = "cuda" if torch.cuda.is_available() else "cpu"
    ens      = FraudDetectionEnsemble(device=device)
    ens.load_models()

    # Create test claim
    claim = ClaimInput(
        claim_id       = args.claim_id or "CLI_TEST_001",
        image          = torch.randn(3, 224, 224),
        input_ids      = torch.randint(0, 30522, (512,)),
        attention_mask = torch.ones(512, dtype=torch.long),
        gps_track      = torch.randn(100, 6),
        tabular        = torch.randn(38),
    )

    decision = ens.predict_single(claim)
    print(decision)

    # Save JSON
    output_path = f"reports/{decision.claim_id}_decision.json"
    Path("reports").mkdir(exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(decision.to_dict(), f, indent=2)
    print(f"💾 Decision saved → {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode",     choices=["api", "cli"], default="api")
    parser.add_argument("--host",     default="0.0.0.0")
    parser.add_argument("--port",     type=int, default=8080)
    parser.add_argument("--claim-id", default=None)
    args = parser.parse_args()

    if args.mode == "api":
        print(f"🚀 Starting API server at http://{args.host}:{args.port}")
        uvicorn.run(app, host=args.host, port=args.port)
    else:
        run_cli_prediction(args)
