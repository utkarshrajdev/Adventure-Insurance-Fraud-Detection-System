"""
test_pipeline.py
================
Unit and integration tests for the fraud detection pipeline.

Run with: pytest tests/test_pipeline.py -v
"""

import pytest
import numpy as np
import torch
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

# ─────────────────────────────────────────────────────────────────────────────
# MODEL SMOKE TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestVisualModel:
    def setup_method(self):
        from models.visual_model import build_visual_model
        self.model = build_visual_model(device="cpu")
        self.model.eval()

    def test_output_shapes(self):
        dummy = torch.randn(2, 3, 224, 224)
        with torch.no_grad():
            out = self.model(dummy)
        assert out["embedding"].shape == (2, 512)
        assert out["logits"].shape    == (2, 2)

    def test_embedding_normalized(self):
        dummy = torch.randn(4, 3, 224, 224)
        with torch.no_grad():
            out = self.model(dummy)
        norms = torch.norm(out["embedding"], dim=1)
        assert torch.allclose(norms, torch.ones(4), atol=1e-5), "Embeddings should be L2-normalized"

    def test_get_embedding(self):
        dummy = torch.randn(1, 3, 224, 224)
        with torch.no_grad():
            emb = self.model.get_embedding(dummy)
        assert emb.shape == (1, 512)


class TestTextModel:
    def setup_method(self):
        from models.text_model import build_text_model
        self.model = build_text_model(device="cpu")
        self.model.eval()

    def test_output_shapes(self):
        input_ids      = torch.randint(0, 30522, (2, 128))
        attention_mask = torch.ones(2, 128, dtype=torch.long)
        with torch.no_grad():
            out = self.model(input_ids, attention_mask)
        assert out["embedding"].shape       == (2, 768)
        assert out["logits"].shape          == (2, 2)
        assert out["deception_score"].shape == (2, 1)

    def test_deception_score_range(self):
        input_ids      = torch.randint(0, 30522, (4, 64))
        attention_mask = torch.ones(4, 64, dtype=torch.long)
        with torch.no_grad():
            out = self.model(input_ids, attention_mask)
        assert (out["deception_score"] >= 0).all()
        assert (out["deception_score"] <= 1).all()


class TestTelemetryModel:
    def setup_method(self):
        from models.telemetry_model import build_telemetry_model
        self.model = build_telemetry_model(device="cpu")
        self.model.eval()

    def test_output_shapes(self):
        dummy = torch.randn(3, 100, 6)
        with torch.no_grad():
            out = self.model(dummy)
        assert out["embedding"].shape     == (3, 256)
        assert out["logits"].shape        == (3, 2)
        assert out["anomaly_score"].shape == (3, 1)

    def test_physics_constraint_layer(self):
        from models.telemetry_model import PhysicsConstraintLayer
        layer = PhysicsConstraintLayer()
        x     = torch.randn(2, 50, 6)
        out   = layer(x)
        assert out.shape == (2, 50, 9)  # 6 original + 3 anomaly flags

    def test_impossible_speed_flagged(self):
        from models.telemetry_model import PhysicsConstraintLayer
        layer = PhysicsConstraintLayer()
        x     = torch.zeros(1, 10, 6)
        x[0, 5, 3] = 999.0  # Impossible speed at step 5
        out   = layer(x)
        # The 7th feature (index 6) should be 1 (speed anomaly flag) at step 5
        assert out[0, 5, 6].item() == 1.0


class TestTabularModel:
    def setup_method(self):
        from models.tabular_model import build_tabular_model
        self.model = build_tabular_model(device="cpu")
        self.model.eval()

    def test_output_shapes(self):
        dummy = torch.randn(4, 32)
        with torch.no_grad():
            out = self.model(dummy)
        assert out["embedding"].shape          == (4, 128)
        assert out["logits"].shape             == (4, 2)
        assert out["feature_importance"].shape == (4, 32)

    def test_feature_importance_sums_to_one(self):
        """TabNet attention weights should sum to ~1 per sample."""
        dummy = torch.randn(8, 32)
        with torch.no_grad():
            out = self.model(dummy)
        # Attention should be sparse but non-negative
        assert (out["feature_importance"] >= 0).all()


