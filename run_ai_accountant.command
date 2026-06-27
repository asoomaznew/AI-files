#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# 🚀 AI Accountant v2 — One-Click Launcher
# يشغّل Backend (Python FastAPI) + Frontend (React Vite) بضغطة واحدة
# ─────────────────────────────────────────────────────────────────────────────

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║        🧠 AI Accountant v2 — الوحش المحاسبي الرقمي         ║"
echo "║        Backend (Python) + Frontend (React)                  ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Dynamically find the script's directory
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# ── Cleanup function: يوقف كل العمليات لما تقفل السكربت ──────────────────
cleanup() {
    echo ""
    echo "🛑 Shutting down AI Accountant..."
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null
        echo "   ✓ Backend stopped (PID: $BACKEND_PID)"
    fi
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null
        echo "   ✓ Frontend stopped (PID: $FRONTEND_PID)"
    fi
    echo "👋 Done. See you next time!"
    exit 0
}
trap cleanup SIGINT SIGTERM EXIT

# ═══════════════════════════════════════════════════════════════════════════
# Step 1: Start Python Backend (FastAPI)
# ═══════════════════════════════════════════════════════════════════════════
echo "⚙️  [1/3] Starting Python Backend (FastAPI on port 8000)..."
cd "$DIR/backend"

# Activate virtual environment and start uvicorn
source venv/bin/activate
uvicorn main:app --host 127.0.0.1 --port 8000 --reload &
BACKEND_PID=$!

# Wait for backend to be ready
echo "⏳ Waiting for Backend..."
for i in $(seq 1 30); do
    if curl --output /dev/null --silent --fail http://127.0.0.1:8000/; then
        echo "✅ Backend is UP on http://127.0.0.1:8000"
        break
    fi
    printf '.'
    sleep 1
done

# ═══════════════════════════════════════════════════════════════════════════
# Step 2: Start React Frontend (Vite)
# ═══════════════════════════════════════════════════════════════════════════
echo ""
echo "⚙️  [2/3] Starting React Frontend (Vite)..."
cd "$DIR/Remix-Entry-Automation"
npm run dev &
FRONTEND_PID=$!

# Wait for frontend to be ready (try port 3000 first, then 3001)
echo "⏳ Waiting for Frontend..."
FRONTEND_PORT=3000
for i in $(seq 1 30); do
    if curl --output /dev/null --silent --fail http://localhost:3000/; then
        FRONTEND_PORT=3000
        break
    elif curl --output /dev/null --silent --fail http://localhost:3001/; then
        FRONTEND_PORT=3001
        break
    fi
    printf '.'
    sleep 1
done

echo "✅ Frontend is UP on http://localhost:$FRONTEND_PORT"

# ═══════════════════════════════════════════════════════════════════════════
# Step 3: Open Chrome
# ═══════════════════════════════════════════════════════════════════════════
echo ""
echo "⚙️  [3/3] Opening Chrome..."
open -a "Google Chrome" "http://localhost:$FRONTEND_PORT/"

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  ✅ AI Accountant v2 is RUNNING!                           ║"
echo "║                                                            ║"
echo "║  🌐 Frontend:  http://localhost:$FRONTEND_PORT                    ║"
echo "║  🐍 Backend:   http://127.0.0.1:8000                      ║"
echo "║  🦙 Ollama:    auto-detected if running                    ║"
echo "║  ☁️  Gemini:    fallback if Ollama unavailable              ║"
echo "║                                                            ║"
echo "║  Press Ctrl+C to stop everything                           ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Keep the script alive — wait for both processes
wait $BACKEND_PID $FRONTEND_PID
