#!/usr/bin/env python3
"""
Simple test for 2-device concurrent login limit with same-device multiple login handling
"""

import requests
import json
import time

def test_two_device_limit():
    """Test that only 2 devices can be logged in concurrently and same device multiple logins work correctly"""
    base_url = "http://localhost:8000"
    
    test_user = {
        "email": "superadmin@baseel.com",
        "password": "Password@123"
    }
    
    print("🧪 Testing 2-Device Concurrent Login Limit + Same Device Multiple Login")
    print("=" * 70)
    
    # Device 1: Login from "mobile" (first time)
    print("\n1. Login from Device 1 (Mobile) - First Time...")
    mobile_headers = {"User-Agent": "Mobile-App/1.0 (iPhone)"}
    device1_response = requests.post(f"{base_url}/api/auth/login/", json=test_user, headers=mobile_headers)
    
    if device1_response.status_code == 200:
        device1_data = device1_response.json()
        print("✅ Device 1 login successful!")
        device1_token = device1_data['data']['access']
        device1_session_id = device1_data['data']['session']['id']
    else:
        print("❌ Device 1 login failed")
        return False
    
    # Wait a moment
    time.sleep(1)
    
    # Device 1: Login AGAIN from same "mobile" (should replace previous session)
    print("\n2. Login from Device 1 (Mobile) - Second Time (same device)...")
    device1_again_response = requests.post(f"{base_url}/api/auth/login/", json=test_user, headers=mobile_headers)
    
    if device1_again_response.status_code == 200:
        device1_again_data = device1_again_response.json()
        print("✅ Device 1 second login successful!")
        device1_new_token = device1_again_data['data']['access']
        device1_new_session_id = device1_again_data['data']['session']['id']
        
        if device1_new_session_id != device1_session_id:
            print(f"✅ New session created: {device1_new_session_id} (replaced {device1_session_id})")
        else:
            print("⚠️ Same session ID - this might be unexpected")
    else:
        print("❌ Device 1 second login failed")
        return False
    
    # Device 2: Login from "desktop"
    print("\n3. Login from Device 2 (Desktop)...")
    desktop_headers = {"User-Agent": "Desktop-App/1.0 (Windows)"}
    device2_response = requests.post(f"{base_url}/api/auth/login/", json=test_user, headers=desktop_headers)
    
    if device2_response.status_code == 200:
        device2_data = device2_response.json()
        print("✅ Device 2 login successful!")
        device2_token = device2_data['data']['access']
    else:
        print("❌ Device 2 login failed")
        return False
    
    # Check active sessions (should be 2: one from mobile, one from desktop)
    print("\n4. Checking active sessions after 2 devices...")
    headers = {"Authorization": f"Bearer {device1_new_token}"}
    sessions_response = requests.get(f"{base_url}/api/auth/sessions/", headers=headers)
    
    if sessions_response.status_code == 200:
        sessions_data = sessions_response.json()
        session_count = sessions_data['data']['current_active_sessions']
        max_devices = sessions_data['data']['max_concurrent_devices']
        
        print(f"✅ Active sessions: {session_count}/{max_devices}")
        
        if session_count == 2:
            print("✅ Correct! Only 2 sessions despite multiple logins from same device")
        else:
            print(f"❌ Expected 2 sessions but got {session_count}")
            print("Sessions:")
            for session in sessions_data['data']['sessions']:
                print(f"  - {session['device']['name']} ({session['device']['type']})")
            return False
    else:
        print("❌ Failed to get sessions")
        return False
    
    # Device 3: Try to login from "tablet" (should fail)
    print("\n5. Attempting login from Device 3 (Tablet) - should fail...")
    tablet_headers = {"User-Agent": "Tablet-App/1.0 (iPad)"}
    device3_response = requests.post(f"{base_url}/api/auth/login/", json=test_user, headers=tablet_headers)
    
    if device3_response.status_code == 409:  # Conflict - limit exceeded
        device3_data = device3_response.json()
        print("✅ Device 3 login correctly rejected!")
        print(f"   Message: {device3_data['message']}")
    else:
        print(f"❌ Device 3 login should have been rejected but got: {device3_response.status_code}")
        return False
    
    # Device 1: Login THIRD time from same mobile (should still work)
    print("\n6. Login from Device 1 (Mobile) - Third Time (same device again)...")
    device1_third_response = requests.post(f"{base_url}/api/auth/login/", json=test_user, headers=mobile_headers)
    
    if device1_third_response.status_code == 200:
        print("✅ Device 1 third login successful! (Same device multiple login works)")
    else:
        print("❌ Device 1 third login failed - this should work for same device")
        return False
    
    # Final check: Should still be only 2 sessions
    print("\n7. Final session check...")
    final_sessions_response = requests.get(f"{base_url}/api/auth/sessions/", headers=headers)
    
    if final_sessions_response.status_code == 200:
        sessions_data = final_sessions_response.json()
        final_session_count = sessions_data['data']['current_active_sessions']
        
        print(f"✅ Final active sessions: {final_session_count}/{max_devices}")
        
        if final_session_count == 2:
            print("✅ Perfect! Still only 2 sessions after multiple same-device logins")
        else:
            print(f"❌ Expected 2 sessions but got {final_session_count}")
            return False
    else:
        print("❌ Failed to get final sessions")
        return False
    
    print("\n" + "=" * 70)
    print("🎉 All tests passed successfully!")
    print("   ✅ 2 different devices can login")
    print("   ✅ 3rd device is rejected")
    print("   ✅ Same device multiple logins work (replaces previous session)")
    print("   ✅ Total sessions never exceed 2")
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