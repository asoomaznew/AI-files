import { GoogleGenAI } from "@google/genai";
import { getLLMConfig, callLocalLLM } from "./localLlmService";

const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));
const modelsChain = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"];

const ai = new GoogleGenAI({ apiKey: process.env.API_KEY as string || "" });

export const generateContentWithRetry = async (aiParams: any, maxRetries = 3): Promise<any> => {
    const config = typeof window !== 'undefined' ? getLLMConfig() : { provider: 'gemini' as const };
    
    if (config.provider !== 'gemini') {
        return callLocalLLM(aiParams.contents, aiParams.config?.responseSchema, '', '');
    }

    if (!process.env.API_KEY) {
        throw new Error("Google Gemini API key is not configured.");
    }

    let attempt = 0;
    let modelIndex = 0;
    while (attempt < maxRetries) {
        const originalModel = aiParams.model;
        let currentModel = originalModel;
        
        if (modelsChain.includes(originalModel)) {
            currentModel = modelsChain[Math.min(modelIndex, modelsChain.length - 1)];
        }
        
        const params = { ...aiParams, model: currentModel };
        
        try {
            return await ai.models.generateContent(params);
        } catch (error: any) {
            console.error(`Gemini call failed with model ${currentModel}:`, error);
            
            const isPermissionOrNotFound = error?.status === 403 || 
                                          error?.code === 403 || 
                                          error?.message?.includes('403') || 
                                          error?.message?.includes('permission') ||
                                          error?.message?.includes('PERMISSION_DENIED') ||
                                          error?.status === 404 ||
                                          error?.code === 404 ||
                                          error?.message?.includes('404') ||
                                          error?.message?.includes('not found') ||
                                          error?.message?.includes('NOT_FOUND');
            
            if (isPermissionOrNotFound) {
                if (modelsChain.includes(originalModel) && modelIndex < modelsChain.length - 1) {
                    modelIndex++;
                    console.warn(`Permission or Not Found error on model ${currentModel}. Switching to next fallback model: ${modelsChain[modelIndex]}`);
                    continue; // Immediately try with the next model
                }
            }
            
            if (error?.status === 429 || error?.message?.includes('429') || error?.message?.includes('Quota exceeded')) {
                const match = error?.message?.match(/Please retry in (\d+\.?\d*)s/);
                const waitSeconds = match ? parseFloat(match[1]) : Math.pow(2, attempt) * 10;
                console.warn(`Rate limit hit. Retrying in ${waitSeconds} seconds... (Attempt ${attempt + 1}/${maxRetries})`);
                await delay(waitSeconds * 1000 + 1000); // Add 1 second buffer
                attempt++;
            } else {
                throw error;
            }
        }
    }
    throw new Error('Max retries exceeded for Gemini API.');
};

export const checkApiKeyForGemini = () => {
  const config = getLLMConfig();
  if (config.provider === 'gemini' && !process.env.API_KEY) {
    throw new Error("Google Gemini API key is not configured.");
  }
};
