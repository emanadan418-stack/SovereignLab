FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create data directories
RUN mkdir -p data/cache data/evaluations

# Streamlit runs on 8501
EXPOSE 8501

# OLLAMA_HOST must be set at runtime — no default override here so the
# app's own default (http://localhost:11434) stays unless the caller sets it.
# In docker-compose, set OLLAMA_HOST=http://ollama:11434.
CMD ["streamlit", "run", "app.py", "--server.headless=true", "--server.address=0.0.0.0", "--server.port=8501"]
