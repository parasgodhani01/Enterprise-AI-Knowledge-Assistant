FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Upgrade Python packaging tools
RUN python -m pip install --no-cache-dir --upgrade \
    "pip>=26.2" \
    "setuptools>=84.1.0" \
    wheel

# Install application dependencies
COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

# Verify final packaging versions and dependencies
RUN python -m pip install --no-cache-dir --upgrade \
    "pip>=26.2" \
    "setuptools>=84.1.0" \
    && python -m pip check

# Copy application
COPY backend/ ./backend/
COPY data/ ./data/

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]