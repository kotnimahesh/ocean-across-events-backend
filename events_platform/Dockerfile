FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project code
COPY . .

# Collect static files
RUN mkdir -p /app/staticfiles

# Expose port
EXPOSE 8000

# Run gunicorn
CMD ["gunicorn", "events_platform.wsgi:application", "--bind", "0.0.0.0:8000"]
