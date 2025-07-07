# Integration Examples

This document provides real-world integration scenarios for different user roles in dental practice management, showing how to effectively use the CliniDent Core Services API.

## 🏥 Scenario 1: Setting Up a New Dental Practice

### Role: Practice Manager
**Goal**: Set up a complete dental practice with staff management

#### Step 1: Practice Manager Registration
```javascript
// Frontend registration form
const registerPracticeManager = async (formData) => {
    const response = await fetch('/api/auth/register/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            email: formData.email,
            password: formData.password,
            first_name: formData.firstName,
            last_name: formData.lastName
        })
    });
    
    const result = await response.json();
    if (result.success) {
        // Show email verification message
        showEmailVerificationPrompt(result.data.user.email);
    }
    return result;
};

// Example usage
await registerPracticeManager({
    email: "manager@brightsmiles.com",
    password: "SecurePractice2025!",
    firstName: "Sarah",
    lastName: "Johnson"
});
```

#### Step 2: Email Verification
```javascript
const verifyEmail = async (email, otpCode) => {
    const response = await fetch('/api/auth/verify-email/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            email: email,
            otp: otpCode
        })
    });
    
    const result = await response.json();
    if (result.success) {
        // Email verified, proceed to login
        return true;
    }
    return false;
};
```

#### Step 3: Create Organization
```javascript
const createOrganization = async (orgData, accessToken) => {
    const response = await fetch('/api/accounts/organizations/create/', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${accessToken}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            name: orgData.name,
            organization_type: "dental_clinic",
            email: orgData.email,
            phone: orgData.phone,
            address_line_1: orgData.address,
            city: orgData.city,
            state: orgData.state,
            postal_code: orgData.zipCode,
            country: "USA",
            license_number: orgData.licenseNumber
        })
    });
    
    return await response.json();
};

// Example usage
const organizationData = {
    name: "Bright Smiles Dental Clinic",
    email: "info@brightsmiles.com",
    phone: "+1-555-123-4567",
    address: "123 Main Street",
    city: "Boston",
    state: "MA",
    zipCode: "02101",
    licenseNumber: "MA-DENTAL-2025-001"
};

const org = await createOrganization(organizationData, accessToken);
```

#### Step 4: Add Dental Staff
```javascript
const addDentist = async (dentistData, accessToken) => {
    const response = await fetch('/api/accounts/create-user/', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${accessToken}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            email: dentistData.email,
            first_name: dentistData.firstName,
            last_name: dentistData.lastName,
            role: "dentist"
        })
    });
    
    const result = await response.json();
    if (result.success) {
        // System generates password and sends via email
        console.log(`Dentist created: ${result.data.user.full_name}`);
        console.log('Login credentials sent to email');
    }
    return result;
};

// Add multiple dentists
const dentists = [
    {
        email: "dr.smith@brightsmiles.com",
        firstName: "John",
        lastName: "Smith"
    },
    {
        email: "dr.wilson@brightsmiles.com",
        firstName: "Emily",
        lastName: "Wilson"
    }
];

for (const dentist of dentists) {
    await addDentist(dentist, accessToken);
}
```

## 👨‍⚕️ Scenario 2: Dentist Daily Workflow

### Role: Dentist
**Goal**: Access profile, update information, and manage account

#### Step 1: Dentist Login
```javascript
const dentistLogin = async (email, password) => {
    const response = await fetch('/api/auth/login/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
    });
    
    const result = await response.json();
    if (result.success) {
        // Store tokens securely
        localStorage.setItem('access_token', result.data.access_token);
        localStorage.setItem('refresh_token', result.data.refresh_token);
        
        return {
            user: result.data.user,
            organization: result.data.user.organizations[0]
        };
    }
    throw new Error(result.message);
};

// Example usage
const loginData = await dentistLogin(
    "dr.smith@brightsmiles.com",
    "DentistPassword123!"
);
```

#### Step 2: View and Update Profile
```javascript
const getUserProfile = async (accessToken) => {
    const response = await fetch('/api/accounts/profile', {
        method: 'GET',
        headers: {
            'Authorization': `Bearer ${accessToken}`
        }
    });
    
    return await response.json();
};

const updateProfile = async (profileData, accessToken) => {
    const response = await fetch('/api/accounts/profile', {
        method: 'PUT',
        headers: {
            'Authorization': `Bearer ${accessToken}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(profileData)
    });
    
    return await response.json();
};

// Usage example
const profile = await getUserProfile(accessToken);
console.log('Current profile:', profile.data.user);

