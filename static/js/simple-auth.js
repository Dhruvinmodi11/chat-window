/**
 * Simplified Authentication Manager
 * Uses sessionStorage and 2-hour timer instead of JWT tokens
 */

class SimpleAuthManager {
    constructor() {
        // Use sessionStorage instead of localStorage
        this.sessionId = sessionStorage.getItem('session_id');
        this.userRole = sessionStorage.getItem('user_role');
        this.userEmail = sessionStorage.getItem('user_email');
        this.expiresAt = sessionStorage.getItem('expires_at');
        
        // Check if session expired
        this.checkSessionExpiry();
        
        // Auto-logout timer
        this.logoutTimer = null;
    }
    
    login(sessionId, userRole, userEmail, expiresIn) {
        this.sessionId = sessionId;
        this.userRole = userRole;
        this.userEmail = userEmail;
        
        // Calculate expiry time
        const expiresAt = new Date(Date.now() + (expiresIn * 1000));
        this.expiresAt = expiresAt.toISOString();
        
        // Store in sessionStorage (not localStorage)
        sessionStorage.setItem('session_id', sessionId);
        sessionStorage.setItem('user_role', userRole);
        sessionStorage.setItem('user_email', userEmail);
        sessionStorage.setItem('expires_at', this.expiresAt);
        
        // Set auto-logout timer
        this.setAutoLogoutTimer(expiresIn);
        
        console.log('SimpleAuthManager: Login successful', {
            sessionId: sessionId,
            userRole: userRole,
            userEmail: userEmail,
            expiresAt: this.expiresAt
        });
    }
    
    logout() {
        this.sessionId = null;
        this.userRole = null;
        this.userEmail = null;
        this.expiresAt = null;
        
        // Clear sessionStorage
        sessionStorage.clear();
        
        // Clear any timers
        if (this.logoutTimer) {
            clearTimeout(this.logoutTimer);
            this.logoutTimer = null;
        }
        
        console.log('SimpleAuthManager: Logout completed');
    }
    
    isAuthenticated() {
        return !!this.sessionId && !this.isSessionExpired();
    }
    
    isSessionExpired() {
        if (!this.expiresAt) return true;
        return new Date() > new Date(this.expiresAt);
    }
    
    checkSessionExpiry() {
        if (this.isSessionExpired()) {
            console.log('SimpleAuthManager: Session expired, logging out');
            this.logout();
            return false;
        }
        return true;
    }
    
    setAutoLogoutTimer(expiresIn) {
        // Clear any existing timer
        if (this.logoutTimer) {
            clearTimeout(this.logoutTimer);
        }
        
        // Auto-logout after specified time
        this.logoutTimer = setTimeout(() => {
            console.log('SimpleAuthManager: Auto-logout timer fired');
            this.logout();
            window.location.href = '/mk/login';
        }, expiresIn * 1000);
    }
    
    checkAuth() {
        if (!this.isAuthenticated()) {
            console.log('SimpleAuthManager: Not authenticated, redirecting to login');
            window.location.href = '/mk/login';
        }
    }
    
    getAuthHeaders() {
        return this.isAuthenticated() ? {
            'X-Session-ID': this.sessionId
        } : {};
    }
    
    getCurrentUser() {
        if (!this.isAuthenticated()) return null;
        
        return {
            sessionId: this.sessionId,
            role: this.userRole,
            email: this.userEmail,
            expiresAt: this.expiresAt
        };
    }
    
    redirectToDashboard() {
        if (this.userRole === 'admin') {
            window.location.href = '/mk/view-sessions';
        } else if (this.userRole === 'user' || this.userRole === 'expert') {
            window.location.href = '/mk/expert/dashboard';
        } else {
            window.location.href = '/mk/login';
        }
    }
}

// Initialize the auth manager
window.simpleAuth = new SimpleAuthManager();

// Auto-redirect if already authenticated
document.addEventListener('DOMContentLoaded', function() {
    console.log('SimpleAuthManager: DOMContentLoaded - checking authentication');
    
    const currentPath = window.location.pathname;
    const isLoginPage = currentPath === '/mk/login' || currentPath === '/mk/';
    
    if (window.simpleAuth.isAuthenticated()) {
        console.log('SimpleAuthManager: Already authenticated');
        
        // If on login page, redirect to dashboard
        if (isLoginPage) {
            console.log('SimpleAuthManager: Redirecting to dashboard');
            window.simpleAuth.redirectToDashboard();
        }
    } else {
        console.log('SimpleAuthManager: Not authenticated');
        
        // If not on login page, redirect to login
        if (!isLoginPage) {
            console.log('SimpleAuthManager: Redirecting to login');
            window.location.href = '/mk/login';
        }
    }
});
