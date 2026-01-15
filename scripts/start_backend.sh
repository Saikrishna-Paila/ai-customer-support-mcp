#!/bin/bash

# Start Backend Server
echo "Starting AI Customer Support Backend..."

cd "$(dirname "$0")/../backend"

# Activate virtual environment if exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Start uvicorn server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
