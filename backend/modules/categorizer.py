# ─────────────────────────────────────────────────────────────────────────────
# modules/categorizer.py
# Smart AI Categorizer — يصنف العمليات الغامضة فقط
# يستخدم قواعد برمجية أولاً (Rules Engine)، ثم AI للباقي
# ─────────────────────────────────────────────────────────────────────────────

import json
import logging
from typing import Optional
from .llm_gateway import ask_llm

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Chart of Accounts — الحسابات المتاحة للتصنيف (IFRS / KD)
# ─────────────────────────────────────────────────────────────────────────────

ACCOUNT_CATEGORIES = {
    "Bank Charges":        "مصاريف بنكية - رسوم وعمولات البنك",
    "POS Revenue":         "إيرادات نقاط البيع - مبالغ واردة من أجهزة الدفع",
    "Accounts Receivable": "ذمم مدينة - مبالغ مستحقة من العملاء",
    "Accounts Payable":    "ذمم دائنة - مبالغ مستحقة للموردين",
    "Cash Withdrawal":     "سحب نقدي من الصراف أو البنك",
    "Salary Expense":      "مصاريف رواتب وأجور",
    "Rent Expense":        "مصاريف إيجار",
    "Utilities Expense":   "مصاريف خدمات (كهرباء، ماء، إنترنت)",
    "Medical Supplies":    "مستلزمات طبية",
    "Office Supplies":     "مستلزمات مكتبية",
    "Insurance Expense":   "مصاريف تأمين",
    "Government Fees":     "رسوم حكومية",
    "Transfer In":         "تحويل وارد",
    "Transfer Out":        "تحويل صادر",
    "Loan Payment":        "سداد قرض أو تمويل",
    "Other Income":        "إيرادات أخرى",
    "Other Expense":       "مصاريف أخرى",
}

# ─────────────────────────────────────────────────────────────────────────────
# Rules Engine — قواعد برمجية للتصنيف السريع (بدون AI)
# ─────────────────────────────────────────────────────────────────────────────

KEYWORD_RULES: list[tuple[list[str], str]] = [
    # Bank Charges
    (["fee", "chg", "charge", "commission", "bank fee", "dd/chg",
      "service charge", "maintenance fee", "swift chg"], "Bank Charges"),

    # POS Revenue
    (["pos", "knet", "point of sale", "card payment", "visa deposit",
      "mastercard", "benefit pay"], "POS Revenue"),

    # Cash / ATM
    (["atm", "cash withdrawal", "atm wdl", "cash dep"], "Cash Withdrawal"),

    # Transfers
    (["transfer in", "trf from", "incoming", "credit transfer",
      "ft cr", "standing order cr"], "Transfer In"),
    (["transfer out", "trf to", "outgoing", "ft dr",
      "standing order dr", "rtgs"], "Transfer Out"),

    # Salary
    (["salary", "payroll", "wages", "wps"], "Salary Expense"),

    # Rent
    (["rent", "lease", "tenancy"], "Rent Expense"),

    # Utilities
    (["electricity", "water", "internet", "telecom", "zain", "ooredoo",
      "stc", "mew", "moc"], "Utilities Expense"),

    # Government
    (["mof", "pam", "municipality", "civil id", "residency",
      "govt", "government", "license fee", "mosal"], "Government Fees"),

    # Insurance
    (["insurance", "premium", "takaful"], "Insurance Expense"),

    # Loan
    (["loan", "installment", "murabaha", "finance", "emi"], "Loan Payment"),

    # Refund / Miscellaneous
    (["refund", "reversal", "returned"], "Other Income"),
]


def classify_by_rules(description: str) -> Optional[str]:
    """
    Try to classify a transaction using keyword rules.
    Returns the account category or None if ambiguous.
    """
    desc_lower = description.lower()
    for keywords, category in KEYWORD_RULES:
        if any(kw in desc_lower for kw in keywords):
            return category
    return None  # غامضة — تحتاج AI


# ─────────────────────────────────────────────────────────────────────────────
# AI Categorizer — يرسل فقط العمليات الغامضة
# ─────────────────────────────────────────────────────────────────────────────

async def categorize_transactions(transactions: list[dict]) -> list[dict]:
    """
    Main entry point:
    1. Classifies clear transactions using rules (instant).
    2. Sends ONLY ambiguous ones to AI (Ollama → Gemini fallback).
    3. Returns all transactions with 'category' field populated.
    """
    ambiguous = []
    ambiguous_indices = []

    for i, txn in enumerate(transactions):
        category = classify_by_rules(txn.get("description", ""))
        if category:
            txn["category"] = category
        else:
            txn["category"] = "Other Expense"  # Default
            ambiguous.append(txn)
            ambiguous_indices.append(i)

    total = len(transactions)
    classified_count = total - len(ambiguous)
    logger.info(
        f"📊 Rules Engine: classified {classified_count}/{total} transactions. "
        f"Ambiguous: {len(ambiguous)}"
    )

    # If there are ambiguous transactions, ask AI
    if ambiguous:
        try:
            ai_categories = await _ask_ai_for_categories(ambiguous)
            for idx, cat in zip(ambiguous_indices, ai_categories):
                if cat and cat in ACCOUNT_CATEGORIES:
                    transactions[idx]["category"] = cat
        except Exception as e:
            logger.warning(
                f"⚠️ AI categorization failed: {e}. "
                "Using 'Other Expense' for ambiguous transactions."
            )

    return transactions


async def _ask_ai_for_categories(ambiguous_txns: list[dict]) -> list[str]:
    """
    Build a minimal prompt with ONLY the ambiguous transactions
    and ask the AI to categorize them.
    """
    categories_list = "\n".join(
        f"- {name}: {desc}" for name, desc in ACCOUNT_CATEGORIES.items()
    )

    txn_lines = "\n".join(
        f'{i+1}. "{txn["description"]}" — {txn["amount"]} KD ({txn["type"]})'
        for i, txn in enumerate(ambiguous_txns)
    )

    prompt = f"""You are an expert accountant in Kuwait working under IFRS standards.
Classify each transaction below into ONE of these account categories:

{categories_list}

Transactions to classify:
{txn_lines}

Return a JSON object with a single key "categories" containing an array of category names,
one for each transaction, in the same order. Example:
{{"categories": ["Bank Charges", "POS Revenue", "Other Expense"]}}
"""

    raw = await ask_llm(prompt)
    data = json.loads(raw)
    return data.get("categories", [])
