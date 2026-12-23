#!/usr/bin/env python3
"""
Final test to verify our backend API endpoints work correctly with USE_FALLBACK_ONLY=true
"""
import os
import sys
import json
from fastapi.testclient import TestClient

# Set the environment variable for fallback mode
os.environ["USE_FALLBACK_ONLY"] = "true"

# Add the backend directory to path to import modules
sys.path.insert(0, 'backend')

def test_api_endpoints():
    """Test both API endpoints with proper validation"""
    
    # Import the FastAPI app
    from backend.main import app
    
    # Create a test client
    client = TestClient(app)
    
    print("Testing GET /api/presets...")
    
    # Test GET /api/presets
    response = client.get("/api/presets")
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    presets = response.json()
    assert len(presets) == 3, f"Expected 3 presets, got {len(presets)}"
    
    # Verify each preset has the required fields
    for i, preset in enumerate(presets):
        assert 'id' in preset, f"Preset {i} missing 'id'"
        assert 'subject' in preset, f"Preset {i} missing 'subject'"
        assert 'raw_email' in preset, f"Preset {i} missing 'raw_email'"
    
    print("✓ GET /api/presets works correctly")
    
    # Test POST /api/analyze with each preset
    print("Testing POST /api/analyze with all presets...")
    
    # Test with legit newsletter
    legit_preset = presets[0]
    response = client.post("/api/analyze", json={"raw_email": legit_preset["raw_email"]})
    assert response.status_code == 200, f"Expected 200 for legit email, got {response.status_code}"
    
    analysis_result = response.json()
    assert "trust_score" in analysis_result, "Missing trust_score"
    assert "verdict" in analysis_result, "Missing verdict"
    assert "psychological_flags" in analysis_result, "Missing psychological_flags"
    
    # Legit email should have high trust score (>= 80)
    assert analysis_result["trust_score"] >= 80, f"Legit email should have score >= 80, got {analysis_result['trust_score']}"
    print(f"✓ Legit newsletter score: {analysis_result['trust_score']} (verdict: {analysis_result['verdict']})")
    
    # Test with internship phishing
    internship_preset = presets[1]
    response = client.post("/api/analyze", json={"raw_email": internship_preset["raw_email"]})
    assert response.status_code == 200, f"Expected 200 for internship email, got {response.status_code}"
    
    analysis_result = response.json()
    assert "trust_score" in analysis_result, "Missing trust_score"
    assert "verdict" in analysis_result, "Missing verdict"
    assert "psychological_flags" in analysis_result, "Missing psychological_flags"
    
    # Internship phishing should have low trust score (< 40)
    assert analysis_result["trust_score"] < 40, f"Internship email should have score < 40, got {analysis_result['trust_score']}"
    print(f"✓ Internship phishing score: {analysis_result['trust_score']} (verdict: {analysis_result['verdict']})")
    
    # Test with bank phishing
    bank_preset = presets[2]
    response = client.post("/api/analyze", json={"raw_email": bank_preset["raw_email"]})
    assert response.status_code == 200, f"Expected 200 for bank email, got {response.status_code}"
    
    analysis_result = response.json()
    assert "trust_score" in analysis_result, "Missing trust_score"
    assert "verdict" in analysis_result, "Missing verdict"
    assert "psychological_flags" in analysis_result, "Missing psychological_flags"
    
    # Bank phishing should have low trust score (< 40)
    assert analysis_result["trust_score"] < 40, f"Bank email should have score < 40, got {analysis_result['trust_score']}"
    print(f"✓ Bank phishing score: {analysis_result['trust_score']} (verdict: {analysis_result['verdict']})")
    
    print("✓ All API endpoints work correctly with USE_FALLBACK_ONLY=true")
    
    return True

if __name__ == "__main__":
    print("Running final backend API tests with USE_FALLBACK_ONLY=true...")
    try:
        test_api_endpoints()
        print("\n🎉 All tests passed! Backend implementation is working correctly.")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)