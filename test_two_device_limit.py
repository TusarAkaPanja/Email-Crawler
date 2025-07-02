#!/usr/bin/env python3
"""
Simple test for 2-device concurrent login limit
"""

import requests
import json

def test_two_device_limit():
    """Test that only 2 devices can be logged in concurrently"""
    base_url = "http://localhost:8000"
    
    test_user = {
        "email": "superadmin@baseel.com",
        "password": "Password@123"
    }
    
    print("🧪 Testing 2-Device Concurrent Login Limit")
    print("=" * 50)
    
    # Device 1: Login from "mobile"
    print("\n1. Login from Device 1 (Mobile)...")
    mobile_headers = {"User-Agent": "Mobile-App/1.0 (iPhone)"}
    device1_response = requests.post(f"{base_url}/api/auth/login/", json=test_user, headers=mobile_headers)
    
    if device1_response.status_code == 200:
        device1_data = device1_response.json()
        print("✅ Device 1 login successful!")
        device1_token = device1_data['data']['access']
    else:
        print("❌ Device 1 login failed")
        return False
    
    # Device 2: Login from "desktop"
    print("\n2. Login from Device 2 (Desktop)...")
    desktop_headers = {"User-Agent": "Desktop-App/1.0 (Windows)"}
    device2_response = requests.post(f"{base_url}/api/auth/login/", json=test_user, headers=desktop_headers)
    
    if device2_response.status_code == 200:
        device2_data = device2_response.json()
        print("✅ Device 2 login successful!")
        device2_token = device2_data['data']['access']
    else:
        print("❌ Device 2 login failed")
        return False
    
    # Device 3: Try to login from "tablet" (should fail)
    print("\n3. Attempting login from Device 3 (Tablet)...")
    tablet_headers = {"User-Agent": "Tablet-App/1.0 (iPad)"}
    device3_response = requests.post(f"{base_url}/api/auth/login/", json=test_user, headers=tablet_headers)
    
    if device3_response.status_code == 409:  # Conflict - limit exceeded
        device3_data = device3_response.json()
        print("✅ Device 3 login correctly rejected!")
        print(f"   Message: {device3_data['message']}")
    else:
        print(f"❌ Device 3 login should have been rejected but got: {device3_response.status_code}")
        return False
    
    # Check active sessions
    print("\n4. Checking active sessions...")
    headers = {"Authorization": f"Bearer {device1_token}"}
    sessions_response = requests.get(f"{base_url}/api/auth/sessions/", headers=headers)
    
    if sessions_response.status_code == 200:
        sessions_data = sessions_response.json()
        session_count = sessions_data['data']['current_active_sessions']
        max_devices = sessions_data['data']['max_concurrent_devices']
        
        print(f"✅ Active sessions: {session_count}/{max_devices}")
        
        if session_count == 2 and max_devices == 2:
            print("✅ Correct session limits!")
        else:
            print("❌ Incorrect session limits!")
            return False
    else:
        print("❌ Failed to get sessions")
        return False
    
    print("\n" + "=" * 50)
    print("🎉 Two-device limit test completed successfully!")
    print("   ✅ 2 devices can login")
    print("   ✅ 3rd device is rejected")
    print("   ✅ Proper error message shown")
    return True

if __name__ == "__main__":
    try:
        success = test_two_device_limit()
        exit(0 if success else 1)
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure Django server is running on http://localhost:8000")
        exit(1)
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        exit(1) 