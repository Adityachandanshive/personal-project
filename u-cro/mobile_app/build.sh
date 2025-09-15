#!/bin/bash

# U-CRO Cross-Platform Build Script
# Builds the app for Android, Windows, macOS, and Linux

echo "🚀 U-CRO Cross-Platform Build Script"
echo "========================================"

# Colors for output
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

# Check if Flutter is installed
check_flutter() {
    print_status "Checking Flutter installation..."
    if command -v flutter &> /dev/null; then
        flutter --version
        print_success "Flutter is installed"
    else
        print_error "Flutter is not installed. Please install Flutter first."
        exit 1
    fi
}

# Clean previous builds
clean_build() {
    print_status "Cleaning previous builds..."
    flutter clean
    rm -rf build/
    print_success "Clean completed"
}

# Get dependencies
get_dependencies() {
    print_status "Getting Flutter dependencies..."
    flutter pub get
    if [ $? -eq 0 ]; then
        print_success "Dependencies downloaded successfully"
    else
        print_error "Failed to get dependencies"
        exit 1
    fi
}

# Enable desktop platforms
enable_desktop() {
    print_status "Enabling desktop platforms..."
    flutter config --enable-windows-desktop
    flutter config --enable-macos-desktop
    flutter config --enable-linux-desktop
    print_success "Desktop platforms enabled"
}

# Build for Android
build_android() {
    print_status "Building for Android..."
    
    # Build APK
    print_status "Building APK..."
    flutter build apk --release
    if [ $? -eq 0 ]; then
        print_success "Android APK built successfully"
        echo "📱 APK location: build/app/outputs/flutter-apk/app-release.apk"
    else
        print_error "Failed to build Android APK"
    fi
    
    # Build App Bundle
    print_status "Building App Bundle..."
    flutter build appbundle --release
    if [ $? -eq 0 ]; then
        print_success "Android App Bundle built successfully"
        echo "📦 Bundle location: build/app/outputs/bundle/release/app-release.aab"
    else
        print_warning "Failed to build Android App Bundle"
    fi
}

# Build for Windows
build_windows() {
    if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" || "$OSTYPE" == "win32" ]]; then
        print_status "Building for Windows..."
        flutter build windows --release
        if [ $? -eq 0 ]; then
            print_success "Windows app built successfully"
            echo "🖥️ Windows build location: build/windows/x64/runner/Release/"
        else
            print_error "Failed to build Windows app"
        fi
    else
        print_warning "Skipping Windows build (not on Windows platform)"
    fi
}

# Build for macOS
build_macos() {
    if [[ "$OSTYPE" == "darwin"* ]]; then
        print_status "Building for macOS..."
        flutter build macos --release
        if [ $? -eq 0 ]; then
            print_success "macOS app built successfully"
            echo "🍎 macOS build location: build/macos/Build/Products/Release/"
        else
            print_error "Failed to build macOS app"
        fi
    else
        print_warning "Skipping macOS build (not on macOS platform)"
    fi
}

# Build for Linux
build_linux() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        print_status "Building for Linux..."
        flutter build linux --release
        if [ $? -eq 0 ]; then
            print_success "Linux app built successfully"
            echo "🐧 Linux build location: build/linux/x64/release/bundle/"
        else
            print_error "Failed to build Linux app"
        fi
    else
        print_warning "Skipping Linux build (not on Linux platform)"
    fi
}

# Create distribution packages
create_packages() {
    print_status "Creating distribution packages..."
    
    # Create releases directory
    mkdir -p releases
    
    # Android
    if [ -f "build/app/outputs/flutter-apk/app-release.apk" ]; then
        cp "build/app/outputs/flutter-apk/app-release.apk" "releases/U-CRO-Android.apk"
        print_success "Android APK copied to releases/"
    fi
    
    # Windows
    if [ -d "build/windows/x64/runner/Release" ]; then
        cd build/windows/x64/runner/Release
        zip -r "../../../../../releases/U-CRO-Windows.zip" .
        cd - > /dev/null
        print_success "Windows build packaged to releases/"
    fi
    
    # macOS
    if [ -d "build/macos/Build/Products/Release" ]; then
        cd build/macos/Build/Products/Release
        zip -r "../../../../../releases/U-CRO-macOS.zip" .
        cd - > /dev/null
        print_success "macOS build packaged to releases/"
    fi
    
    # Linux
    if [ -d "build/linux/x64/release/bundle" ]; then
        cd build/linux/x64/release/bundle
        tar -czf "../../../../../releases/U-CRO-Linux.tar.gz" .
        cd - > /dev/null
        print_success "Linux build packaged to releases/"
    fi
}

# Main build function
main() {
    echo ""
    print_status "Starting U-CRO cross-platform build process..."
    echo ""
    
    # Check prerequisites
    check_flutter
    
    # Setup
    clean_build
    get_dependencies
    enable_desktop
    
    echo ""
    print_status "Building for all platforms..."
    echo ""
    
    # Build for all platforms
    build_android
    echo ""
    build_windows
    echo ""
    build_macos
    echo ""
    build_linux
    echo ""
    
    # Package builds
    create_packages
    
    echo ""
    print_success "Build process completed!"
    echo ""
    print_status "Build Summary:"
    echo "📱 Android APK: Ready for sideloading"
    echo "🖥️ Windows: Standalone executable"
    echo "🍎 macOS: Native macOS application"
    echo "🐧 Linux: Portable application"
    echo ""
    print_status "All builds are available in the 'releases/' directory"
    echo ""
    
    # Installation instructions
    echo "📋 Installation Instructions:"
    echo ""
    echo "Android:"
    echo "  1. Enable 'Unknown Sources' in Android settings"
    echo "  2. Transfer U-CRO-Android.apk to your device"
    echo "  3. Tap the APK file to install"
    echo ""
    echo "Windows:"
    echo "  1. Extract U-CRO-Windows.zip"
    echo "  2. Run u_cro_app.exe"
    echo ""
    echo "macOS:"
    echo "  1. Extract U-CRO-macOS.zip"
    echo "  2. Drag U-CRO.app to Applications folder"
    echo "  3. Right-click and 'Open' to bypass Gatekeeper"
    echo ""
    echo "Linux:"
    echo "  1. Extract U-CRO-Linux.tar.gz"
    echo "  2. Run ./u_cro_app"
    echo ""
}

# Parse command line arguments
case "$1" in
    android)
        check_flutter
        get_dependencies
        build_android
        ;;
    windows)
        check_flutter
        get_dependencies
        enable_desktop
        build_windows
        ;;
    macos)
        check_flutter
        get_dependencies
        enable_desktop
        build_macos
        ;;
    linux)
        check_flutter
        get_dependencies
        enable_desktop
        build_linux
        ;;
    clean)
        clean_build
        ;;
    deps)
        get_dependencies
        ;;
    help|--help|-h)
        echo "U-CRO Build Script"
        echo ""
        echo "Usage:"
        echo "  ./build.sh [command]"
        echo ""
        echo "Commands:"
        echo "  android    Build for Android only"
        echo "  windows    Build for Windows only"
        echo "  macos      Build for macOS only"
        echo "  linux      Build for Linux only"
        echo "  clean      Clean previous builds"
        echo "  deps       Get dependencies only"
        echo "  help       Show this help message"
        echo ""
        echo "Running without arguments builds for all platforms"
        ;;
    *)
        main
        ;;
esac