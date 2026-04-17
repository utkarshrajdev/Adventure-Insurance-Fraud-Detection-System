#!/bin/bash

# InsureCheck Frontend Setup Script
# This script sets up the frontend development environment

echo "🚀 InsureCheck Frontend Setup"
echo "================================"

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed"
    echo "Please install Node.js from https://nodejs.org/"
    exit 1
fi

echo "✅ Node.js version: $(node --version)"
echo "✅ npm version: $(npm --version)"

# Navigate to frontend directory
cd "$(dirname "$0")/frontend" || exit 1

# Install dependencies
echo ""
echo "📦 Installing dependencies..."
npm install

if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    exit 1
fi

echo "✅ Dependencies installed"

# Create .env file if it doesn't exist
if [ ! -f .env.local ]; then
    echo ""
    echo "📝 Creating .env.local"
    cat > .env.local << EOF
REACT_APP_API_URL=http://127.0.0.1:8000
REACT_APP_ENVIRONMENT=development
REACT_APP_VERSION=1.0.0
EOF
    echo "✅ .env.local created"
fi

# Summary
echo ""
echo "================================"
echo "✨ Setup Complete!"
echo "================================"
echo ""
echo "📍 Available Commands:"
echo "   npm run dev       - Start development server (http://localhost:3000)"
echo "   npm run build     - Build for production"
echo "   npm run preview   - Preview production build"
echo "   npm run lint      - Run ESLint"
echo ""
echo "🚀 To start developing:"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "📚 Documentation:"
echo "   - README.md - Frontend development guide"
echo "   - UI_DESIGN_DOCUMENTATION.md - Design system & specifications"
echo ""
