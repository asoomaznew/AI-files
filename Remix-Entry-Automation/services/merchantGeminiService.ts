import { Type } from "@google/genai";
import { generateContentWithRetry, checkApiKeyForGemini } from "./llmGateway";
import { ExtractedData } from '../types';

const responseSchema = {
  type: Type.OBJECT,
  properties: {
    accountName: {
      type: Type.STRING,
      description: "The primary account holder's name or company name found in the statement.",
    },
    accountNumber: {
      type: Type.STRING,
      description: "The bank account number found in the statement. This can be a long numeric string or a shorter alphanumeric identifier (e.g., 'KIBXX-1234'). Extract whichever is present.",
    },
    transactions: {
      type: Type.ARRAY,
      description: "A list of all credit transactions (deposits) and debit transactions (withdrawals, payments).",
      items: {
        type: Type.OBJECT,
        properties: {
          date: {
            type: Type.STRING,
            description: "Transaction date in YYYY-MM-DD format.",
          },
          description: {
            type: Type.STRING,
            description: "The full, original transaction description.",
          },
          amount: {
            type: Type.NUMBER,
            description: "The numeric transaction amount.",
          },
          type: {
            type: Type.STRING,
            description: "The type of transaction, must be either 'credit' or 'debit'.",
            enum: ['credit', 'debit'],
          },
        },
        required: ["date", "description", "amount", "type"],
      },
    },
  },
  required: ["accountName", "accountNumber", "transactions"],
};

export async function extractTransactionsFromText(text: string): Promise<ExtractedData> {
  checkApiKeyForGemini();
  
  const truncatedText = text.substring(0, 100000);
  const prompt = `
    You are an expert financial data extraction API.
    Analyze the following bank statement text. Your task is to:
    1. Identify the primary account holder's name (e.g., "YARROW POLYCLINIC").
    2. Identify the bank Account Number for the statement (e.g., "KIBXX-1234" or "011010198602").
    3. Extract ALL transactions, both CREDIT (deposits, incoming funds) and DEBIT (withdrawals, payments made, fees). DO NOT MISS OR SKIP A SINGLE TRANSACTION.
    4. For each transaction, you must identify its type as either 'credit' or 'debit'. Pay close attention to keywords. For example, 'PURCHASE', 'WITHDRAWAL', 'FEE', 'PAYMENT', 'PMT', or 'CHARGE' usually indicate a 'debit'. Conversely, 'DEPOSIT' or 'TRANSFER FROM' usually indicate a 'credit'.
    5. The amount must always be a positive absolute number. Do not return negative amounts; use the transaction type field to indicate direction.
    6. Format the extracted data into a JSON object that strictly follows the provided schema.
    7. Ensure dates are standardized to YYYY-MM-DD format if possible. If year is ambiguous, assume the current year.

    CRITICAL INSTRUCTION: You must extract every single transaction from the text. Missing even one transaction is a catastrophic failure. Take your time and output all of them.

    Bank Statement Text:
    ---
    ${truncatedText}
    ---
  `;

  try {
    const response = await generateContentWithRetry({
      model: "gemini-2.5-flash",
      contents: prompt,
      config: {
        responseMimeType: "application/json",
        responseSchema: responseSchema,
        maxOutputTokens: 8192,
      },
    });

    const rawText = response.text?.trim();

    if (!rawText) {
        throw new Error("The AI model returned an empty response.");
    }

    let parsedData;
    try {
        const cleanedJsonText = rawText.replace(/^```json\s*/, '').replace(/\s*```$/, '');
        parsedData = JSON.parse(cleanedJsonText);
    } catch (e) {
        console.error("Failed to parse AI response as JSON.", "Raw response:", rawText, "Error:", e);
        if (rawText.toLowerCase() === 'undefined') {
             throw new Error("The AI failed to extract data. Document may be invalid or contains no transactions.");
        }
        throw new Error("The AI returned data in an unexpected format.");
    }
    
    if (!parsedData || typeof parsedData !== 'object' || !parsedData.accountName || !parsedData.accountNumber || !Array.isArray(parsedData.transactions)) {
        throw new Error("AI response is missing required data fields.");
    }
    
    return parsedData as ExtractedData;

  } catch (error) {
    console.error("Error calling Gemini API:", error);
    if (error instanceof Error) {
        throw new Error(`Gemini API Error: ${error.message}`);
    }
    throw new Error("An unexpected error occurred while communicating with the AI.");
  }
}
