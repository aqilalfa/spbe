/**
 * Integration Test Script
 * Test frontend-backend connectivity
 * Run in browser console: http://localhost:3000
 */

console.log('🔍 Testing Frontend-Backend Integration...\n');

// Test 1: Backend Health Check
async function testBackendHealth() {
    console.log('1️⃣ Testing Backend Health Endpoint...');
    try {
        const response = await fetch('http://localhost:5000/api/health');
        const data = await response.json();
        console.log('✅ Backend Health:', data);
        return true;
    } catch (error) {
        console.error('❌ Backend Health Failed:', error.message);
        return false;
    }
}

// Test 2: Backend Metrics
async function testBackendMetrics() {
    console.log('\n2️⃣ Testing Backend Metrics Endpoint...');
    try {
        const response = await fetch('http://localhost:5000/api/metrics');
        const data = await response.json();
        console.log('✅ Backend Metrics:', data);
        return true;
    } catch (error) {
        console.error('❌ Backend Metrics Failed:', error.message);
        return false;
    }
}

// Test 3: CORS Configuration
async function testCORS() {
    console.log('\n3️⃣ Testing CORS Configuration...');
    try {
        const response = await fetch('http://localhost:5000/api/health', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        const corsHeaders = {
            'access-control-allow-origin': response.headers.get('access-control-allow-origin'),
            'access-control-allow-credentials': response.headers.get('access-control-allow-credentials')
        };
        console.log('✅ CORS Headers:', corsHeaders);
        return true;
    } catch (error) {
        console.error('❌ CORS Test Failed:', error.message);
        return false;
    }
}

// Test 4: Login API
async function testLogin() {
    console.log('\n4️⃣ Testing Login API...');
    try {
        const response = await fetch('http://localhost:5000/api/v1/auth/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                username: 'testuser',
                password: 'Test123!@#'
            })
        });
        
        if (response.status === 200) {
            const data = await response.json();
            console.log('✅ Login Success:', {
                access_token: data.access_token?.substring(0, 50) + '...',
                token_type: data.token_type
            });
            return { success: true, token: data.access_token };
        } else {
            const error = await response.json();
            console.error('❌ Login Failed:', error);
            return { success: false };
        }
    } catch (error) {
        console.error('❌ Login Request Failed:', error.message);
        return { success: false };
    }
}

// Test 5: Authenticated Request (Get User)
async function testAuthenticatedRequest(token) {
    console.log('\n5️⃣ Testing Authenticated Request...');
    try {
        const response = await fetch('http://localhost:5000/api/v1/auth/me', {
            method: 'GET',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            }
        });
        
        if (response.status === 200) {
            const data = await response.json();
            console.log('✅ Get User Success:', data);
            return true;
        } else {
            const error = await response.json();
            console.error('❌ Get User Failed:', error);
            return false;
        }
    } catch (error) {
        console.error('❌ Authenticated Request Failed:', error.message);
        return false;
    }
}

// Run All Tests
async function runAllTests() {
    console.log('='.repeat(60));
    console.log('🚀 Frontend-Backend Integration Test Suite');
    console.log('='.repeat(60));
    
    const results = {
        health: await testBackendHealth(),
        metrics: await testBackendMetrics(),
        cors: await testCORS(),
    };
    
    const loginResult = await testLogin();
    results.login = loginResult.success;
    
    if (loginResult.success && loginResult.token) {
        results.authenticated = await testAuthenticatedRequest(loginResult.token);
    } else {
        results.authenticated = false;
    }
    
    console.log('\n' + '='.repeat(60));
    console.log('📊 Test Results Summary:');
    console.log('='.repeat(60));
    console.log('Backend Health:', results.health ? '✅ PASS' : '❌ FAIL');
    console.log('Backend Metrics:', results.metrics ? '✅ PASS' : '❌ FAIL');
    console.log('CORS Config:', results.cors ? '✅ PASS' : '❌ FAIL');
    console.log('Login API:', results.login ? '✅ PASS' : '❌ FAIL');
    console.log('Authenticated Request:', results.authenticated ? '✅ PASS' : '❌ FAIL');
    
    const allPassed = Object.values(results).every(r => r === true);
    console.log('\n' + '='.repeat(60));
    if (allPassed) {
        console.log('✅ ALL TESTS PASSED - Frontend-Backend Integration OK!');
    } else {
        console.log('❌ SOME TESTS FAILED - Check errors above');
    }
    console.log('='.repeat(60));
    
    return results;
}

// Auto-run tests
runAllTests();
