#!/bin/bash

# Photo Server Startup Script
echo "Starting Photo Upload Server..."

# Change to the script's directory
cd "$(dirname "$0")"

# Start the Flask application
/Users/liu/.pyenv/versions/3.13.0/bin/python main.py
