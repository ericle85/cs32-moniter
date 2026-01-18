#!/bin/bash
# UCLA CS32 Monitor Runner Script

# Load environment variables from .env file if it exists
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Change to script directory
cd "$(dirname "$0")"

# Run the monitor
python3 monitor.py "$@"
