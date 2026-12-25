FROM python:3.12-slim

WORKDIR /app

# Install OS dependencies (vmware-tools or required libraries)
RUN apt-get update && apt-get install -y \
    curl \
    gnupg \
    && rm -rf /var/lib/apt/lists/*

# Create app user
RUN useradd --create-home --shell /bin/bash app

# Copy requirements first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/ ./backend/

# Copy frontend
COPY frontend/ ./frontend/

# Expose the application port
EXPOSE 5000

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_ENV=production

# Run the backend API
WORKDIR /app/backend
CMD ["python", "app.py"]