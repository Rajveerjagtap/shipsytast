# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libmagic1 \
    libmagic-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Copy .env file from parent directory
COPY ../.env .env

# Create required directories
RUN mkdir -p /app/data /app/uploads

# Set permissions for the app directory
RUN chown -R 1000:1000 /app

# Switch to non-root user for security
USER 1000

# Expose port
EXPOSE 8000

# Create initialization script
RUN cat > /app/start.sh <<'SH'
#!/bin/sh
set -e

# Ensure data directory exists and permissions are set
mkdir -p /app/data /app/uploads
chown -R 1000:1000 /app || true
chmod -R u+rw /app/data /app/uploads || true

# Run migrations if migrate_db.py exists
if [ -f "/app/migrate_db.py" ]; then
  echo "Running database migrations..."
  python /app/migrate_db.py || echo "Migration script exited with non-zero status"
fi

# Start the app
exec uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
SH

RUN chmod +x /app/start.sh

# Run the application
CMD ["/app/start.sh"]