// Update professional information
await updateProfile({
    details: {
        license_number: "DDS-12345",
        specialization: "General Dentistry",
        years_of_experience: 8,
        phone_number: "+1-555-987-6543"
    }
}, accessToken);
```

#### Step 3: Change Password
```javascript
const changePassword = async (passwordData, accessToken) => {
    const response = await fetch('/api/accounts/change-password/', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${accessToken}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            current_password: passwordData.currentPassword,
            new_password: passwordData.newPassword,
            confirm_password: passwordData.confirmPassword
        })
    });
    
    const result = await response.json();
    if (result.success) {
        // Password changed, user needs to login again
        console.log('Password changed successfully');
        return true;
    }
    return false;
};
```

## 🔧 Scenario 3: Super Admin System Management

### Role: Super Admin
**Goal**: Monitor and manage the entire system

#### Step 1: View All Organizations
```javascript
const getAllOrganizations = async (accessToken) => {
    const response = await fetch('/api/accounts/organizations/', {
        method: 'GET',
        headers: {
            'Authorization': `Bearer ${accessToken}`
        }
    });
    
    const result = await response.json();
    if (result.success) {
        return {
            organizations: result.data.organizations,
            statistics: result.data.statistics
        };
    }
    throw new Error(result.message);
};

// Display system overview
const systemData = await getAllOrganizations(superAdminToken);
console.log(`Total Organizations: ${systemData.statistics.total_organizations}`);
console.log(`Total Members: ${systemData.statistics.total_members}`);
```

#### Step 2: Create Practice Manager for Specific Organization
```javascript
const createPracticeManagerForOrg = async (userData, orgUuid, accessToken) => {
    const response = await fetch('/api/accounts/create-user/', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${accessToken}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            email: userData.email,
            first_name: userData.firstName,
            last_name: userData.lastName,
            role: "practice_manager",
            organization_uuid: orgUuid
        })
    });
    
    return await response.json();
};

// Example: Add practice manager to specific organization
await createPracticeManagerForOrg(
    {
        email: "manager@newpractice.com",
        firstName: "Michael",
        lastName: "Johnson"
    },
    "org-uuid-456",
    superAdminToken
);
```

#### Step 3: Monitor Organization Members
```javascript
const getOrganizationMembers = async (orgUuid, accessToken) => {
    const response = await fetch(
        `/api/accounts/organizations/members/?organization_uuid=${orgUuid}`,
        {
            method: 'GET',
            headers: {
                'Authorization': `Bearer ${accessToken}`
            }
        }
    );
    
    return await response.json();
};

// Monitor specific organization
const members = await getOrganizationMembers("org-uuid-123", superAdminToken);
console.log('Organization members:', members.data.members);
```

## 🔄 Scenario 4: Token Management & Error Handling

### Automatic Token Refresh
```javascript
class ApiClient {
    constructor() {
        this.baseURL = '/api';
        this.accessToken = localStorage.getItem('access_token');
        this.refreshToken = localStorage.getItem('refresh_token');
    }
    
    async refreshAccessToken() {
        try {
            const response = await fetch(`${this.baseURL}/auth/refresh/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh: this.refreshToken })
            });
            
            const result = await response.json();
            if (result.success) {
                this.accessToken = result.data.access;
                localStorage.setItem('access_token', this.accessToken);
                return true;
            }
            return false;
        } catch (error) {
            console.error('Token refresh failed:', error);
            return false;
        }
    }
    
    async makeRequest(endpoint, options = {}) {
        let response = await fetch(`${this.baseURL}${endpoint}`, {
            ...options,
            headers: {
                'Authorization': `Bearer ${this.accessToken}`,
                'Content-Type': 'application/json',
                ...options.headers
            }
        });
        
        // Handle token expiration
        if (response.status === 401) {
            const refreshed = await this.refreshAccessToken();
            if (refreshed) {
                // Retry the request with new token
                response = await fetch(`${this.baseURL}${endpoint}`, {
                    ...options,
                    headers: {
                        'Authorization': `Bearer ${this.accessToken}`,
                        'Content-Type': 'application/json',
                        ...options.headers
                    }
                });
            } else {
                // Redirect to login
                window.location.href = '/login';
                return null;
            }
        }
        
        return response;
    }
}

// Usage
const apiClient = new ApiClient();
const response = await apiClient.makeRequest('/accounts/profile');
```

## 🔒 Scenario 5: Security & Device Management

### Force Logout from All Devices
```javascript
const forceLogoutAllDevices = async (accessToken) => {
    const response = await fetch('/api/auth/force-logout-all-devices/', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${accessToken}`,
            'Content-Type': 'application/json'
        }
    });
    
