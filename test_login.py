import requests

BASE_URL = 'http://localhost:8000'
AUTH_URL = f'{BASE_URL}/api/auth/login/'

"""
Test Cases:
1. Login with valid credentials plain text password 
2. Login with valid credentials encrypted password
3. Login with invalid credentials
4. Login with invalid email
5. Login with invalid password
6. Check if IP fetching is working or not
"""

class TestLogin:
    def test_login(self):
        response = requests.post(AUTH_URL, json={
            'email': 'superadmin@baseel.com',
            'password': 'Password@123'
        })
        assert response.status_code == 200
        assert response.json()['message'] == 'Login successful'
        