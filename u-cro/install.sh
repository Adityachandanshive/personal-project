#!/bin/bash

# U-CRO Installation Script
# This script sets up the U-CRO environment

set -e

echo "🚀 Setting up U-CRO (Utility-Based Cloud Resource Optimizer)..."

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   print_error "This script should not be run as root"
   exit 1
fi

# Check dependencies
check_dependencies() {
    print_status "Checking dependencies..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check Python 3.9+
    if ! command -v python3 &> /dev/null; then
        print_warning "Python 3 is not installed. It's recommended for development."
    fi
    
    # Check Node.js
    if ! command -v node &> /dev/null; then
        print_warning "Node.js is not installed. It's recommended for frontend development."
    fi
    
    print_success "Dependencies check completed"
}

# Setup environment
setup_environment() {
    print_status "Setting up environment..."
    
    # Create .env file from example
    if [ ! -f "config/.env" ]; then
        cp config/.env.example config/.env
        print_warning "Created config/.env from example. Please review and update the configuration."
    fi
    
    # Create necessary directories
    mkdir -p logs
    mkdir -p data/postgres
    mkdir -p data/redis
    mkdir -p kubeconfig
    
    print_success "Environment setup completed"
}

# Install Python dependencies
install_python_deps() {
    print_status "Installing Python dependencies..."
    
    if command -v python3 &> /dev/null; then
        # Create virtual environment
        if [ ! -d "venv" ]; then
            python3 -m venv venv
        fi
        
        # Activate virtual environment and install dependencies
        source venv/bin/activate
        pip install --upgrade pip
        pip install -r backend/requirements.txt
        
        print_success "Python dependencies installed"
    else
        print_warning "Python 3 not found. Skipping Python dependencies installation."
    fi
}

# Install Node.js dependencies
install_node_deps() {
    print_status "Installing Node.js dependencies..."
    
    if command -v npm &> /dev/null; then
        cd frontend
        npm install
        cd ..
        print_success "Node.js dependencies installed"
    else
        print_warning "npm not found. Skipping Node.js dependencies installation."
    fi
}

# Build Docker images
build_images() {
    print_status "Building Docker images..."
    
    # Build backend image
    docker build -f deployment/Dockerfile.backend -t ucro-backend:latest .
    
    # Build frontend image
    docker build -f deployment/Dockerfile.frontend -t ucro-frontend:latest .
    
    print_success "Docker images built successfully"
}

# Setup database
setup_database() {
    print_status "Setting up database..."
    
    # Start PostgreSQL container
    docker-compose -f deployment/docker-compose.yml up -d postgres
    
    # Wait for PostgreSQL to be ready
    print_status "Waiting for PostgreSQL to be ready..."
    until docker-compose -f deployment/docker-compose.yml exec postgres pg_isready -U postgres > /dev/null 2>&1; do
        sleep 2
    done
    
    # Run database migrations (would be implemented with Alembic)
    print_status "Running database migrations..."
    # docker-compose -f deployment/docker-compose.yml exec backend alembic upgrade head
    
    print_success "Database setup completed"
}

# Main installation function
main() {
    echo "════════════════════════════════════════════════════════════════════════════════"
    echo "                    U-CRO Installation Script                                  "
    echo "           Utility-Based Cloud Resource Optimizer                              "
    echo "════════════════════════════════════════════════════════════════════════════════"
    echo
    
    check_dependencies
    echo
    
    setup_environment
    echo
    
    # Ask user for installation preferences
    read -p "Install Python dependencies for development? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        install_python_deps
        echo
    fi
    
    read -p "Install Node.js dependencies for frontend development? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        install_node_deps
        echo
    fi
    
    read -p "Build Docker images? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        build_images
        echo
    fi
    
    read -p "Setup database? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        setup_database
        echo
    fi
    
    print_success "U-CRO installation completed!"
    echo
    echo "📋 Next steps:"
    echo "1. Review and update config/.env with your configuration"
    echo "2. Configure cloud provider credentials"
    echo "3. Set up Kubernetes access (kubeconfig)"
    echo "4. Start the application: docker-compose -f deployment/docker-compose.yml up -d"
    echo "5. Access the dashboard at: http://localhost:3000"
    echo "6. Access the API documentation at: http://localhost:8000/docs"
    echo
    echo "📚 Documentation: https://github.com/your-org/u-cro"
    echo "🐛 Issues: https://github.com/your-org/u-cro/issues"
    echo
}

# Run main function
main "$@"
