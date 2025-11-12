// E-Commerce Dashboard JavaScript

// Global variables
let currentUser = null;
let authToken = null;

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Check authentication
    authToken = localStorage.getItem('token');
    currentUser = JSON.parse(localStorage.getItem('user') || '{}');
    
    if (!authToken) {
        redirectToLogin();
        return;
    }
    
    // Initialize based on user role
    if (currentUser.role === 'admin') {
        initializeAdminDashboard();
    } else if (currentUser.role === 'user') {
        initializeUserDashboard();
    } else {
        redirectToLogin();
    }
}

function redirectToLogin() {
    window.location.href = '/';
}

// Authentication functions
function login(username, password) {
    return fetch('/login', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ username, password })
    });
}

function register(userData) {
    return fetch('/register', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(userData)
    });
}

function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    redirectToLogin();
}

// API Helper functions
async function apiRequest(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Authorization': `Bearer ${authToken}`,
            'Content-Type': 'application/json',
            ...options.headers
        }
    };
    
    const response = await fetch(url, { ...defaultOptions, ...options });
    
    if (response.status === 401) {
        logout();
        return null;
    }
    
    return response;
}

// Utility functions
function showAlert(message, type = 'danger', duration = 5000) {
    const alertContainer = document.getElementById('alertContainer') || createAlertContainer();
    
    const alertId = 'alert-' + Date.now();
    const alertHtml = `
        <div id="${alertId}" class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    alertContainer.insertAdjacentHTML('beforeend', alertHtml);
    
    // Auto remove after duration
    if (duration > 0) {
        setTimeout(() => {
            const alertElement = document.getElementById(alertId);
            if (alertElement) {
                alertElement.remove();
            }
        }, duration);
    }
}

function createAlertContainer() {
    const container = document.createElement('div');
    container.id = 'alertContainer';
    container.className = 'position-fixed top-0 end-0 p-3';
    container.style.zIndex = '9999';
    document.body.appendChild(container);
    return container;
}

function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

function formatDate(dateString) {
    return new Date(dateString).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

function getStatusColor(status) {
    const colors = {
        'pending': 'warning',
        'processing': 'info',
        'shipped': 'primary',
        'delivered': 'success',
        'cancelled': 'danger',
        'active': 'success',
        'inactive': 'danger'
    };
    return colors[status] || 'secondary';
}

// Loading functions
function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = `
            <div class="text-center">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
            </div>
        `;
    }
}

function hideLoading(elementId, content = '') {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = content;
    }
}

// Chart helper functions
function createChart(canvasId, config) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    
    return new Chart(ctx, {
        ...config,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            ...config.options
        }
    });
}

// Admin Dashboard functions
function initializeAdminDashboard() {
    // Load dashboard data
    loadAdminDashboard();
    
    // Setup event listeners
    setupAdminEventListeners();
}

async function loadAdminDashboard() {
    try {
        const response = await apiRequest('/api/admin/dashboard');
        if (response && response.ok) {
            const data = await response.json();
            updateAdminDashboard(data);
        }
    } catch (error) {
        console.error('Error loading admin dashboard:', error);
        showAlert('Failed to load dashboard data', 'danger');
    }
}

function updateAdminDashboard(data) {
    // Update statistics
    if (data.stats) {
        updateAdminStats(data.stats);
    }
    
    // Update recent orders
    if (data.recent_orders) {
        updateRecentOrdersTable(data.recent_orders);
    }
    
    // Create charts
    if (data.top_products) {
        createAdminCharts(data);
    }
}

function updateAdminStats(stats) {
    const elements = {
        'totalUsers': stats.total_users,
        'totalProducts': stats.total_products,
        'totalOrders': stats.total_orders,
        'totalRevenue': formatCurrency(stats.total_revenue)
    };
    
    Object.entries(elements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    });
}

function updateRecentOrdersTable(orders) {
    const tbody = document.getElementById('recentOrdersTable');
    if (!tbody) return;
    
    if (orders.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">No recent orders</td></tr>';
        return;
    }
    
    tbody.innerHTML = orders.map(order => `
        <tr>
            <td>#${order.id}</td>
            <td>User ${order.user_id}</td>
            <td>${formatCurrency(order.total_amount)}</td>
            <td><span class="badge bg-${getStatusColor(order.status)}">${order.status}</span></td>
            <td>${formatDate(order.created_at)}</td>
            <td>
                <button class="btn btn-sm btn-outline-primary" onclick="viewOrder(${order.id})">
                    <i class="fas fa-eye"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

function createAdminCharts(data) {
    // Sales Chart
    createChart('salesChart', {
        type: 'line',
        data: {
            labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
            datasets: [{
                label: 'Sales',
                data: [12000, 19000, 15000, 25000, 22000, 30000],
                borderColor: '#667eea',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                tension: 0.4
            }]
        },
        options: {
            plugins: {
                legend: { display: false }
            }
        }
    });

    // Top Products Chart
    createChart('topProductsChart', {
        type: 'doughnut',
        data: {
            labels: data.top_products.map(p => p.name),
            datasets: [{
                data: data.top_products.map(p => p.total_sold),
                backgroundColor: ['#667eea', '#764ba2', '#f093fb', '#f5576c', '#4facfe']
            }]
        },
        options: {
            plugins: {
                legend: { position: 'bottom' }
            }
        }
    });
}

function setupAdminEventListeners() {
    // Add any admin-specific event listeners here
}

// User Dashboard functions
function initializeUserDashboard() {
    // Load dashboard data
    loadUserDashboard();
    
    // Setup event listeners
    setupUserEventListeners();
}

async function loadUserDashboard() {
    try {
        const response = await apiRequest('/api/user/dashboard');
        if (response && response.ok) {
            const data = await response.json();
            updateUserDashboard(data);
        }
    } catch (error) {
        console.error('Error loading user dashboard:', error);
        showAlert('Failed to load dashboard data', 'danger');
    }
}

function updateUserDashboard(data) {
    // Update user info
    if (data.user) {
        updateUserInfo(data.user);
    }
    
    // Update orders
    if (data.orders) {
        updateUserOrders(data.orders);
    }
    
    // Load products
    loadUserProducts();
}

function updateUserInfo(user) {
    const elements = {
        'welcomeUser': user.username,
        'userName': user.username,
        'profileUsername': user.username,
        'profileEmail': user.email,
        'profileUsernameDisplay': user.username
    };
    
    Object.entries(elements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    });
}

