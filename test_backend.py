import os
import sys
import json
from fastapi.testclient import TestClient
from backend.main import app

# Set the environment variable for fallback mode
os.environ["USE_FALLBACK_ONLY"] = "true"

client = TestClient(app)

def test_presets_endpoint():
    """Test that /api/presets returns valid schema"""
    response = client.get("/api/presets")
    assert response.status_code == 200
    data = response.json()
    
    # Should return 3 presets
    assert len(data) == 3
    
    # Validate each preset has required fields
    for preset in data:
        assert "id" in preset
        assert "subject" in preset
        assert "raw_email" in preset
        
    print("✓ /api/presets endpoint works correctly")

def test_analyze_endpoint():
    """Test that /api/analyze returns valid schema for all presets"""
    # Test each preset
    for i, preset in enumerate(presets_data):
        response = client.post("/api/analyze", json={"raw_email": preset["raw_email"]})
        assert response.status_code == 200
        data = response.json()
        
        # Validate response structure
        assert "trust_score" in data
        assert "verdict" in data
        assert "technical_checks" in data
        assert "url_analyses" in data
        assert "psychological_flags" in data
        
        # Validate trust score is a number
        assert isinstance(data["trust_score"], int)
        
        # Validate verdict is one of the expected values
        assert data["verdict"] in ["Safe", "Suspicious", "High Risk"]
        
        print(f"✓ /api/analyze works correctly for preset {i+1}")

# Load the presets data
with open("backend/data/presets.json", "r") as f:
    presets_data = json.load(f)

if __name__ == "__main__":
    print("Running backend tests...")
    test_presets_endpoint()
    test_analyze_endpoint()
    print("All tests passed! ✓")