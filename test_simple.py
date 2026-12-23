#!/usr/bin/env python3
"""
Simple test to verify our backend components exist and have proper structure
"""
import os
import sys
import json

# Add the backend directory to path to import modules
sys.path.insert(0, 'backend')

def test_files_exist():
    """Verify all required files exist"""
    required_files = [
        'backend/data/presets.json',
        'backend/psych_analyzer.py',
        'backend/scoring.py',
        'backend/main.py',
        'backend/models.py'
    ]
    
    for file_path in required_files:
        assert os.path.exists(file_path), f"File {file_path} does not exist"
        print(f"✓ {file_path}")

def test_presets_content():
    """Verify presets.json has correct structure"""
    with open('backend/data/presets.json', 'r') as f:
        presets = json.load(f)
    
    assert len(presets) == 3, f"Expected 3 presets, got {len(presets)}"
    
    # Check each preset has required fields
    for i, preset in enumerate(presets):
        assert 'id' in preset, f"Preset {i} missing 'id'"
        assert 'subject' in preset, f"Preset {i} missing 'subject'"
        assert 'raw_email' in preset, f"Preset {i} missing 'raw_email'"
        
    print("✓ presets.json has correct structure")

def test_main_import():
    """Test that main.py can be imported"""
    try:
        import backend.main
        print("✓ backend/main.py imports successfully")
    except Exception as e:
        print(f"✗ Error importing backend/main.py: {e}")
        raise

def test_scoring_import():
    """Test that scoring.py can be imported"""
    try:
        import backend.scoring
        print("✓ backend/scoring.py imports successfully")
    except Exception as e:
        print(f"✗ Error importing backend/scoring.py: {e}")
        raise

def test_psych_analyzer_import():
    """Test that psych_analyzer.py can be imported"""
    try:
        import backend.psych_analyzer
        print("✓ backend/psych_analyzer.py imports successfully")
    except Exception as e:
        print(f"✗ Error importing backend/psych_analyzer.py: {e}")
        raise

if __name__ == "__main__":
    print("Running simple backend tests...")
    test_files_exist()
    test_presets_content()
    test_main_import()
    test_scoring_import()
    test_psych_analyzer_import()
    print("All tests passed! ✓")