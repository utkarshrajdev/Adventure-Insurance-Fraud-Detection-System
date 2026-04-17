@echo off
REM InsureCheck Frontend Setup Script for Windows
REM This script sets up the frontend development environment

echo 🚀 InsureCheck Frontend Setup
echo ================================

REM Check if Node.js is installed
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js is not installed
    echo Please install Node.js from https://nodejs.org/
    exit /b 1
)

echo ✅ Node.js version:
node --version
echo ✅ npm version:
npm --version

REM Navigate to frontend directory
cd /d "%~dp0frontend"

REM Install dependencies
echo.
echo 📦 Installing dependencies...
call npm install

if errorlevel 1 (
    echo ❌ Failed to install dependencies
    exit /b 1
)

echo ✅ Dependencies installed

REM Create .env.local file if it doesn't exist
if not exist ".env.local" (
    echo.
    echo 📝 Creating .env.local
    (
        echo REACT_APP_API_URL=http://127.0.0.1:8000
        echo REACT_APP_ENVIRONMENT=development
        echo REACT_APP_VERSION=1.0.0
    ) > .env.local
    echo ✅ .env.local created
)

REM Summary
echo.
echo ================================
echo ✨ Setup Complete!
echo ================================
echo.
echo 📍 Available Commands:
echo    npm run dev       - Start development server (http://localhost:3000^)
echo    npm run build     - Build for production
echo    npm run preview   - Preview production build
echo    npm run lint      - Run ESLint
echo.
echo 🚀 To start developing:
echo    cd frontend
echo    npm run dev
echo.
echo 📚 Documentation:
echo    - README.md - Frontend development guide
echo    - UI_DESIGN_DOCUMENTATION.md - Design system and specifications
echo.
pause
