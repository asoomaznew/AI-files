import pdfplumber
import pandas as pd
import re
from datetime import datetime

def parse_warba_statement(file_path: str, filename: str) -> dict:
    """
    Fast extraction of transactions using pdfplumber and pandas.
    """
    account_name = "Warba Medical Polyclinic"
    account_number = "Unknown"
    transactions = []
    
    if file_path.lower().endswith('.pdf'):
        with pdfplumber.open(file_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
                    
            # 1. Extract Account Number (Regex search)
            acc_match = re.search(r'(Account Number|A/C No\.?|Account)\s*[:\-]?\s*([\w\d\-]+)', full_text, re.IGNORECASE)
            if acc_match:
                account_number = acc_match.group(2)
                
            # 2. Extract Transactions
            lines = full_text.split('\n')
            date_pattern = re.compile(r'^(\d{2}[-/\.]\w{3,4}[-/\.]\d{2,4}|\d{2}[-/\.]\d{2}[-/\.]\d{2,4})')
            
            raw_data = []
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                    
                date_match = date_pattern.match(line)
                if date_match:
                    date_str = date_match.group(1)
                    amounts = re.findall(r'[\d,]+\.\d{2,3}', line)
                    if amounts:
                        try:
                            parsed_date = pd.to_datetime(date_str).strftime('%Y-%m-%d')
                        except:
                            parsed_date = date_str
                            
                        desc = line[len(date_str):line.find(amounts[0])].strip()
                        amount_val = float(amounts[0].replace(',', ''))
                        
                        # Guess transaction type
                        txn_type = 'debit'
                        if any(kw in desc.lower() for kw in ['dep', 'transfer in', 'salary', 'credit', 'refund']):
                            txn_type = 'credit'
                        
                        raw_data.append({
                            "date": parsed_date,
                            "description": desc,
                            "amount": amount_val,
                            "type": txn_type
                        })
            
            # Use Pandas for data manipulation as required
            if raw_data:
                df = pd.DataFrame(raw_data)
                # Data cleaning with pandas
                df['amount'] = df['amount'].abs()
                transactions = df.to_dict('records')

    elif file_path.lower().endswith(('.csv', '.xlsx', '.xls')):
        # For CSV/Excel, use pandas
        if file_path.lower().endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
            
        # Very basic normalization to find date, description, amount
        # This can be expanded based on exact CSV schemas
        if len(df.columns) >= 3:
            df.columns = [str(c).lower() for c in df.columns]
            
            date_col = next((c for c in df.columns if 'date' in c), df.columns[0])
            desc_col = next((c for c in df.columns if 'desc' in c or 'detail' in c), df.columns[1])
            amount_col = next((c for c in df.columns if 'amount' in c or 'balance' not in c), df.columns[2])
            
            for _, row in df.iterrows():
                try:
                    amount_val = float(str(row[amount_col]).replace(',', ''))
                    txn_type = 'debit' if amount_val < 0 else 'credit'
                    transactions.append({
                        "date": str(row[date_col]),
                        "description": str(row[desc_col]),
                        "amount": abs(amount_val),
                        "type": txn_type
                    })
                except:
                    continue

    return {
        "accountName": account_name,
        "accountNumber": account_number,
        "transactions": transactions
    }
