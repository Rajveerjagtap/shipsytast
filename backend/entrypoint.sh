#!/bin/bash
set -e

# Debug: Check if .env file exists
echo "DEBUG: Checking for .env file:"
if [ -f ".env" ]; then
    echo "✅ .env file exists"
    echo "📄 .env file size: $(wc -l < .env) lines"
    # Don't print content for security, just show it exists
else
    echo "❌ .env file not found"
fi

# Debug: Print environment variables
echo "DEBUG: PORT environment variable: '${PORT}'"
echo "DEBUG: All environment variables with PORT:"
env | grep PORT || echo "No PORT variables found"

# Set default port if not provided or empty
if [ -z "${PORT}" ]; then
    PORT=8000
    echo "WARNING: PORT was empty or unset, using default: ${PORT}"
else
    echo "INFO: Using PORT: ${PORT}"
fi

# Validate that PORT is numeric
if ! [[ "${PORT}" =~ ^[0-9]+$ ]]; then
    echo "ERROR: PORT '${PORT}' is not a valid integer"
    echo "Setting PORT to default 8000"
    PORT=8000
fi

echo "Starting uvicorn on port ${PORT}"

# Execute uvicorn with the expanded port value
exec uvicorn main:app --host 0.0.0.0 --port ${PORT}