@echo off
REM U-CRO Installation Script for Windows
REM This script sets up the U-CRO environment on Windows

echo ========================================================================
echo                    U-CRO Installation Script
echo           Utility-Based Cloud Resource Optimizer
echo ========================================================================
echo.

REM Check if Docker is installed
where docker >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Docker is not installed. Please install Docker Desktop first.
    echo Download from: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM Check if Docker Compose is installed
where docker-compose >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Docker Compose is not installed. Please install Docker Compose first.
    pause
    exit /b 1
)

echo [INFO] Docker and Docker Compose found!
echo.

REM Create environment file
if not exist "config\.env" (
    copy "config\.env.example" "config\.env"
    echo [WARNING] Created config\.env from example. Please review and update the configuration.
    echo.
)

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "data" mkdir data
if not exist "data\postgres" mkdir data\postgres
if not exist "data\redis" mkdir data\redis
if not exist "kubeconfig" mkdir kubeconfig

echo [INFO] Environment setup completed.
echo.

REM Ask user for preferences
set /p build_images="Build Docker images? (y/n): "
if /i "%build_images%"=="y" (
    echo [INFO] Building Docker images...
    docker build -f deployment\Dockerfile.backend -t ucro-backend:latest .
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to build backend image
        pause
        exit /b 1
    )
    
    docker build -f deployment\Dockerfile.frontend -t ucro-frontend:latest .
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to build frontend image
        pause
        exit /b 1
    )
    
    echo [SUCCESS] Docker images built successfully!
    echo.
)

set /p setup_db="Setup database? (y/n): "
if /i "%setup_db%"=="y" (
    echo [INFO] Setting up database...
    docker-compose -f deployment\docker-compose.yml up -d postgres
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to start PostgreSQL
        pause
        exit /b 1
    )
    
    echo [INFO] Waiting for PostgreSQL to be ready...
    timeout /t 10 /nobreak >nul
    echo [SUCCESS] Database setup completed!
    echo.
)

echo [SUCCESS] U-CRO installation completed!
echo.
echo Next steps:
echo 1. Review and update config\.env with your configuration
echo 2. Configure cloud provider credentials
echo 3. Set up Kubernetes access (kubeconfig)
echo 4. Start the application: docker-compose -f deployment\docker-compose.yml up -d
echo 5. Access the dashboard at: http://localhost:3000
echo 6. Access the API documentation at: http://localhost:8000/docs
echo.
echo Documentation: https://github.com/your-org/u-cro
echo Issues: https://github.com/your-org/u-cro/issues
echo.
pause
