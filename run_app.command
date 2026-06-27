#!/bin/bash
echo "🚀 Starting AI Accountant dev server and Desktop app..."
# Dynamically find the script's directory to avoid absolute path issues
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR/Remix-Entry-Automation"
npm run dev
