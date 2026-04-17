"""
explainability.py
=================
SHAP-based explainability for IRDAI 2025 "Understandable by Design" compliance.

Provides local interpretability for every fraud decision, enabling claims
adjusters to understand WHY a claim was flagged.

For each rejected/flagged claim, generates:
  - SHAP waterfall plot (top contributing features)
  - Feature attribution summary
  - Natural language explanation
  - HTML report for adjuster dashboard
"""

import numpy as np
import json
import shap
import matplotlib
matplotlib.use('Agg')   # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────────────────────────────────────────
# FEATURE NAMES
# ─────────────────────────────────────────────────────────────────────────────

# Human-readable names for the fusion vector dimensions
# [512 visual dims] + [768 text dims] + [256 telemetry dims] + [128 tabular dims]

def get_feature_names(
    n_visual: int = 512,
    n_text: int = 768,
    n_telemetry: int = 256,
    n_tabular: int = 128,
) -> List[str]:
    """Generate human-readable feature names for the fusion vector."""
    names = (
        [f"visual_{i:03d}" for i in range(n_visual)] +
        [f"text_{i:03d}" for i in range(n_text)] +
        [f"telemetry_{i:03d}" for i in range(n_telemetry)] +
        [f"tabular_{i:03d}" for i in range(n_tabular)]
    )
    return names


# High-level group labels for visualization
MODALITY_GROUPS = {
    "Visual (Image Analysis)":       (0, 512),
    "Text (Narrative Analysis)":     (512, 1280),
    "Telemetry (GPS Analysis)":      (1280, 1536),
    "Tabular (Policy Risk Factors)": (1536, 1664),
}

TABULAR_FEATURE_NAMES = [
    "Policy Age (days)", "Monthly Premium ($)", "Coverage Amount ($)",
    "Prior Claims Count", "Prior Claims Paid ($)", "Claim Amount Requested ($)",
    "Days Since Policy Start", "Claimant Age", "Experience (years)",
    "Certification Level", "Num Dependents", "Incident Day of Week",
    "Incident Hour", "Reporting Delay (days)", "Location Remoteness",
    "Num Witnesses", "Hospital Visit", "Police Report Filed",
    "Equipment Age (years)", "Equipment Purchase Proof", "Claimed Equipment Value ($)",
    "GPS Data Available", "GPS Anomaly Score", "Track Duration (min)",
    "Weather Severity", "Season", "IP Country Mismatch",
    "Claim Submission Hour", "Multiple Policies", "Referred by Agent",
    "Social Media Flag", "Image Count", "Has EXIF Data", "EXIF GPS Matches Claim",
    "Image Hash Unique", "Reverse Image Search Flag",
    "Injury Visible", "Equipment Damage Visible",
]


# ─────────────────────────────────────────────────────────────────────────────
# SHAP EXPLAINER
# ─────────────────────────────────────────────────────────────────────────────