function updateUserOrders(orders) {
    const totalSpent = orders.reduce((sum, order) => sum + order.total_amount, 0);
    const pendingOrders = orders.filter(order => order.status === 'pending').length;
    
    const elements = {
        'totalOrders': orders.length,
        'totalSpent': formatCurrency(totalSpent),
        'pendingOrders': pendingOrders,
        'profileTotalOrders': orders.length,
        'profileTotalSpent': formatCurrency(totalSpent)
    };
    
    Object.entries(elements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    });
}

async function loadUserProducts() {
    try {
        const response = await fetch('/api/products');
        if (response.ok) {
            const products = await response.json();
            displayUserProducts(products.slice(0, 4)); // Show first 4 products
        }
    } catch (error) {
        console.error('Error loading products:', error);
    }
}

function displayUserProducts(products) {
    const container = document.getElementById('featuredProducts');
    if (!container) return;
    
    if (products.length === 0) {
        container.innerHTML = '<div class="col-12 text-center"><p class="text-muted">No products available</p></div>';
        return;
    }
    
    container.innerHTML = products.map(product => `
        <div class="col-lg-3 col-md-6 mb-4">
            <div class="product-card">
                <div class="product-image">
                    <i class="fas fa-box"></i>
                </div>
                <div class="product-info">
                    <h6 class="product-title">${product.name}</h6>
                    <p class="text-muted small">${product.description ? product.description.substring(0, 50) + '...' : 'No description'}</p>
                    <div class="d-flex justify-content-between align-items-center">
                        <span class="product-price">${formatCurrency(product.price)}</span>
                        <button class="btn btn-primary btn-sm" onclick="addToCart(${product.id})">
                            <i class="fas fa-cart-plus"></i>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `).join('');
}

function setupUserEventListeners() {
    // Add any user-specific event listeners here
}

// Placeholder functions for future implementation
function addToCart(productId) {
    showAlert(`Product ${productId} added to cart!`, 'success');
}

function viewOrder(orderId) {
    showAlert(`View order ${orderId} functionality will be implemented`, 'info');
}

function editUser(userId) {
    showAlert(`Edit user ${userId} functionality will be implemented`, 'info');
}

function deleteUser(userId) {
    if (confirm('Are you sure you want to delete this user?')) {
        showAlert(`Delete user ${userId} functionality will be implemented`, 'warning');
    }
}

function addProduct() {
    showAlert('Add product functionality will be implemented', 'info');
}

function editProduct(productId) {
    showAlert(`Edit product ${productId} functionality will be implemented`, 'info');
}

function deleteProduct(productId) {
    if (confirm('Are you sure you want to delete this product?')) {
        showAlert(`Delete product ${productId} functionality will be implemented`, 'warning');
    }
}

function addCategory() {
    showAlert('Add category functionality will be implemented', 'info');
}

// Export functions for global access
window.app = {
    login,
    register,
    logout,
    showAlert,
    formatCurrency,
    formatDate,
    getStatusColor,
    addToCart,
    viewOrder,
    editUser,
    deleteUser,
    addProduct,
    editProduct,
    deleteProduct,
    addCategory
};
