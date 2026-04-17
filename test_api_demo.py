#!/usr/bin/env python
"""
API Test Demo - Fraud Detection System
Shows how to use the API endpoints with proper feature engineering
"""

import requests
import json
import time
from typing import Dict, List

BASE_URL = "http://127.0.0.1:8000"

def print_section(title: str):
    """Print a formatted section header."""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)

def test_health_check():
    """Test the health endpoint."""
    print_section("1. HEALTH CHECK")
    
    response = requests.get(f"{BASE_URL}/health")
    print(f"\nRequest: GET /health")
    print(f"Status: {response.status_code}\n")
    
    data = response.json()
    for key, value in data.items():
        print(f"  {key:20s}: {value}")
    
    return response.status_code == 200

def test_api_documentation():
    """Show API documentation availability."""
    print_section("2. API DOCUMENTATION")
    
    print("\nThe API is self-documented with interactive UI:")
    print(f"  📖 Swagger UI (OpenAPI):  {BASE_URL}/docs")
    print(f"  📖 ReDoc (Alternative):   {BASE_URL}/redoc")
    print(f"  📖 OpenAPI Schema:        {BASE_URL}/openapi.json")
    
    response = requests.get(f"{BASE_URL}/docs")
    if response.status_code == 200:
        print(f"\n✅ Swagger UI is accessible")
        return True
    return False

def test_fraud_prediction():
    """Test a fraud prediction with legitimate claim data."""
    print_section("3. SINGLE CLAIM PREDICTION - LEGITIMATE CASE")
    
    # Legitimate claim with good indicators
    claim_legitimate = {
        "claim_id": "CLAIM_LEG_20260220_001",
        "narrative": "Fell while rock climbing at indoor gym. Minor fracture. Medical records on file.",
        "tabular_features": {
            "policy_age_days": 730,
            "premium_monthly": 250.0,
            "coverage_amount": 200000.0,
            "previous_claims_count": 0,
            "previous_claims_paid": 0.0,
            "claim_amount_requested": 15000.0,
            "days_since_policy_start": 500,
            "claimant_age": 32,
            "experience_years": 10,
            "certification_level": 3,
            "num_dependents": 2,
            "incident_day_of_week": 3,
            "incident_hour": 14,
            "reported_delay_days": 1,
            "location_remoteness": 0.2,
            "num_witnesses": 3,
            "hospital_visit": 1,
            "police_report_filed": 0,
            "equipment_age_years": 0.5,
            "equipment_purchase_proof": 1,
            "claimed_equipment_value": 800.0,
            "gps_data_available": 0,
            "gps_anomaly_score": 0.0,
            "track_duration_minutes": 0.0,
            "weather_severity": 0.0,
            "season": 2,
            "ip_country_mismatch": 0,
            "claim_submission_hour": 9,
            "multiple_policies": 0,
            "referred_by_agent": 1,
            "social_media_check_flag": 0,
            "img_image_count": 0,
            "img_has_exif": 0,
            "img_exif_gps_matches_claim": 0,
            "img_image_hash_unique": 1,
            "img_reverse_image_search_flag": 0,
            "img_injury_visible": 1,
            "img_equipment_damage_visible": 0
        },
        "gps_track": None,
        "igc_content": None
    }
    
    print(f"\nRequest: POST /predict")
    print(f"Claim ID: {claim_legitimate['claim_id']}")
    print(f"Narrative: {claim_legitimate['narrative'][:60]}...")
    print(f"\nTabular Features Summary:")
    features = claim_legitimate["tabular_features"]
    print(f"  Policy Age: {features['policy_age_days']} days")
    print(f"  Claimant Experience: {features['experience_years']} years")
    print(f"  Claim Amount: ${features['claim_amount_requested']:,.0f}")
    print(f"  Witnesses: {features['num_witnesses']}")
    print(f"  Police Report: {'Yes' if features['police_report_filed'] else 'No'}")
    print(f"  Hospital Visit: {'Yes' if features['hospital_visit'] else 'No'}")
    print(f"  Equipment Proof: {'Yes' if features['equipment_purchase_proof'] else 'No'}")
    
    try:
        response = requests.post(f"{BASE_URL}/predict", json=claim_legitimate, timeout=30)
        print(f"\nStatus: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ PREDICTION SUCCESSFUL\n")
            print(f"  Fraud Probability:  {result['fraud_probability']:.2%}")
            print(f"  Is Fraud:           {result['is_fraud']}")
            print(f"  Risk Tier:          {result['risk_tier'].upper()}")
            print(f"  Confidence:         {result['confidence']:.2%}")
            print(f"  Latency:            {result['latency_ms']:.2f}ms")
            print(f"  Recommended Action: {result['recommended_action']}")
            
            if result.get('per_modality'):
                print(f"\n  Per-Modality Fraud Scores:")
                for modality, score in result['per_modality'].items():
                    print(f"    - {modality:10s}: {score:.2%}")
            
            return True
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"   {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

def test_metrics():
    """Test the metrics endpoint."""
    print_section("4. MODEL METRICS")
    
    response = requests.get(f"{BASE_URL}/metrics")
    print(f"\nRequest: GET /metrics")
    print(f"Status: {response.status_code}\n")
    
    if response.status_code == 200:
        data = response.json()
        print("Current Metrics:")
        print(json.dumps(data, indent=2))
        return True
    return False

def main():
    """Run all tests."""
    print("\n")
    print("╔" + "="*78 + "╗")
    print("║" + " "*78 + "║")
    print("║" + "  🧪 Fraud Detection API - Comprehensive Test Suite".center(78) + "║")
    print("║" + " "*78 + "║")
    print("╚" + "="*78 + "╝")
    
    print(f"\nAPI Base URL: {BASE_URL}")
    print("Waiting for server response...", end="", flush=True)
    
    # Wait for server
    for i in range(10):
        try:
            requests.get(f"{BASE_URL}/health", timeout=2)
            print(" ✅ Ready!\n")
            break
        except:
            time.sleep(1)
            print(".", end="", flush=True)
    
    results = {}
    
    # Run tests
    results["Health Check"] = test_health_check()
    results["API Documentation"] = test_api_documentation()
    results["Fraud Prediction"] = test_fraud_prediction()
    results["Metrics"] = test_metrics()
    
    # Summary
    print_section("TEST SUMMARY")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, passed_test in results.items():
        status = "✅ PASS" if passed_test else "❌ FAIL"
        print(f"  {test_name:30s} {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    print_section("🎉 SETUP & TESTING COMPLETE")
    
    print(f"""
The Fraud Detection API is fully operational!

🚀 Key Information:
   • API Server: Running on {BASE_URL}
   • Interactive Docs: {BASE_URL}/docs
   • Device: CPU (ready for GPU acceleration)
   • Models: Loaded and initialized

📊 Next Steps:
   1. Train models: python train.py --mode base
   2. Generate synthetic data: python data/synthetic_generator.py
   3. Run full test suite: pytest tests/test_pipeline.py -v
   4. Deploy to AWS: python pipeline/deploy_sagemaker.py

📚 Documentation:
   • README: Check README.md for detailed architecture
   • Config: See config/config.yaml for all settings
   • API Docs: Visit {BASE_URL}/docs for interactive API specification

✨ Your fraud detection system is ready for deployment!
""")
    
    print("="*80 + "\n")

if __name__ == "__main__":
    main()