    const result = await response.json();
    if (result.success) {
        console.log(`Logged out from ${result.data.sessions_ended} devices`);
        // Current session is also ended, redirect to login
        window.location.href = '/login';
    }
    return result;
};
```

### Handle Security Errors
```javascript
const handleSecurityError = (errorResponse) => {
    switch (errorResponse.status_code) {
        case 423: // Account locked
            showModal({
                title: 'Account Locked',
                message: 'Your account has been temporarily locked due to multiple failed login attempts. Please try again in 30 minutes.',
                type: 'warning'
            });
            break;
            
        case 429: // Rate limited
            showModal({
                title: 'Too Many Attempts',
                message: 'You have made too many requests. Please wait before trying again.',
                type: 'warning'
            });
            break;
            
        case 403: // Forbidden
            if (errorResponse.message.includes('email')) {
                showEmailVerificationPrompt();
            } else {
                showModal({
                    title: 'Access Denied',
                    message: 'You do not have permission to perform this action.',
                    type: 'error'
                });
            }
            break;
    }
};
```

## 📱 Scenario 6: Mobile App Integration

### React Native Example
```javascript
import AsyncStorage from '@react-native-async-storage/async-storage';

class DentalApiService {
    constructor() {
        this.baseURL = 'https://api.clinident.com/api';
    }
    
    async login(email, password) {
        try {
            const response = await fetch(`${this.baseURL}/auth/login/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ email, password }),
            });
            
            const result = await response.json();
            
            if (result.success) {
                // Store tokens securely
                await AsyncStorage.setItem('@access_token', result.data.access_token);
                await AsyncStorage.setItem('@refresh_token', result.data.refresh_token);
                await AsyncStorage.setItem('@user_data', JSON.stringify(result.data.user));
                
                return result.data;
            } else {
                throw new Error(result.message);
            }
        } catch (error) {
            console.error('Login error:', error);
            throw error;
        }
    }
    
    async getProfile() {
        try {
            const token = await AsyncStorage.getItem('@access_token');
            const response = await fetch(`${this.baseURL}/accounts/profile`, {
                headers: {
                    'Authorization': `Bearer ${token}`,
                },
            });
            
            return await response.json();
        } catch (error) {
            console.error('Profile fetch error:', error);
            throw error;
        }
    }
}

// Usage in React Native component
const DentistProfile = () => {
    const [profile, setProfile] = useState(null);
    const apiService = new DentalApiService();
    
    useEffect(() => {
        const loadProfile = async () => {
            try {
                const profileData = await apiService.getProfile();
                if (profileData.success) {
                    setProfile(profileData.data.user);
                }
            } catch (error) {
                console.error('Failed to load profile:', error);
            }
        };
        
        loadProfile();
    }, []);
    
    return (
        <View>
            {profile && (
                <Text>{profile.full_name}</Text>
            )}
        </View>
    );
};
```

## 🔄 Scenario 7: Error Recovery Patterns

### Retry Logic for Network Errors
```javascript
const retryApiCall = async (apiCall, maxRetries = 3, delay = 1000) => {
    for (let attempt = 1; attempt <= maxRetries; attempt++) {
        try {
            return await apiCall();
        } catch (error) {
            if (attempt === maxRetries) {
                throw error;
            }
            
            // Exponential backoff
            await new Promise(resolve => setTimeout(resolve, delay * Math.pow(2, attempt - 1)));
        }
    }
};

// Usage
const getUserData = () => fetch('/api/accounts/profile', {
    headers: { 'Authorization': `Bearer ${accessToken}` }
});

const userData = await retryApiCall(getUserData);
```

### Offline Data Caching
```javascript
class OfflineDataManager {
    constructor() {
        this.cache = new Map();
    }
    
    async getCachedOrFetch(key, fetchFunction) {
        // Try to get from cache first
        if (this.cache.has(key)) {
            return this.cache.get(key);
        }
        
        try {
            // Try to fetch from API
            const data = await fetchFunction();
            this.cache.set(key, data);
            return data;
        } catch (error) {
            // Return cached data if available, even if stale
            return this.cache.get(key) || null;
        }
    }
}

const offlineManager = new OfflineDataManager();

const getProfile = async () => {
    return await offlineManager.getCachedOrFetch('user_profile', async () => {
        const response = await fetch('/api/accounts/profile', {
            headers: { 'Authorization': `Bearer ${accessToken}` }
        });
        return await response.json();
    });
};
```

## 📊 Best Practices Summary

### 1. **Token Management**
- Always store tokens securely
- Implement automatic token refresh
- Handle token expiration gracefully
- Use retry logic for authentication failures

### 2. **Error Handling**
- Implement comprehensive error handling
- Provide meaningful user feedback
- Log errors for debugging
- Handle network failures gracefully

### 3. **Security**
- Never log sensitive data
- Validate all inputs
- Implement proper HTTPS
- Handle security errors appropriately

### 4. **Performance**
- Implement caching strategies
- Use retry logic with exponential backoff
- Optimize API calls
- Handle offline scenarios

### 5. **User Experience**
- Provide clear feedback messages
- Implement loading states
- Handle edge cases gracefully
- Ensure responsive design

---

These integration examples demonstrate practical implementation patterns for the CliniDent Core Services API across different scenarios and user roles. Use these as starting points for your own integration development. 