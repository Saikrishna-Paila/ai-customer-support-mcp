#!/bin/bash

# Start Frontend Development Server
echo "Starting AI Customer Support Frontend..."

cd "$(dirname "$0")/../frontend"

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "Installing dependencies..."
    npm install
fi

# Start development server
npm run dev
