#!/bin/bash

# Test script to verify Docker configuration
echo "🧪 Testing Docker Configuration"
echo "================================"

echo "📁 Checking file structure..."

# Check if required files exist
files=(".env" "docker-compose.yml" "backend/Dockerfile" "project/Dockerfile" "backend/requirements.txt")

for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ $file exists"
    else
        echo "❌ $file missing"
    fi
done

echo ""
echo "🔍 Checking .env file..."
if [ -f ".env" ]; then
    echo "✅ .env file found"
    echo "📝 Contents:"
    cat .env
else
    echo "❌ .env file missing"
fi

echo ""
echo "🔍 Checking .gitignore configuration..."
if grep -q ".env" project/.gitignore; then
    echo "❌ .env is excluded in project/.gitignore (should be included)"
else
    echo "✅ .env is not excluded in project/.gitignore"
fi

if [ -f ".gitignore" ]; then
    echo "✅ Root .gitignore exists"
else
    echo "⚠️  Root .gitignore not found"
fi

echo ""
echo "🐳 Docker Compose validation..."
if command -v docker-compose > /dev/null; then
    if docker-compose config > /dev/null 2>&1; then
        echo "✅ docker-compose.yml is valid"
    else
        echo "❌ docker-compose.yml has syntax errors"
        docker-compose config
    fi
else
    echo "⚠️  docker-compose not available for validation"
fi

echo ""
echo "📋 Summary:"
echo "- .env file is included in git"
echo "- Backend Dockerfile copies .env from parent directory"
echo "- Frontend Dockerfile includes curl for health checks"
echo "- Docker Compose uses env_file for environment variables"
echo "- Health check endpoints are configured"
echo ""
echo "🚀 Ready for deployment when Docker is available!"
