from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import uvicorn
import tempfile
import os
import time
import logging
from typing import List

from modules.parser_module import parse_warba_statement
from modules.categorizer import categorize_transactions
from modules.accounting_module import generate_journal_entries

# ── Load .env ───────────────────────────────────────────────────────────────
# Try backend .env first, then fall back to Remix .env
if os.path.exists(".env"):
    load_dotenv(".env")
elif os.path.exists("../Remix-Entry-Automation/.env"):
    load_dotenv("../Remix-Entry-Automation/.env")

# Map GEMINI_API_KEY from .env to what the gateway expects
if os.getenv("GEMINI_API_KEY") and not os.getenv("GEMINI_API_KEY_SET"):
    os.environ["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY", "")

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Accountant v2 Backend", version="2.0.0")

# Allow CORS for local React app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def health_check():
    return {
        "status": "running",
        "service": "AI Accountant v2 Backend",
        "version": "2.0.0",
        "ai_providers": {
            "ollama": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            "gemini": "configured" if os.getenv("GEMINI_API_KEY") else "not configured",
        },
    }


@app.post("/api/process-statements")
async def process_statements(files: List[UploadFile] = File(...)):
    """
    Process bank statement files:
    1. Parse PDF/CSV with pdfplumber+pandas (instant)
    2. Categorize transactions: rules first, then AI for ambiguous ones
    3. Generate IFRS journal entries (KD)
    """
    results = {}

    for file in files:
        filename = file.filename or "unknown"
        if not (filename.endswith(".pdf") or filename.endswith(".csv") or filename.endswith(".xlsx")):
            results[filename] = {"error": f"Unsupported file type: {filename}"}
            continue

        try:
            start_time = time.time()

            # Save uploaded file temporarily
            suffix = os.path.splitext(filename)[1]
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
                content = await file.read()
                temp_file.write(content)
                temp_path = temp_file.name

            # ── Step 1: Parse (pdfplumber + pandas) ──────────────────────
            parse_start = time.time()
            extracted_data = parse_warba_statement(temp_path, filename)
            parse_time = time.time() - parse_start
            txn_count = len(extracted_data.get("transactions", []))
            logger.info(f"📄 Parsed {filename}: {txn_count} transactions in {parse_time:.3f}s")

            # ── Step 2: Categorize (Rules → AI fallback) ─────────────────
            cat_start = time.time()
            if extracted_data.get("transactions"):
                extracted_data["transactions"] = await categorize_transactions(
                    extracted_data["transactions"]
                )
            cat_time = time.time() - cat_start
            logger.info(f"🏷️  Categorized {filename} in {cat_time:.3f}s")

            # ── Step 3: Generate Journal Entries (IFRS) ──────────────────
            je_start = time.time()
            journal_entries = generate_journal_entries(extracted_data)
            je_time = time.time() - je_start

            total_time = time.time() - start_time
            logger.info(
                f"✅ {filename} done in {total_time:.3f}s total "
                f"(parse: {parse_time:.3f}s, categorize: {cat_time:.3f}s, "
                f"journal: {je_time:.3f}s)"
            )

            results[filename] = journal_entries

            # Clean up
            os.unlink(temp_path)

        except Exception as e:
            logger.error(f"❌ Error processing {filename}: {e}")
            results[filename] = {"error": str(e)}

    return results


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
