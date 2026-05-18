FROM python:3.11-slim

# Install system dependencies + Ollama
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://ollama.com/install.sh | sh

WORKDIR /app

# Install Python dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app source
COPY . .

# HuggingFace Spaces requires port 7860
EXPOSE 7860

RUN chmod +x start.sh
CMD ["bash", "start.sh"]