class FraudExplainer:
    """
    SHAP-based explainability for the XGBoost meta-learner.

    Provides:
    - Per-claim local explanations (waterfall plots)
    - Global feature importance (summary plots)
    - Natural language explanations
    - HTML reports for adjuster dashboard
    """

    def __init__(
        self,
        meta_learner_model,      # Trained XGBoost model
        background_data: np.ndarray,   # Reference dataset for SHAP
        output_dir: str = "reports",
    ):
        self.model       = meta_learner_model
        self.output_dir  = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.feature_names = get_feature_names()
        self.explainer   = None

        print("🔍 Initializing SHAP TreeExplainer...")
        try:
            self.explainer = shap.TreeExplainer(
                meta_learner_model,
                data=background_data[:100],   # Background subset
                feature_names=self.feature_names,
                model_output="probability",
            )
            print("  ✅ SHAP explainer ready")
        except Exception as e:
            print(f"  ⚠️  SHAP init warning: {e}")

    def explain_claim(
        self,
        fusion_vector: np.ndarray,   # (1, 1664) fusion vector
        claim_id: str,
        fraud_probability: float,
        save_plot: bool = True,
    ) -> Dict:
        """
        Generate local SHAP explanation for a single claim.

        Returns dict with:
          top_positive_features: features pushing toward fraud
          top_negative_features: features pushing away from fraud
          modality_contributions: aggregated by modality
          natural_language_explanation: text for adjusters
          plot_path: path to saved waterfall plot
        """
        if self.explainer is None:
            return self._fallback_explanation(fraud_probability, claim_id)

        try:
            shap_values = self.explainer(fusion_vector)   # SHAPExplanation object
            sv = shap_values.values[0]                    # (1664,) SHAP values
            base_value = float(shap_values.base_values[0])
        except Exception as e:
            print(f"  ⚠️  SHAP computation failed: {e}")
            return self._fallback_explanation(fraud_probability, claim_id)

        # Top positive (fraud-pushing) features
        sorted_idx = np.argsort(np.abs(sv))[::-1]
        top_pos = [
            {"feature": self.feature_names[i], "shap_value": float(sv[i]),
             "direction": "fraud" if sv[i] > 0 else "legitimate"}
            for i in sorted_idx[:20] if sv[i] > 0
        ][:10]

        top_neg = [
            {"feature": self.feature_names[i], "shap_value": float(sv[i]),
             "direction": "legitimate"}
            for i in sorted_idx[:20] if sv[i] < 0
        ][:5]

        # Aggregate by modality
        modality_contribs = {}
        for modality, (start, end) in MODALITY_GROUPS.items():
            modality_contribs[modality] = float(sv[start:end].sum())

        # Natural language explanation
        nl_explanation = self._generate_nl_explanation(
            claim_id, fraud_probability, modality_contribs, top_pos, base_value
        )

        # Save waterfall plot
        plot_path = None
        if save_plot:
            plot_path = self._save_waterfall_plot(
                sv, base_value, fraud_probability, claim_id, top_pos[:15]
            )

        return {
            "claim_id":                    claim_id,
            "fraud_probability":           fraud_probability,
            "shap_base_value":             base_value,
            "top_positive_features":       top_pos,
            "top_negative_features":       top_neg,
            "modality_contributions":      modality_contribs,
            "natural_language_explanation": nl_explanation,
            "plot_path":                   str(plot_path) if plot_path else None,
        }

    def _generate_nl_explanation(
        self,
        claim_id: str,
        fraud_prob: float,
        modality_contribs: Dict,
        top_features: List[Dict],
        base_value: float,
    ) -> str:
        """Generate a natural language explanation for claims adjusters."""
        risk_word = {
            "CRITICAL": "very high",
            "HIGH":     "high",
            "MEDIUM":   "moderate",
            "LOW":      "low",
        }.get(
            "CRITICAL" if fraud_prob > 0.8
            else "HIGH" if fraud_prob > 0.6
            else "MEDIUM" if fraud_prob > 0.35
            else "LOW", "low"
        )

        # Find dominant modality
        dominant = max(modality_contribs, key=lambda k: modality_contribs[k])
        dominant_score = modality_contribs[dominant]

        lines = [
            f"CLAIM {claim_id} — AI FRAUD ANALYSIS SUMMARY",
            f"{'─'*50}",
            f"The AI model assigned a {risk_word} fraud probability of {fraud_prob:.1%}.",
            f"",
            f"PRIMARY DRIVER: {dominant} contributed most significantly to this score",
            f"(SHAP contribution: {dominant_score:+.3f}).",
            f"",
            f"KEY FACTORS:",
        ]

        for i, feat in enumerate(top_features[:5]):
            direction = "increases" if feat["shap_value"] > 0 else "decreases"
            lines.append(
                f"  {i+1}. {feat['feature'].replace('_', ' ').title()} "
                f"— {direction} fraud probability "
                f"(SHAP: {feat['shap_value']:+.4f})"
            )

        lines += [
            f"",
            f"MODALITY BREAKDOWN:",
        ]
        for mod, contrib in sorted(modality_contribs.items(),
                                    key=lambda x: -abs(x[1])):
            direction = "↑ supports fraud" if contrib > 0.01 else "↓ supports legitimacy" if contrib < -0.01 else "→ neutral"
            lines.append(f"  • {mod}: {direction} ({contrib:+.3f})")

        lines += [
            f"",
            f"NOTE: This is an AI-assisted assessment. Final claim decision",
            f"must be made by a qualified human adjuster in compliance with",
            f"IRDAI 2025 guidelines.",
        ]

        return '\n'.join(lines)

    def _save_waterfall_plot(
        self,
        shap_values: np.ndarray,
        base_value: float,
        final_value: float,
        claim_id: str,
        top_features: List[Dict],
        max_display: int = 15,
    ) -> Path:
        """Create and save a SHAP waterfall plot."""
        fig, ax = plt.subplots(figsize=(10, 7))

        # Get top features by absolute SHAP value
        n = min(max_display, len(top_features))
        features = top_features[:n]
        shap_vals = [f["shap_value"] for f in features]
        feat_names = [f["feature"].replace("_", " ").title()[:30] for f in features]

        colors = ["#ff4444" if v > 0 else "#4444ff" for v in shap_vals]

        bars = ax.barh(range(n), shap_vals, color=colors, alpha=0.85, edgecolor='white')

        ax.set_yticks(range(n))
        ax.set_yticklabels(feat_names, fontsize=9)
        ax.axvline(x=0, color='black', linewidth=0.8, alpha=0.5)
        ax.set_xlabel("SHAP Value (impact on fraud probability)", fontsize=10)
        ax.set_title(
            f"Fraud Decision Explanation — {claim_id}\n"
            f"Base: {base_value:.2f} → Final: {final_value:.2%}",
            fontsize=11, fontweight='bold',
        )

        # Legend
        fraud_patch  = mpatches.Patch(color='#ff4444', label='Increases fraud probability')
        legit_patch  = mpatches.Patch(color='#4444ff', label='Decreases fraud probability')
        ax.legend(handles=[fraud_patch, legit_patch], loc='lower right', fontsize=8)

        ax.grid(axis='x', alpha=0.3)
        plt.tight_layout()

        plot_path = self.output_dir / f"shap_{claim_id}.png"
        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
        plt.close()

        return plot_path

    def generate_html_report(
        self,
        explanation: Dict,
        output_path: Optional[str] = None,
    ) -> str:
        """Generate a full HTML report for the adjuster dashboard."""
        claim_id   = explanation["claim_id"]
        fraud_prob = explanation["fraud_probability"]
        risk_color = (
            "#cc0000" if fraud_prob > 0.8
            else "#ff6600" if fraud_prob > 0.6
            else "#ffcc00" if fraud_prob > 0.35
            else "#00aa00"
        )
        risk_tier = (
            "CRITICAL" if fraud_prob > 0.8
            else "HIGH" if fraud_prob > 0.6
            else "MEDIUM" if fraud_prob > 0.35
            else "LOW"
        )

        modality_rows = "\n".join(
            f"<tr><td>{m}</td><td style='color:{'red' if v>0 else 'green'}'>{v:+.4f}</td></tr>"
            for m, v in explanation.get("modality_contributions", {}).items()
        )

        top_features_rows = "\n".join(
            f"<tr><td>{f['feature']}</td>"
            f"<td style='color:{'red' if f['shap_value']>0 else 'green'}'>{f['shap_value']:+.4f}</td>"
            f"<td>{'↑ Fraud' if f['shap_value']>0 else '↓ Legitimate'}</td></tr>"
            for f in explanation.get("top_positive_features", [])[:10]
        )

        nl = explanation.get("natural_language_explanation", "").replace('\n', '<br>')

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Fraud Analysis Report — {claim_id}</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 30px; background: #f5f5f5; }}
        .header {{ background: {risk_color}; color: white; padding: 20px; border-radius: 8px; }}
        .card {{ background: white; padding: 20px; margin: 15px 0; border-radius: 8px;
                 box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #f0f0f0; font-weight: 600; }}
        .probability {{ font-size: 48px; font-weight: bold; }}
        .nl-text {{ font-family: monospace; background: #f8f8f8; padding: 15px;
                    border-radius: 4px; font-size: 12px; white-space: pre-wrap; }}
        .compliance-note {{ background: #fff3cd; border: 1px solid #ffc107;
                            padding: 10px; border-radius: 4px; margin-top: 10px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🔍 Fraud Analysis Report</h1>
        <h2>Claim ID: {claim_id}</h2>
        <p>Generated for: Claims Adjuster Review | IRDAI 2025 Compliant</p>
    </div>

    <div class="card">
        <h2>Fraud Assessment</h2>
        <div class="probability" style="color:{risk_color}">{fraud_prob:.1%}</div>
        <p><strong>Risk Tier: <span style="color:{risk_color}">{risk_tier}</span></strong></p>
        <p>Base probability: {explanation.get('shap_base_value', 0):.4f}</p>
    </div>

    <div class="card">
        <h2>Modality Contributions</h2>
        <table>
            <tr><th>Modality</th><th>SHAP Contribution</th></tr>
            {modality_rows}
        </table>
    </div>

    <div class="card">
        <h2>Top Fraud Signals</h2>
        <table>
            <tr><th>Feature</th><th>SHAP Value</th><th>Direction</th></tr>
            {top_features_rows}
        </table>
    </div>

    <div class="card">
        <h2>AI Explanation (for Adjuster)</h2>
        <div class="nl-text">{nl}</div>
        <div class="compliance-note">
            ⚠️ <strong>IRDAI 2025 Compliance Notice:</strong> This AI assessment is advisory only.
            The final claim decision must be made by a qualified human adjuster.
            This report satisfies the "Understandable by Design" explainability requirement.
        </div>
    </div>
</body>
</html>"""

        path = output_path or str(self.output_dir / f"report_{claim_id}.html")
        with open(path, 'w') as f:
            f.write(html)

        return path

    def _fallback_explanation(self, fraud_prob: float, claim_id: str) -> Dict:
        """Simple explanation when SHAP is not available."""
        return {
            "claim_id":           claim_id,
            "fraud_probability":  fraud_prob,
            "shap_base_value":    0.15,
            "top_positive_features": [],
            "top_negative_features": [],
            "modality_contributions": {
                "Visual": 0.0, "Text": 0.0, "Telemetry": 0.0, "Tabular": 0.0
            },
            "natural_language_explanation": (
                f"Claim {claim_id}: Fraud probability {fraud_prob:.1%}. "
                "Detailed SHAP explanation unavailable — model not trained."
            ),
            "plot_path": None,
        }


if __name__ == "__main__":
    print("🔍 Explainability Module Test")

    # Mock test without trained model
    import xgboost as xgb
    model = xgb.XGBClassifier(n_estimators=10, random_state=42)
    X = np.random.randn(100, 1664).astype(np.float32)
    y = (np.random.rand(100) > 0.85).astype(int)
    model.fit(X, y)

    explainer = FraudExplainer(model, X[:50], output_dir="reports/test")
    explanation = explainer.explain_claim(
        X[0:1], "CLAIM_000001", fraud_prob=0.87, save_plot=True
    )

    report_path = explainer.generate_html_report(explanation)
    print(f"\n✅ HTML report saved → {report_path}")
    print(f"   Plot saved       → {explanation.get('plot_path')}")