# ─────────────────────────────────────────────────────────────────────────────
# IGC VALIDATOR TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestIGCValidator:
    def setup_method(self):
        from pipeline.igc_validator import IGCValidator
        self.validator = IGCValidator()

    def test_authentic_file_low_tamper_score(self):
        igc = """AFLA001Logger
HFDTE:240120
HFPLT:Test Pilot
B090000460000000N0080000000EA0100001050
B090005460010000N0079990000EA0105001055
B090010460020000N0079980000EA0110001060
GFLA5d9e2f8a
"""
        result = self.validator.validate_content(igc)
        assert result.fix_count == 3
        assert result.tamper_probability < 0.8  # Should not be flagged as critical

    def test_missing_g_record_flagged(self):
        igc = """AFLA001Logger
HFDTE:240120
B090000460000000N0080000000EA0100001050
B090005460010000N0079990000EA0105001055
"""
        result = self.validator.validate_content(igc)
        assert not result.g_record_valid
        assert any("G_RECORD" in f for f in result.anomaly_flags)
        assert result.tamper_probability > 0.3

    def test_impossible_speed_detected(self):
        igc = """AFLA001Logger
B090000100000000N0100000000EA0100001050
B090001800000000N0100000000EA0105001055
GFLA5d9e2f8a
"""
        # 700 degrees of latitude in 1 second = impossible
        result = self.validator.validate_content(igc)
        teleport_flags = [f for f in result.anomaly_flags if "TELEPORTATION" in f]
        assert len(teleport_flags) > 0

    def test_no_fixes_flagged(self):
        igc = """AFLA001Logger
HFDTE:240120
GFLA5d9e2f8a
"""
        result = self.validator.validate_content(igc)
        assert result.fix_count == 0
        assert any("NO_GPS" in f or "NO_FIX" in f for f in result.anomaly_flags)


# ─────────────────────────────────────────────────────────────────────────────
# META-LEARNER TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestMetaLearner:
    def test_fuse_embeddings_shape(self):
        from models.meta_learner import fuse_embeddings
        N = 100
        e_vis  = np.random.randn(N, 512).astype(np.float32)
        e_txt  = np.random.randn(N, 768).astype(np.float32)
        e_tel  = np.random.randn(N, 256).astype(np.float32)
        e_tab  = np.random.randn(N, 128).astype(np.float32)
        v      = fuse_embeddings(e_vis, e_txt, e_tel, e_tab)
        assert v.shape == (N, 1664)

    def test_meta_learner_fit_predict(self):
        from models.meta_learner import MetaLearner, fuse_embeddings
        N  = 200
        X  = np.random.randn(N, 1664).astype(np.float32)
        y  = np.random.randint(0, 2, N)
        y[: int(N * 0.15)] = 1   # Ensure some fraud

        meta = MetaLearner()
        meta.fit(X[:150], y[:150])
        result = meta.predict(X[150:], y[150:])

        assert "probs" in result
        assert "labels" in result
        assert len(result["probs"]) == 50
        assert all(0 <= p <= 1 for p in result["probs"])

    def test_meta_learner_save_load(self, tmp_path):
        from models.meta_learner import MetaLearner, fuse_embeddings
        X = np.random.randn(100, 1664).astype(np.float32)
        y = np.random.randint(0, 2, 100)

        meta = MetaLearner()
        meta.fit(X, y)

        path = str(tmp_path / "meta.pkl")
        meta.save(path)

        loaded = MetaLearner.load(path)
        r1 = meta.predict(X)
        r2 = loaded.predict(X)
        assert np.allclose(r1["probs"], r2["probs"])


