#!/usr/bin/env python
"""
test_api.py
===========
Simple script to test the Fraud Detection API endpoints.
"""

import sys
import json
import time
import requests
from typing import Dict, Any

# API base URL
BASE_URL = "http://127.0.0.1:8000"

def test_health() -> bool:
    """Test the /health endpoint."""
    print("\n" + "="*70)
    print("TEST 1: Health Check Endpoint")
    print("="*70)
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"Status Code: {response.status_code}")
        data = response.json()
        print(f"Response:\n{json.dumps(data, indent=2)}")
        assert response.status_code == 200, "Health check failed"
        assert data["status"] == "healthy", "Service not healthy"
        print("✅ Health check PASSED")
        return True
    except Exception as e:
        print(f"❌ Health check FAILED: {e}")
        return False


def test_predict_single() -> bool:
    """Test single claim prediction endpoint."""
    print("\n" + "="*70)
    print("TEST 2: Single Claim Prediction")
    print("="*70)
    try:
        payload = {
            "claim_id": "CLAIM_TEST_001",
            "narrative": "Fell during paragliding near Alps. Injured leg.",
            "tabular_features": {
                "policy_age_days": 365,
                "premium_monthly": 150.0,
                "coverage_amount": 100000.0,
                "previous_claims_count": 0,
                "previous_claims_paid": 0.0,
                "claim_amount_requested": 50000.0,
                "days_since_policy_start": 180,
                "claimant_age": 35,
                "experience_years": 5,
                "certification_level": 2,
                "num_dependents": 1,
                "incident_day_of_week": 5,
                "incident_hour": 14,
                "reported_delay_days": 2,
                "location_remoteness": 0.7,
                "num_witnesses": 1,
                "hospital_visit": 1,
                "police_report_filed": 0,
                "equipment_age_years": 2.0,
                "equipment_purchase_proof": 1,
                "claimed_equipment_value": 2500.0,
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
            "gps_track": [
                [45.5236, 10.1995, 120.5, 25.3, 0.1, 1613654400],
                [45.5237, 10.1996, 121.2, 26.1, 0.2, 1613654460],
                [45.5238, 10.1997, 122.0, 27.0, 0.3, 1613654520]
            ]
        }

        response = requests.post(f"{BASE_URL}/predict", json=payload, timeout=30)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"\nResponse:\n{json.dumps(data, indent=2)}")
            print("\n✅ Prediction PASSED")
            return True
        else:
            print(f"Error Response: {response.text}")
            print(f"❌ Prediction FAILED with status {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to API server")
        return False
    except Exception as e:
        print(f"❌ Prediction test FAILED: {e}")
        return False


def test_docs() -> bool:
    """Test the interactive API documentation."""
    print("\n" + "="*70)
    print("TEST 3: API Documentation Endpoint")
    print("="*70)
    try:
        response = requests.get(f"{BASE_URL}/docs", timeout=5)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            print("✅ API docs accessible at http://127.0.0.1:8000/docs")
            return True
        else:
            print(f"❌ API docs returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Docs test FAILED: {e}")
        return False


def main():
    """Run all tests."""
    print("\n")
    print("🧪 " + "="*66)
    print("   Fraud Detection API Test Suite")
    print("   " + "="*66)
    
    # Wait for server to be ready
    print("\n⏳ Waiting for API server to be ready...")
    for i in range(30):
        try:
            requests.get(f"{BASE_URL}/health", timeout=2)
            print("✅ Server is ready!\n")
            break
        except:
            print(f"  Attempt {i+1}/30: Waiting...", end="\r")
            time.sleep(1)
    else:
        print("\n❌ Server did not respond within 30 seconds")
        return False
    
    results = {
        "health": test_health(),
        "docs": test_docs(),
        "predict": test_predict_single(),
    }
    
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {test_name.upper()}: {status}")
    
    all_passed = all(results.values())
    print("="*70)
    if all_passed:
        print("✅ ALL TESTS PASSED!")
        return True
    else:
        print("❌ SOME TESTS FAILED")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
