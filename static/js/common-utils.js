/**
 * Common utility functions shared across all pages
 * Eliminates code duplication across HTML files
 */

// Show success message
function showSuccess(message) {
    const messageArea = document.getElementById('messageArea');
    if (messageArea) {
        messageArea.innerHTML = `<div class="message success">${message}</div>`;
        setTimeout(() => {
            messageArea.innerHTML = '';
        }, 5000);
    }
}

// Show error message
function showError(message) {
    const messageArea = document.getElementById('messageArea');
    if (messageArea) {
        messageArea.innerHTML = `<div class="message error">${message}</div>`;
        setTimeout(() => {
            messageArea.innerHTML = '';
        }, 5000);
    }
}

// Show message with type (success/error)
function showMessage(message, type = 'success') {
    const messageArea = document.getElementById('messageArea');
    if (messageArea) {
        const messageClass = type === 'success' ? 'success' : 'error';
        messageArea.innerHTML = `<div class="message ${messageClass}">${message}</div>`;
        setTimeout(() => {
            messageArea.innerHTML = '';
        }, 5000);
    }
}

// Logout function
function logout() {
    if (window.simpleAuth && window.simpleAuth.logout) {
        window.simpleAuth.logout();
    }
    window.location.href = '/mk/login';
}

// Close popup function
function closePopup() {
    const popup = document.getElementById('contentPopup');
    if (popup) {
        popup.classList.add('hidden');
    }
}

// Close content popup (alias for closePopup)
function closeContentPopup() {
    closePopup();
}
