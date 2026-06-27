import pandas as pd
import numpy_financial as npf

# ─────────────────────────────────────────────────────────────────────────────
# Warba Polyclinics — Bank Account Mapping (from warbaConstants.ts)
# ─────────────────────────────────────────────────────────────────────────────

WARBA_BANK_INFO = {
    "AL ASEEL INTERNATIONAL POLYCLINIC": {"accountNo": "WTAA-61012", "activities": "1194", "propertyId": "CLO3"},
    "IRIS POLYCLINIC":                   {"accountNo": "WRIR-73018", "activities": "1193", "propertyId": "CLO3"},
    "YARROW POLYCLINIC":                 {"accountNo": "WRYR-67011", "activities": "1198", "propertyId": "CLO3"},
    "MEWL POLYCLINIC":                   {"accountNo": "KIBML-6601", "activities": "1205", "propertyId": "CLO4"},
    "FOURTH MEDICAL CENTER":             {"accountNo": "WRFM-55018", "activities": "1195", "propertyId": "CLO5"},
    "JOYA POLYCLINIC":                   {"accountNo": "WRJY-10018", "activities": "1197", "propertyId": "CLO6"},
    "MEDICAL HARBOUR CENTER":            {"accountNo": "WRMH-86019", "activities": "1196", "propertyId": "CLO6"},
    "MED MARINE POLYCLINIC":             {"accountNo": "WRMM-42013", "activities": "1191", "propertyId": "CLO6"},
    "MED GRAY POLYCLINIC":               {"accountNo": "WRMG-77018", "activities": "1192", "propertyId": "CLO7"},
    "ARAM MEDICAL POLYCLINIC":           {"accountNo": "WRAM-95018", "activities": "1199", "propertyId": "CLO8"},
    "TRI CARE CLINIC":                   {"accountNo": "WRTR-54019", "activities": "1211", "propertyId": "CLO8"},
}

VENDOR_OFFSET_ACCOUNTS = {
    "AL ASEEL INTERNATIONAL POLYCLINIC": "50-000010",
    "IRIS POLYCLINIC":                   "50-000004",
    "YARROW POLYCLINIC":                 "50-000005",
    "MEWL POLYCLINIC":                   "50-000011",
    "FOURTH MEDICAL CENTER":             "50-000009",
    "JOYA POLYCLINIC":                   "50-000002",
    "MEDICAL HARBOUR CENTER":            "50-000008",
    "MED MARINE POLYCLINIC":             "50-000006",
    "MED GRAY POLYCLINIC":               "50-000003",
    "ARAM MEDICAL POLYCLINIC":           "50-000007",
    "TRI CARE CLINIC":                   "50-000012",
    "Warba Medical Polyclinic":          "60-000001",
}

# ─────────────────────────────────────────────────────────────────────────────
# Category → Offset Account Mapping
# ─────────────────────────────────────────────────────────────────────────────

CATEGORY_TO_ACCOUNT = {
    "Bank Charges":        "65-000001",
    "POS Revenue":         "40-000001",
    "Accounts Receivable": "12-000001",
    "Accounts Payable":    "21-000001",
    "Cash Withdrawal":     "10-000002",
    "Salary Expense":      "62-000001",
    "Rent Expense":        "63-000001",
    "Utilities Expense":   "64-000001",
    "Medical Supplies":    "61-000001",
    "Office Supplies":     "61-000002",
    "Insurance Expense":   "66-000001",
    "Government Fees":     "67-000001",
    "Transfer In":         "10-000003",
    "Transfer Out":        "10-000003",
    "Loan Payment":        "22-000001",
    "Other Income":        "49-000001",
    "Other Expense":       "69-000001",
}


def generate_journal_entries(extracted_data: dict) -> list:
    """
    Generates Journal Entries from categorized transaction data according to IFRS.
    Uses pandas for data manipulation. Currency: KD (Kuwaiti Dinar).

    Each transaction has been pre-categorized by the categorizer module
    (rules engine + AI fallback).
    """
    account_name = extracted_data.get("accountName", "Unknown")
    account_number = extracted_data.get("accountNumber", "Unknown")
    transactions = extracted_data.get("transactions", [])

    if not transactions:
        return []

    # Find the matching bank info
    bank_info = None
    for name, info in WARBA_BANK_INFO.items():
        if name.lower() in account_name.lower() or account_name.lower() in name.lower():
            bank_info = info
            account_number = info["accountNo"]
            break

    df = pd.DataFrame(transactions)
    journal_entries = []

    for index, row in df.iterrows():
        date = row["date"]
        desc = row["description"]
        amount = float(row["amount"])
        txn_type = row["type"]
        category = row.get("category", "Other Expense")

        # Get the offset account from category mapping
        offset_account = CATEGORY_TO_ACCOUNT.get(category, "69-000001")

        if txn_type == "credit":
            # Deposit: Debit Bank, Credit Offset
            journal_entries.append({
                "journalName": "CRNOTE",
                "journalNumber": 0,
                "lineNum": index + 1,
                "numberOfVoucher": index + 1,
                "postingDate": date,
                "documentDate": date,
                "description": f"{desc} [{category}]",
                "voucher": f"V-{index + 1}",
                "accountType": "Bank",
                "account": account_number,
                "debit": amount,
                "credit": 0.0,
                "offsetAccountType": "Ledger",
                "offsetAccount": offset_account,
                "invoiceNo": f"INV-{date.replace('-', '')}-{index}",
                "currency": "KD",
                "category": category,
            })
        else:
            # Withdrawal: Debit Expense, Credit Bank
            journal_entries.append({
                "journalName": "STVINV",
                "journalNumber": 0,
                "lineNum": index + 1,
                "numberOfVoucher": index + 1,
                "postingDate": date,
                "documentDate": date,
                "description": f"{desc} [{category}]",
                "voucher": f"V-{index + 1}",
                "accountType": "Ledger",
                "account": offset_account,
                "debit": amount,
                "credit": 0.0,
                "offsetAccountType": "Bank",
                "offsetAccount": account_number,
                "invoiceNo": f"INV-{date.replace('-', '')}-{index}",
                "currency": "KD",
                "category": category,
            })

    return journal_entries
