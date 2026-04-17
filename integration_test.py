#!/usr/bin/env python3
"""
Integration Test: Frontend-Backend Communication
================================================

Tests the complete fraud detection flow:
1. Health check - verify backend is running
2. Single prediction - submit a claim and get fraud assessment
3. Batch prediction - submit multiple claims
4. Verify response schema matches frontend expectations
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, List, Any

API_BASE_URL = "http://127.0.0.1:8000"

def print_section(title: str):
    """Print a formatted section header"""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}\n")

def print_result(name: str, status: str, details: str = ""):
    """Print test result"""
    symbol = "✅" if status == "PASS" else "❌"
    print(f"{symbol} {name}: {status}")
    if details:
        print(f"   → {details}")

def test_health_check() -> bool:
    """Test 1: Health Check"""
    print_section("TEST 1: Backend Health Check")
    
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        
        if response.status_code != 200:
            print_result("Health Check", "FAIL", f"Status code: {response.status_code}")
            return False
        
        data = response.json()
        required_fields = ["status", "models_loaded", "device", "version"]
        
        if not all(field in data for field in required_fields):
            print_result("Health Check", "FAIL", f"Missing fields: {set(required_fields) - set(data.keys())}")
            return False
        
        print_result("Health Check", "PASS", f"Status: {data['status']}, Models Loaded: {data['models_loaded']}")
        print(f"   → Device: {data['device']}, Version: {data['version']}")
        return True
        
    except Exception as e:
        print_result("Health Check", "FAIL", str(e))
        return False

def create_test_claim() -> Dict[str, Any]:
    """Create a realistic test claim payload matching backend schema"""
    return {
        "claim_id": f"CLAIM-{int(time.time())}",
        "narrative": "Patient visited emergency room for acute abdominal pain. CT scan was performed showing acute appendicitis. Emergency appendectomy was performed under general anesthesia. Patient recovered well and discharged after 3 days with follow-up care.",
        "tabular_features": {
            "policy_age_days": 365,
            "premium_monthly": 150.0,
            "coverage_amount": 100000.0,
            "previous_claims_count": 2,
            "previous_claims_paid": 5000.0,
            "claim_amount_requested": 15000.50,
            "days_since_policy_start": 180,
            "claimant_age": 42,
            "experience_years": 15,
            "certification_level": 2,
            "num_dependents": 1,
            "incident_day_of_week": 5,
            "incident_hour": 14,
            "reported_delay_days": 2,
            "location_remoteness": 0.3,
            "num_witnesses": 2,
            "hospital_visit": 1,
            "police_report_filed": 0,
            "equipment_age_years": 2.0,
            "equipment_purchase_proof": 1,
            "claimed_equipment_value": 0.0,
            "gps_data_available": 1,
            "gps_anomaly_score": 0.1,
            "track_duration_minutes": 90.0,
            "weather_severity": 0.3,
            "season": 2,
            "ip_country_mismatch": 0,
            "claim_submission_hour": 10,
            "multiple_policies": 0,
            "referred_by_agent": 0,
            "social_media_check_flag": 0,
            "img_image_count": 4,
            "img_has_exif": 1,
            "img_exif_gps_matches_claim": 1,
            "img_image_hash_unique": 1,
            "img_reverse_image_search_flag": 0,
            "img_injury_visible": 1,
            "img_equipment_damage_visible": 1
        },
        "gps_track": [[40.7128, -74.0060, 10.0, 0.0, 0.0, int(time.time())]]
    }

def test_single_prediction() -> bool:
    """Test 2: Single Claim Prediction"""
    print_section("TEST 2: Single Claim Prediction")
    
    claim = create_test_claim()
    print(f"Submitting claim: {claim['claim_id']}")
    print(f"Narrative (preview): {claim['narrative'][:60]}...")
    print(f"Claim amount: ${claim['tabular_features']['claim_amount_requested']:,.2f}")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/predict",
            json=claim,
            timeout=10
        )
        
        if response.status_code != 200:
            print_result("Single Prediction", "FAIL", f"Status code: {response.status_code}")
            print(f"   → Response: {response.text[:200]}")
            return False
        
        data = response.json()
        
        # Validate response schema
        required_fields = [
            "claim_id", "fraud_probability", "risk_tier", "confidence", 
            "is_fraud", "per_modality", "top_fraud_signals"
        ]
        
        missing = set(required_fields) - set(data.keys())
        if missing:
            print_result("Single Prediction", "FAIL", f"Missing fields: {missing}")
            return False
        
        # Display results
        print_result("Single Prediction", "PASS")
        print(f"\n📊 FRAUD ASSESSMENT RESULTS:")
        print(f"   Claim ID: {data['claim_id']}")
        print(f"   Fraud Probability: {data['fraud_probability']:.2%}")
        print(f"   Risk Tier: {data['risk_tier']}")
        print(f"   Is Fraud: {data['is_fraud']}")
        print(f"   Confidence: {data['confidence']:.2%}")
        
        if data.get('per_modality'):
            print(f"\n📈 Per-Modality Scores:")
            for modality, score in data['per_modality'].items():
                print(f"   • {modality}: {score:.4f}")
        
        if data.get('top_fraud_signals'):
            print(f"\n⚠️ Top Fraud Signals:")
            for signal in data['top_fraud_signals'][:3]:
                print(f"   • {signal}")
        
        return True
        
    except requests.exceptions.Timeout:
        print_result("Single Prediction", "FAIL", "Request timeout (>10s)")
        return False
    except Exception as e:
        print_result("Single Prediction", "FAIL", str(e))
        return False

def test_batch_prediction() -> bool:
    """Test 3: Batch Prediction"""
    print_section("TEST 3: Batch Prediction")
    
    claims = [create_test_claim() for _ in range(3)]
    print(f"Submitting {len(claims)} claims for batch prediction")
    
    try:
        payload = {"claims": claims}
        response = requests.post(
            f"{API_BASE_URL}/predict/batch",
            json=payload,
            timeout=15
        )
        
        if response.status_code != 200:
            print_result("Batch Prediction", "FAIL", f"Status code: {response.status_code}")
            return False
        
        data = response.json()
        
        if not isinstance(data, list) or len(data) != 3:
            print_result("Batch Prediction", "FAIL", f"Expected list of 3, got {type(data)} with {len(data) if isinstance(data, list) else 'N/A'} items")
            return False
        
        print_result("Batch Prediction", "PASS")
        print(f"\n📦 BATCH RESULTS ({len(data)} claims):")
        
        for i, prediction in enumerate(data, 1):
            print(f"\n   Claim {i}:")
            print(f"      ID: {prediction.get('claim_id')}")
            print(f"      Fraud Prob: {prediction.get('fraud_probability', 0):.2%}")
            print(f"      Risk Tier: {prediction.get('risk_tier')}")
            print(f"      Is Fraud: {prediction.get('is_fraud')}")
        
        return True
        
    except requests.exceptions.Timeout:
        print_result("Batch Prediction", "FAIL", "Request timeout (>15s)")
        return False
    except Exception as e:
        print_result("Batch Prediction", "FAIL", str(e))
        return False

def main():
    """Run all integration tests"""
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + "  FRAUD DETECTION SYSTEM - INTEGRATION TEST".center(68) + "║")
    print("║" + f"  Backend: {API_BASE_URL}".ljust(68) + "║")
    print("║" + f"  Frontend: http://localhost:3000 | http://localhost:3001".ljust(68) + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "=" * 68 + "╝")
    
    results = []
    
    # Run tests
    results.append(("Health Check", test_health_check()))
    results.append(("Single Prediction", test_single_prediction()))
    results.append(("Batch Prediction", test_batch_prediction()))
    
    # Summary
    print_section("TEST SUMMARY")
    
    passed = sum(1 for _, status in results if status)
    total = len(results)
    
    for name, status in results:
        symbol = "✅" if status else "❌"
        print(f"{symbol} {name}")
    
    print(f"\n{'=' * 70}")
    print(f"  Total: {passed}/{total} tests passed")
    
    if passed == total:
        print(f"  🎉 All integration tests passed! Frontend-backend sync confirmed.")
        print(f"  ➜ Open http://localhost:3000 or http://localhost:3001 to test UI")
    else:
        print(f"  ⚠️ Some tests failed. Check errors above.")
    
    print(f"{'=' * 70}\n")
    
    return passed == total

if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
