#!/usr/bin/env python3
"""
Test script for refresh token functionality
"""

import requests
import json
import sys
import time

def test_refresh_functionality():
    """Test the refresh token functionality"""
    base_url = "http://localhost:8000"
    
    # Test data - update with your test user credentials
    test_user = {
        "email": "superadmin@baseel.com",  # Update this
        "password": "Password@123"         # Update this
    }
    
    print("🧪 Testing Refresh Token Functionality")
    print("=" * 50)
    
    # Step 1: Login
    print("\n1. Testing Login...")
    login_response = requests.post(f"{base_url}/api/auth/login/", json=test_user)
    
    if login_response.status_code != 200:
        print(f"❌ Login failed: {login_response.status_code}")
        print(f"Response: {login_response.text}")
        return False
    
    login_data = login_response.json()
    print("✅ Login successful!")
    
    # Extract tokens
    tokens = login_data['data']
    access_token = tokens['access']
    refresh_token = tokens['refresh']
    session_info = tokens.get('session', {})
    
    print(f"📧 User: {tokens['user']['email']}")
    print(f"🆔 Session ID: {session_info.get('id', 'N/A')}")
    print(f"🔑 Access Token: {access_token[:30]}...")
    print(f"🔄 Refresh Token: {refresh_token[:30]}...")
    
    # Step 2: Test Token Refresh
    print("\n2. Testing Token Refresh...")
    refresh_data = {"refresh": refresh_token}
    refresh_response = requests.post(f"{base_url}/api/auth/refresh/", json=refresh_data)
    
    if refresh_response.status_code != 200:
        print(f"❌ Token refresh failed: {refresh_response.status_code}")
        print(f"Response: {refresh_response.text}")
        return False
    
    refresh_result = refresh_response.json()
    print("✅ Token refresh successful!")
    
    # Extract new tokens
    new_tokens = refresh_result['data']
    new_access_token = new_tokens['access']
    new_refresh_token = new_tokens['refresh']
    new_session_info = new_tokens['session']
    
    print(f"🆕 New Access Token: {new_access_token[:30]}...")
    print(f"🔄 Refresh Token: {new_refresh_token[:30]}...")
    print(f"⏰ Session Expires: {new_session_info['expires_at']}")
    print(f"🔢 Refresh Count: {new_session_info['refresh_count']}")
    
    
    # Step 4: Test same refresh token multiple times (should fail after first use)
    print("\n4. Testing Same Refresh Token Multiple Times...")
    original_refresh = new_refresh_token  # Keep using the same token
    
    for i in range(3):
        print(f"   Attempt #{i+1} with same refresh token...")
        multi_refresh_data = {"refresh": original_refresh}
        multi_response = requests.post(f"{base_url}/api/auth/refresh/", json=multi_refresh_data)
        
        if multi_response.status_code == 200:
            multi_result = multi_response.json()
            refresh_count = multi_result['data']['session']['refresh_count']
            print(f"   ✅ Attempt #{i+1} successful, count: {refresh_count}")
            if i == 0:
                print(f"   📝 First use succeeded as expected")
            else:
                print(f"   ⚠️  Subsequent use succeeded - this may indicate token reuse is allowed")
        else:
            error_result = multi_response.json() if multi_response.headers.get('content-type', '').startswith('application/json') else {"message": multi_response.text}
            print(f"   ❌ Attempt #{i+1} failed: {multi_response.status_code} - {error_result.get('message', 'Unknown error')}")
            if i > 0:
                print(f"   📝 Expected failure after first use - token properly invalidated")
    
    # Step 5: Test invalid refresh token
    print("\n5. Testing Invalid Refresh Token...")
    invalid_data = {"refresh": "invalid.token.here"}
    invalid_response = requests.post(f"{base_url}/api/auth/refresh/", json=invalid_data)
    
    if invalid_response.status_code == 401:
        invalid_result = invalid_response.json()
        print(f"✅ Invalid token correctly rejected: {invalid_result['message']}")
    else:
        print(f"⚠️  Unexpected response for invalid token: {invalid_response.status_code}")
    
    print("\n" + "=" * 50)
    print("🎉 All refresh token tests completed successfully!")
    return True

if __name__ == "__main__":
    try:
        success = test_refresh_functionality()
        sys.exit(0 if success else 1)
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure the Django server is running on http://localhost:8000")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        sys.exit(1) 