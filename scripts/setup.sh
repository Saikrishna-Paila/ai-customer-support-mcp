#!/bin/bash

# Setup script for AI Customer Support
echo "Setting up AI Customer Support..."

PROJECT_DIR="$(dirname "$0")/.."
cd "$PROJECT_DIR"

# Create .env from example if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "Please update .env with your API keys"
fi

# Start Docker services
echo "Starting Docker services (PostgreSQL, Redis)..."
docker-compose up -d

# Wait for services to be ready
echo "Waiting for services to be ready..."
sleep 5

# Setup backend
echo "Setting up backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
echo "Installing Python dependencies..."
pip install -r requirements.txt

cd ..

# Setup frontend
echo "Setting up frontend..."
cd frontend
echo "Installing Node.js dependencies..."
npm install

cd ..

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Update .env with your API keys:"
echo "   - ANTHROPIC_API_KEY"
echo "   - QDRANT_URL and QDRANT_API_KEY"
echo "   - RESEND_API_KEY (optional)"
echo ""
echo "2. Start the backend:"
echo "   cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
echo ""
echo "3. Start the frontend (in another terminal):"
echo "   cd frontend && npm run dev"
echo ""
echo "4. Open http://localhost:3000 in your browser"
