from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "Phishing X-Ray" in response.text
    print("✓ Root endpoint test passed")

def test_static_js_endpoint():
    response = client.get("/static/app.js")
    assert response.status_code == 200
    assert "API_BASE" in response.text
    print("✓ Static JS endpoint test passed")

def test_presets_endpoint():
    response = client.get("/api/presets")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    assert "id" in data[0]
    assert "subject" in data[0]
    assert "raw_email" in data[0]
    print("✓ Presets endpoint test passed")

if __name__ == "__main__":
    try:
        test_root_endpoint()
        test_static_js_endpoint()
        test_presets_endpoint()
        print("All tests passed!")
    except Exception as e:
        print(f"Test failed: {e}")
        exit(1)