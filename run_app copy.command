#!/bin/bash
echo "🚀 Starting AI Accountant dev server and Desktop app..."

# Dynamically find the script's directory
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR/Remix-Entry-Automation"

# تشغيل السيرفر في الخلفية (Background process)
npm run dev &

# حلقة تكرار (Loop) بتستنى لحد ما بورت 3000 يشتغل
echo "⏳ Waiting for the server to start on port 3000..."
until $(curl --output /dev/null --silent --head --fail http://localhost:3000); do
    printf '.'
    sleep 1
done

# أول ما السيرفر يشتغل، افتح الكروم
echo -e "\n✅ Server is up! Opening Chrome..."
open -a "Google Chrome" http://localhost:3000/