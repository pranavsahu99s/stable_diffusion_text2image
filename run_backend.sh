#!/bin/bash

# Ensure we are in the project root
cd "$(dirname "$0")"

# Install dependencies if needed (optional check)
# pip install -r requirements.txt

# Run the server
# We use python -m to run the package, ensuring imports work from project root
echo "Starting Hybrid AI Background Server..."
echo "Access the legacy UI at http://localhost:7860"
echo "API Docs at http://localhost:7860/docs"

python3 -m backend.app.main
