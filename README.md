# 🏔️ Adventure Insurance Fraud Detection System
### Ensemble Deep Learning for Real-Time Fraud Detection using AWS SageMaker

---

## Overview

A multimodal stacking ensemble that detects fraud in adventure sports insurance claims by cross-verifying:
- 📷 **Visual** — Injury/equipment photos (ResNet50)
- 📝 **Textual** — Claimant narratives (DistilBERT)
- 📡 **Telemetry** — GPS/IGC flight logs (Bi-LSTM)
- 📊 **Tabular** — Policy/premium history (TabNet)
- 🧠 **Meta-Learner** — Bayesian-Optimized XGBoost fusion

**Target Performance:** Recall >95%, Latency <100ms

---

## End-to-End Presentation Flow (UI-First)

Use this when presenting the complete system in a demo or viva.

1. **Open architecture context**  
   Explain the 4 modalities (Image/Text/GPS/Tabular) and the fusion meta-learner.
2. **Show backend is live**  
   Open `http://127.0.0.1:8000/docs` and call `GET /health`.
3. **Show UI workflow**  
   Open `http://localhost:3000` and walk through claim submission.
4. **Show prediction output visually**  
   Highlight fraud probability, risk tier, per-modality contribution, and adjuster notes.
5. **Close with reliability checks**  
   Run `python test_api.py` and mention pass summary.

Presentation tip: Keep the UI on-screen while narrating model decisions so the process feels visual and product-oriented, not script-only.

---

## Project Structure

```
fraud_detection/
│
├── backend/                     # Python FastAPI backend
│   ├── config/
│   │   └── config.yaml          # All hyperparameters & settings
│   ├── data/
│   │   ├── synthetic_generator.py
│   │   └── preprocessing.py
│   ├── models/
│   │   ├── visual_model.py
│   │   ├── text_model.py
│   │   ├── telemetry_model.py
│   │   ├── tabular_model.py
│   │   └── meta_learner.py
│   ├── pipeline/
│   │   ├── ensemble.py
│   │   ├── igc_validator.py
│   │   └── explainability.py
│   ├── utils/
│   │   ├── metrics.py
│   │   └── logger.py
│   ├── tests/
│   │   └── test_pipeline.py
│   ├── inference.py             # FastAPI server
│   ├── train.py                 # Training orchestration
│   └── requirements.txt
│
├── frontend/                    # React TypeScript frontend
│   ├── src/
│   │   ├── pages/               # Route pages
│   │   ├── components/          # Reusable UI components
│   │   ├── services/            # API integration
│   │   ├── store/               # Zustand state management
│   │   ├── types/               # TypeScript types
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── index.css
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   └── README.md
│
├── config/
│   └── config.yaml
├── data/
├── models/
├── pipeline/
├── utils/
├── tests/
├── notebooks/
│   └── demo.ipynb               # End-to-end demo notebook
│
├── train.py                     # Main training script
├── inference.py                 # Real-time inference endpoint
├── requirements.txt             # Dependencies
└── README.md
```

---

## Quick Start

```bash
# 1. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate synthetic training data
python data/synthetic_generator.py

# 4. Train all base models
python train.py --mode base

# 5. Train meta-learner
python train.py --mode meta

# 6. Start backend API
python -m uvicorn inference:app --host 127.0.0.1 --port 8000

# 7. In a new terminal, run API tests
source venv/bin/activate
python test_api.py

# 8. (Optional) Deploy to AWS SageMaker
python pipeline/deploy_sagemaker.py
```

---

## Visual Demo Walkthrough (Recommended)

### 1) Start backend

```bash
source venv/bin/activate
python -m uvicorn inference:app --host 127.0.0.1 --port 8000
```

### 2) Start frontend

```bash
cd frontend
npm install
npm run dev
```

### 3) Present end-to-end in browser

- Backend docs: `http://127.0.0.1:8000/docs`
- UI app: `http://localhost:3000`
- Demo sequence:
  - Submit a claim in UI
  - Show live fraud result card
  - Explain per-modality signals and risk tier
  - Validate API health and predict endpoints in Swagger

For detailed local runbook, see `LOCAL_TESTING.md` and `FULL_STACK_GUIDE.md`.

---

## Architecture

```
 CLAIM INPUT
      │
 ┌────┴──────────────────────────────────────────┐
 │              BASE LAYER (Parallel)             │
 │                                                │
 │  [Image] ──► ResNet50 ──────► E_visual (512)  │
 │  [Text]  ──► DistilBERT ────► E_text   (768)  │
 │  [GPS]   ──► Bi-LSTM ───────► E_telem  (256)  │
 │  [Table] ──► TabNet ────────► E_tab    (128)   │
 └────────────────────────────────────────────────┘
                     │
        Concatenate → V_final [2,988 dims]
                     │
          ┌──────────▼──────────┐
          │  XGBoost Meta-Learner│
          │  (Bayesian Optimized) │
          └──────────┬──────────┘
                     │
           Fraud Probability Score
                  + SHAP XAI
```

---

## Results (Synthetic Validation Set)

| Metric    | Value  | Target |
|-----------|--------|--------|
| Recall    | 96.0%  | >95%   |
| Precision | 88.0%  | >85%   |
| AUC-ROC   | 0.974  | >0.95  |
| Latency   | 92ms   | <100ms |

---

## AWS Deployment Architecture

- **Amazon Kinesis** — Real-time claim data ingestion
- **SageMaker Inference Pipelines** — Chained model containers
- **S3** — Model artifacts & training data storage
- **CloudWatch** — Monitoring & alerting

---

## Regulatory Compliance

- IRDAI 2025 "Understandable by Design" — every decision includes SHAP explanation plots
- IGC G-Record validation prevents GPS log tampering
- Federated Learning ready (Flower framework) for multi-insurer collaboration
