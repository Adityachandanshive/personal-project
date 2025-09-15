# U-CRO Cross-Platform Build Script for Windows
# Builds the app for Android, Windows, macOS, and Linux

param(
    [string]$Platform = "all",
    [switch]$Clean,
    [switch]$Help
)

# Colors for output
$Red = "`e[31m"
$Green = "`e[32m"
$Yellow = "`e[33m"
$Blue = "`e[34m"
$Reset = "`e[0m"

function Write-Status {
    param([string]$Message)
    Write-Host "${Blue}[INFO]${Reset} $Message"
}

function Write-Success {
    param([string]$Message)
    Write-Host "${Green}[SUCCESS]${Reset} $Message"
}

function Write-Warning {
    param([string]$Message)
    Write-Host "${Yellow}[WARNING]${Reset} $Message"
}

function Write-Error {
    param([string]$Message)
    Write-Host "${Red}[ERROR]${Reset} $Message"
}

function Test-Flutter {
    Write-Status "Checking Flutter installation..."
    try {
        $flutterVersion = flutter --version 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host $flutterVersion
            Write-Success "Flutter is installed"
            return $true
        }
    }
    catch {
        Write-Error "Flutter is not installed or not in PATH"
        Write-Host "Please install Flutter from: https://flutter.dev/docs/get-started/install"
        return $false
    }
}

function Invoke-CleanBuild {
    Write-Status "Cleaning previous builds..."
    flutter clean
    if (Test-Path "build") {
        Remove-Item -Path "build" -Recurse -Force
    }
    Write-Success "Clean completed"
}

function Get-Dependencies {
    Write-Status "Getting Flutter dependencies..."
    flutter pub get
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Dependencies downloaded successfully"
        return $true
    } else {
        Write-Error "Failed to get dependencies"
        return $false
    }
}

function Enable-Desktop {
    Write-Status "Enabling desktop platforms..."
    flutter config --enable-windows-desktop
    flutter config --enable-macos-desktop  
    flutter config --enable-linux-desktop
    Write-Success "Desktop platforms enabled"
}

function Build-Android {
    Write-Status "Building for Android..."
    
    # Build APK
    Write-Status "Building APK..."
    flutter build apk --release
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Android APK built successfully"
        Write-Host "📱 APK location: build\app\outputs\flutter-apk\app-release.apk"
    } else {
        Write-Error "Failed to build Android APK"
        return $false
    }
    
    # Build App Bundle
    Write-Status "Building App Bundle..."
    flutter build appbundle --release
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Android App Bundle built successfully"
        Write-Host "📦 Bundle location: build\app\outputs\bundle\release\app-release.aab"
    } else {
        Write-Warning "Failed to build Android App Bundle"
    }
    
    return $true
}

function Build-Windows {
    Write-Status "Building for Windows..."
    flutter build windows --release
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Windows app built successfully"
        Write-Host "🖥️ Windows build location: build\windows\x64\runner\Release\"
        return $true
    } else {
        Write-Error "Failed to build Windows app"
        return $false
    }
}

function Build-MacOS {
    Write-Warning "macOS builds are not supported on Windows"
    Write-Status "To build for macOS, run this script on a macOS machine"
    return $false
}

function Build-Linux {
    Write-Warning "Linux builds are not fully supported on Windows"
    Write-Status "To build for Linux, run this script on a Linux machine"
    return $false
}

function New-Packages {
    Write-Status "Creating distribution packages..."
    
    # Create releases directory
    if (-not (Test-Path "releases")) {
        New-Item -ItemType Directory -Path "releases" | Out-Null
    }
    
    # Android
    $apkPath = "build\app\outputs\flutter-apk\app-release.apk"
    if (Test-Path $apkPath) {
        Copy-Item $apkPath "releases\U-CRO-Android.apk"
        Write-Success "Android APK copied to releases\"
    }
    
    # Android Bundle
    $bundlePath = "build\app\outputs\bundle\release\app-release.aab"
    if (Test-Path $bundlePath) {
        Copy-Item $bundlePath "releases\U-CRO-Android.aab"
        Write-Success "Android Bundle copied to releases\"
    }
    
    # Windows
    $windowsPath = "build\windows\x64\runner\Release"
    if (Test-Path $windowsPath) {
        Compress-Archive -Path "$windowsPath\*" -DestinationPath "releases\U-CRO-Windows.zip" -Force
        Write-Success "Windows build packaged to releases\"
    }
}

