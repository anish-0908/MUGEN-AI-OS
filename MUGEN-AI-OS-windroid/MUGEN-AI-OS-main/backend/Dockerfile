# Use a lightweight python image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/workspace

WORKDIR /workspace

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    portaudio19-dev \
    libasound2-dev \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first
COPY requirements.txt /workspace/backend/requirements.txt

# Install python dependencies
RUN pip install --no-cache-dir -r /workspace/backend/requirements.txt

# Install Playwright browser
RUN playwright install chromium

# Copy application source code
COPY . /workspace/backend/

# Expose backend port
EXPOSE 8001

# Run FastAPI app
CMD ["python", "-m", "uvicorn", "backend.main:socket_app", "--host", "0.0.0.0", "--port", "8001"]