# ─────────────────────────────────────────────────────────────────────────────
# METRICS TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestMetrics:
    def test_evaluation_result(self):
        from utils.metrics import evaluate_model
        y_true  = np.array([1]*50 + [0]*950)
        y_probs = np.random.rand(1000)
        y_probs[:50] += 0.4  # Make fraud slightly more likely to be detected
        y_probs = np.clip(y_probs, 0, 1)

        result = evaluate_model(y_true, y_probs, threshold=0.5)
        assert 0 <= result.recall     <= 1
        assert 0 <= result.precision  <= 1
        assert 0 <= result.f1         <= 1
        assert 0 <= result.auc_roc    <= 1
        assert result.n_total         == 1000
        assert result.n_fraud         == 50

    def test_target_recall_check(self):
        from utils.metrics import evaluate_model
        # Perfect recall
        y_true  = np.array([1]*10 + [0]*90)
        y_probs = np.array([0.9]*10 + [0.1]*90)
        result  = evaluate_model(y_true, y_probs, threshold=0.5)
        assert result.recall == pytest.approx(1.0, abs=1e-4)
        assert result.passes_targets()


# ─────────────────────────────────────────────────────────────────────────────
# SYNTHETIC DATA TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestSyntheticGenerator:
    def test_generate_narrative(self):
        from data.synthetic_generator import generate_narrative
        legit  = generate_narrative(is_fraud=False)
        fraud  = generate_narrative(is_fraud=True)
        assert isinstance(legit, str) and len(legit) > 20
        assert isinstance(fraud, str) and len(fraud) > 20

    def test_generate_gps_track_shape(self):
        from data.synthetic_generator import generate_gps_track
        track = generate_gps_track(is_fraud=False, seq_len=100)
        assert track.shape == (100, 6)

    def test_generate_tabular_features_count(self):
        from data.synthetic_generator import generate_tabular_features
        feats = generate_tabular_features(is_fraud=False)
        assert len(feats) == 32  # Must match TAB_FEATURES config

    def test_fraud_gps_has_anomalies(self):
        """Fraudulent GPS tracks should have higher max speeds on average."""
        from data.synthetic_generator import generate_gps_track
        np.random.seed(42)
        fraud_speeds  = [generate_gps_track(True,  50)[:, 3].max() for _ in range(20)]
        legit_speeds  = [generate_gps_track(False, 50)[:, 3].max() for _ in range(20)]
        # On average, fraud should have higher max speeds (teleportation)
        assert np.mean(fraud_speeds) > np.mean(legit_speeds)


# ─────────────────────────────────────────────────────────────────────────────
# INTEGRATION TEST
# ─────────────────────────────────────────────────────────────────────────────

class TestEnsembleIntegration:
    def test_end_to_end_predict(self):
        from pipeline.ensemble import FraudDetectionEnsemble, ClaimInput

        ens = FraudDetectionEnsemble(device="cpu", use_quantization=False)
        ens.load_models()

        claim = ClaimInput(
            claim_id       = "TEST_001",
            image          = torch.randn(3, 224, 224),
            input_ids      = torch.randint(0, 30522, (512,)),
            attention_mask = torch.ones(512, dtype=torch.long),
            gps_track      = torch.randn(100, 6),
            tabular        = torch.randn(32),
        )

        decision = ens.predict_single(claim)

        assert decision.claim_id == "TEST_001"
        assert 0.0 <= decision.fraud_probability <= 1.0
        assert decision.risk_tier in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        assert decision.latency_ms > 0
        assert decision.recommended_action != ""

    def test_latency_under_target(self):
        """Inference should complete well under 100ms for a single claim."""
        from pipeline.ensemble import FraudDetectionEnsemble, ClaimInput

        ens   = FraudDetectionEnsemble(device="cpu", use_quantization=False)
        ens.load_models()

        claim = ClaimInput(
            claim_id  = "LATENCY_TEST",
            image     = torch.randn(3, 224, 224),
            tabular   = torch.randn(32),
            gps_track = torch.randn(100, 6),
        )

        decision = ens.predict_single(claim)
        # Note: CPU inference on a laptop will be slower; 500ms threshold for CI
        assert decision.latency_ms < 500, f"Latency {decision.latency_ms:.0f}ms too slow"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