function Show-Help {
    Write-Host "U-CRO Cross-Platform Build Script for Windows"
    Write-Host ""
    Write-Host "Usage:"
    Write-Host "  .\build.ps1 [-Platform <platform>] [-Clean] [-Help]"
    Write-Host ""
    Write-Host "Parameters:"
    Write-Host "  -Platform   Specify platform to build (all, android, windows)"
    Write-Host "  -Clean      Clean previous builds"
    Write-Host "  -Help       Show this help message"
    Write-Host ""
    Write-Host "Examples:"
    Write-Host "  .\build.ps1                    # Build for all platforms"
    Write-Host "  .\build.ps1 -Platform android  # Build for Android only"
    Write-Host "  .\build.ps1 -Platform windows  # Build for Windows only"
    Write-Host "  .\build.ps1 -Clean             # Clean builds"
    Write-Host ""
}

function Invoke-Build {
    param([string]$TargetPlatform)
    
    switch ($TargetPlatform.ToLower()) {
        "android" {
            if (-not (Get-Dependencies)) { return $false }
            return Build-Android
        }
        "windows" {
            if (-not (Get-Dependencies)) { return $false }
            Enable-Desktop
            return Build-Windows
        }
        "macos" {
            Build-MacOS
            return $false
        }
        "linux" {
            Build-Linux
            return $false
        }
        "all" {
            if (-not (Get-Dependencies)) { return $false }
            Enable-Desktop
            
            Write-Host ""
            Write-Status "Building for all supported platforms..."
            Write-Host ""
            
            $androidSuccess = Build-Android
            Write-Host ""
            $windowsSuccess = Build-Windows
            Write-Host ""
            
            New-Packages
            
            Write-Host ""
            Write-Success "Build process completed!"
            Write-Host ""
            Write-Status "Build Summary:"
            if ($androidSuccess) {
                Write-Host "📱 Android: ✅ Ready for installation"
            } else {
                Write-Host "📱 Android: ❌ Build failed"
            }
            if ($windowsSuccess) {
                Write-Host "🖥️ Windows: ✅ Ready for execution"
            } else {
                Write-Host "🖥️ Windows: ❌ Build failed"
            }
            Write-Host "🍎 macOS: ⚠️ Not supported on Windows"
            Write-Host "🐧 Linux: ⚠️ Not supported on Windows"
            Write-Host ""
            Write-Status "Available builds are in the 'releases\' directory"
            
            Show-InstallationInstructions
            return $true
        }
    }
}

function Show-InstallationInstructions {
    Write-Host ""
    Write-Host "📋 Installation Instructions:"
    Write-Host ""
    Write-Host "Android:"
    Write-Host "  1. Enable 'Unknown Sources' in Android settings"
    Write-Host "  2. Transfer U-CRO-Android.apk to your device"
    Write-Host "  3. Tap the APK file to install"
    Write-Host ""
    Write-Host "Windows:"
    Write-Host "  1. Extract U-CRO-Windows.zip"
    Write-Host "  2. Run u_cro_app.exe"
    Write-Host ""
    Write-Host "For macOS and Linux builds, run this script on respective platforms."
    Write-Host ""
}

# Main execution
Write-Host ""
Write-Host "🚀 U-CRO Cross-Platform Build Script"
Write-Host "========================================"
Write-Host ""

if ($Help) {
    Show-Help
    exit 0
}

if (-not (Test-Flutter)) {
    exit 1
}

if ($Clean) {
    Invoke-CleanBuild
    exit 0
}

Write-Status "Starting U-CRO build process for platform: $Platform"
Write-Host ""

# Clean build first
Invoke-CleanBuild

# Build for specified platform
$success = Invoke-Build -TargetPlatform $Platform

if ($success) {
    Write-Host ""
    Write-Success "🎉 Build completed successfully!"
    Write-Host ""
    Write-Status "Next steps:"
    Write-Host "  1. Test the applications on target devices"
    Write-Host "  2. Distribute the builds from the 'releases\' folder"
    Write-Host "  3. Configure server URL in app settings for API connectivity"
    Write-Host ""
} else {
    Write-Host ""
    Write-Error "❌ Build process failed!"
    Write-Host ""
    Write-Status "Troubleshooting:"
    Write-Host "  1. Ensure Flutter is properly installed and updated"
    Write-Host "  2. Check that all dependencies are available"
    Write-Host "  3. Verify platform-specific requirements are met"
    Write-Host ""
}

Write-Host "For support, visit: https://github.com/Adityachandanshive/personal-project"