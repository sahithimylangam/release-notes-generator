#!/bin/bash
# ============================================================
# Startup script for HuggingFace Spaces / Docker
# Starts Ollama server, pulls model, then starts Streamlit
# ============================================================
set -e

OLLAMA_MODEL="${OLLAMA_MODEL:-llama3.2:1b}"

echo "==> Starting Ollama server..."
ollama serve &
OLLAMA_PID=$!

# Wait until Ollama API is ready
echo "==> Waiting for Ollama to be ready..."
for i in $(seq 1 30); do
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "==> Ollama is ready!"
        break
    fi
    sleep 2
done

# Pull model if not already present
echo "==> Pulling model: $OLLAMA_MODEL"
ollama pull "$OLLAMA_MODEL" || echo "WARNING: Model pull failed — check logs"

echo "==> Starting Streamlit on port 7860..."
exec streamlit run app.py \
    --server.port 7860 \
    --server.address 0.0.0.0 \
    --server.headless true \
    --server.enableCORS false \
    --server.enableXsrfProtection false
