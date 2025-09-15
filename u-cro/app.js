// U-CRO App JavaScript
class UCROApp {
    constructor() {
        this.apiBaseUrl = 'http://localhost:8001';
        this.currentPage = 'dashboard';
        this.charts = {};
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadDashboardData();
        this.initializeCharts();
        this.checkServerConnection();
        
        // Auto-refresh data every 30 seconds
        setInterval(() => this.loadDashboardData(), 30000);
    }

    setupEventListeners() {
        // Navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                const page = e.currentTarget.dataset.page;
                this.navigateToPage(page);
            });
        });

        // Mobile menu
        document.getElementById('mobileMenuBtn').addEventListener('click', () => {
            this.toggleMobileMenu();
        });

        document.getElementById('mobileOverlay').addEventListener('click', () => {
            this.closeMobileMenu();
        });

        // Refresh button
        document.getElementById('refreshBtn').addEventListener('click', () => {
            this.refreshData();
        });

        // Dark mode toggle
        const darkModeToggle = document.getElementById('darkModeToggle');
        if (darkModeToggle) {
            darkModeToggle.addEventListener('change', (e) => {
                this.toggleDarkMode(e.target.checked);
            });
        }

        // Window resize handler
        window.addEventListener('resize', () => {
            this.handleResize();
        });
    }

    navigateToPage(page) {
        // Update navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.remove('active');
        });
        document.querySelector(`[data-page="${page}"]`).classList.add('active');

        // Update page content
        document.querySelectorAll('.page-content').forEach(content => {
            content.classList.add('hidden');
        });
        document.getElementById(`${page}Page`).classList.remove('hidden');

        // Update header
        this.updatePageHeader(page);
        this.currentPage = page;

        // Close mobile menu if open
        this.closeMobileMenu();

        // Load page-specific data
        this.loadPageData(page);
    }

    updatePageHeader(page) {
        const titles = {
            dashboard: { title: 'Dashboard', subtitle: 'Real-time cloud cost monitoring' },
            monitoring: { title: 'Monitoring', subtitle: 'Resource utilization tracking' },
            optimization: { title: 'Optimization', subtitle: 'AI-powered cost reduction' },
            reports: { title: 'Reports', subtitle: 'Detailed analytics and insights' },
            settings: { title: 'Settings', subtitle: 'Configure your preferences' }
        };

        const pageInfo = titles[page] || titles.dashboard;
        document.getElementById('pageTitle').textContent = pageInfo.title;
        document.getElementById('pageSubtitle').textContent = pageInfo.subtitle;
    }

    toggleMobileMenu() {
        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('mobileOverlay');
        
        if (window.innerWidth <= 768) {
            sidebar.classList.toggle('open');
            overlay.classList.toggle('hidden');
        }
    }

    closeMobileMenu() {
        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('mobileOverlay');
        
        sidebar.classList.remove('open');
        overlay.classList.add('hidden');
    }

    handleResize() {
        if (window.innerWidth > 768) {
            this.closeMobileMenu();
        }
        
        // Resize charts
        Object.values(this.charts).forEach(chart => {
            if (chart) chart.resize();
        });
    }

    async checkServerConnection() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/health`);
            if (response.ok) {
                this.showNotification('Connected to U-CRO server', 'success');
            } else {
                throw new Error('Server not responding');
            }
        } catch (error) {
            this.showNotification('Server connection failed. Using demo data.', 'error');
            this.useDemoData = true;
        }
    }

    async loadDashboardData() {
        if (this.useDemoData) {
            this.updateDashboardWithDemoData();
            return;
        }

        try {
            this.showLoading(true);
            
            // Load dashboard data from API
            const dashboardResponse = await fetch(`${this.apiBaseUrl}/dashboard`);
            const data = await dashboardResponse.json();
            
            this.updateDashboard(data);
            this.updateCharts(data);
            
        } catch (error) {
            console.error('Error loading dashboard data:', error);
            this.updateDashboardWithDemoData();
        } finally {
            this.showLoading(false);
        }
    }

    updateDashboard(data) {
        // Update metrics
        document.getElementById('totalCost').textContent = `$${data.overview?.total_cost?.toFixed(2) || '892.80'}`;
        document.getElementById('potentialSavings').textContent = `$${data.potential_savings?.toFixed(2) || '357.70'}`;
        document.getElementById('efficiencyScore').textContent = `${data.overview?.efficiency || 76}%`;
        document.getElementById('activeResources').textContent = data.overview?.active_resources || 3;

        // Update recommendations
        this.updateRecommendations(data.recommendations || []);
    }

    updateDashboardWithDemoData() {
        const demoData = {
            overview: {
                total_cost: 892.80,
                efficiency: 76,
                active_resources: 3
            },
            potential_savings: 357.70,
            cost_breakdown: {
                aws: 647.30,
                gcp: 189.30,
                azure: 56.20
            },
            recommendations: [
                {
                    title: "Reduce EC2 Instance Size",
                    description: "Your t3.large instances are underutilized. Consider downsizing to t3.medium.",
                    potential_savings: 234.50,
                    impact: 85,
                    priority: "high"
                },
                {
                    title: "Schedule Non-Critical Workloads",
                    description: "Schedule development environments to run only during business hours.",
                    potential_savings: 123.20,
                    impact: 92,
                    priority: "medium"
                },
                {
                    title: "Optimize Storage Usage",
                    description: "Switch from GP2 to GP3 storage for better cost efficiency.",
                    potential_savings: 67.80,
                    impact: 78,
                    priority: "low"
                }
            ]
        };

        this.updateDashboard(demoData);
        this.updateChartsWithDemoData(demoData);
    }

    updateRecommendations(recommendations) {
        const container = document.getElementById('recommendationsList');
        container.innerHTML = '';

        if (recommendations.length === 0) {
            container.innerHTML = `
                <div class="text-center py-8 text-gray-500">
                    <i class="fas fa-check-circle text-4xl mb-4"></i>
                    <p>No recommendations at this time. Your system is well optimized!</p>
                </div>
            `;
            return;
        }

        recommendations.forEach((rec, index) => {
            const priorityColors = {
                high: 'bg-red-100 text-red-800',
                medium: 'bg-yellow-100 text-yellow-800',
                low: 'bg-green-100 text-green-800'
            };

            const recElement = document.createElement('div');
            recElement.className = 'bg-gray-50 rounded-lg p-4 border-l-4 border-blue-500';
            recElement.innerHTML = `
                <div class="flex items-start justify-between">
                    <div class="flex-1">
                        <h5 class="font-semibold text-gray-900">${rec.title}</h5>
                        <p class="text-gray-600 mt-1">${rec.description}</p>
                        <div class="flex items-center mt-3 space-x-4">
                            <span class="text-sm text-green-600 font-semibold">
                                <i class="fas fa-dollar-sign mr-1"></i>
                                Save $${rec.potential_savings}/month
                            </span>
                            <span class="text-sm text-blue-600">
                                <i class="fas fa-chart-line mr-1"></i>
                                ${rec.impact}% impact
                            </span>
                            <span class="px-2 py-1 rounded-full text-xs font-medium ${priorityColors[rec.priority] || priorityColors.medium}">
                                ${rec.priority?.toUpperCase() || 'MEDIUM'}
                            </span>
                        </div>
                    </div>
                    <button class="ml-4 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 transition-colors">
                        Apply
                    </button>
                </div>
            `;
            container.appendChild(recElement);
        });
    }

    initializeCharts() {
        this.initCostChart();
        this.initTrendChart();
    }

    initCostChart() {
        const ctx = document.getElementById('costChart');
        if (!ctx) return;

        this.charts.cost = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['AWS', 'Google Cloud', 'Azure'],
                datasets: [{
                    data: [647.30, 189.30, 56.20],
                    backgroundColor: [
                        '#FF9500',
                        '#4285F4',
                        '#00BCF2'
                    ],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    }
                }
            }
        });
    }

    initTrendChart() {
        const ctx = document.getElementById('trendChart');
        if (!ctx) return;

        this.charts.trend = new Chart(ctx, {
            type: 'line',
            data: {
                labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                datasets: [{
                    label: 'Monthly Cost',
                    data: [1200, 1150, 1050, 980, 920, 893],
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: false,
                        ticks: {
                            callback: function(value) {
                                return '$' + value;
                            }
                        }
                    }
                }
            }
        });
    }

    updateCharts(data) {
        // Update cost chart
        if (this.charts.cost && data.cost_breakdown) {
            const breakdown = data.cost_breakdown;
            this.charts.cost.data.datasets[0].data = [
                breakdown.aws || 0,
                breakdown.gcp || 0,
                breakdown.azure || 0
            ];
            this.charts.cost.update();
        }
    }

    updateChartsWithDemoData(data) {
        this.updateCharts(data);
    }

    async loadPageData(page) {
        switch (page) {
            case 'monitoring':
                await this.loadMonitoringData();
                break;
            case 'optimization':
                await this.loadOptimizationData();
                break;
            case 'reports':
                await this.loadReportsData();
                break;
            default:
                break;
        }
    }

    async loadMonitoringData() {
        // Placeholder for monitoring data
        console.log('Loading monitoring data...');
    }

    async loadOptimizationData() {
        // Placeholder for optimization data
        console.log('Loading optimization data...');
    }

    async loadReportsData() {
        // Placeholder for reports data
        console.log('Loading reports data...');
    }

    async refreshData() {
        const refreshBtn = document.getElementById('refreshBtn');
        const originalContent = refreshBtn.innerHTML;
        
        refreshBtn.innerHTML = '<div class="loading"></div> Refreshing...';
        refreshBtn.disabled = true;

        try {
            await this.loadDashboardData();
            this.showNotification('Data refreshed successfully', 'success');
        } catch (error) {
            this.showNotification('Failed to refresh data', 'error');
        } finally {
            refreshBtn.innerHTML = originalContent;
            refreshBtn.disabled = false;
        }
    }

    showLoading(show) {
        // Could add loading indicators here
    }

    showNotification(message, type = 'success') {
        const container = document.getElementById('notificationContainer');
        const notification = document.createElement('div');
        
        notification.className = `notification ${type}`;
        notification.innerHTML = `
            <i class="fas fa-${type === 'success' ? 'check' : 'exclamation-triangle'} mr-2"></i>
            ${message}
        `;
        
        container.appendChild(notification);
        
        // Show notification
        setTimeout(() => notification.classList.add('show'), 100);
        
        // Hide and remove notification
        setTimeout(() => {
            notification.classList.remove('show');
            setTimeout(() => container.removeChild(notification), 300);
        }, 3000);
    }

    toggleDarkMode(enabled) {
        // Placeholder for dark mode implementation
        console.log('Dark mode:', enabled ? 'enabled' : 'disabled');
        this.showNotification(`Dark mode ${enabled ? 'enabled' : 'disabled'}`, 'success');
    }
}

// Global functions
async function runOptimization() {
    const app = window.ucroApp;
    app.showNotification('Running optimization analysis...', 'success');
    
    // Simulate optimization process
    setTimeout(() => {
        app.showNotification('Optimization complete! Found $125.50 in additional savings.', 'success');
    }, 3000);
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.ucroApp = new UCROApp();
});

// Install prompt for PWA
window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    window.deferredPrompt = e;
    
    // Show install button
    const installBtn = document.createElement('button');
    installBtn.textContent = 'Install App';
    installBtn.className = 'btn-primary fixed bottom-4 right-4 z-50';
    installBtn.onclick = () => {
        window.deferredPrompt.prompt();
        window.deferredPrompt.userChoice.then((choiceResult) => {
            if (choiceResult.outcome === 'accepted') {
                console.log('User accepted the install prompt');
            }
            window.deferredPrompt = null;
            document.body.removeChild(installBtn);
        });
    };
    
    document.body.appendChild(installBtn);
});

// Service Worker registration
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('sw.js')
            .then((registration) => {
                console.log('SW registered: ', registration);
            })
            .catch((registrationError) => {
                console.log('SW registration failed: ', registrationError);
            });
    });
}