#!/usr/bin/env python3
"""
Test script to verify vector database initialization works correctly.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_vector_db():
    """Test vector database initialization."""
    print("Testing vector database initialization...")
    
    try:
        from automation_script_agent.utils.vector_db import VectorDatabase
        
        print("1. Testing basic initialization...")
        db = VectorDatabase.initialize(force=False)
        
        if db:
            print("✅ Vector database initialized successfully!")
            print(f"   Database path: {db.get_db_path()}")
            print(f"   Collection size: {db.get_collection_size()}")
            return True
        else:
            print("❌ Vector database initialization failed")
            return False
            
    except Exception as e:
        print(f"❌ Error during vector database test: {e}")
        return False

def test_web_api():
    """Test web API endpoint."""
    print("\nTesting web API...")
    
    try:
        import requests
    except ImportError:
        print("❌ requests module not available, skipping web API test")
        return False
    
    try:
        # Test vector db initialization
        response = requests.post(
            "http://localhost:8080/api/workflow/init-vector-db",
            headers={"Content-Type": "application/json"},
            json={"force": False},
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Web API vector database initialization successful!")
            print(f"   Status: {result.get('status')}")
            print(f"   Message: {result.get('message')}")
            return True
        else:
            print(f"❌ Web API failed with status {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        if "ConnectionError" in str(type(e)):
            print("❌ Could not connect to web server at http://localhost:8080")
            print("   Please make sure the web server is running")
        else:
            print(f"❌ Error during web API test: {e}")
        return False

if __name__ == "__main__":
    print("Vector Database Test Suite")
    print("=" * 50)
    
    # Test 1: Direct vector database
    success1 = test_vector_db()
    
    # Test 2: Web API (if server is running)
    success2 = test_web_api()
    
    print("\n" + "=" * 50)
    print("Test Results:")
    print(f"  Direct DB test: {'✅ PASSED' if success1 else '❌ FAILED'}")
    print(f"  Web API test:   {'✅ PASSED' if success2 else '❌ FAILED'}")
    
    if success1 and success2:
        print("\n🎉 All tests passed! Vector database is working correctly.")
        sys.exit(0)
    elif success1:
        print("\n⚠️  Direct database works, but web API needs attention.")
        sys.exit(0)
    else:
        print("\n💥 Vector database has issues that need to be fixed.")
        sys.exit(1)
