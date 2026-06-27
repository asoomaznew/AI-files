import React from "react";
import DashboardLayout, { type NavItemId } from "./components/DashboardLayout";
import DashboardHome from "./components/DashboardHome";
import AISettings from "./components/AISettings";
import MerchantEntryAutomation from "./components/MerchantEntryAutomation";
import WarbaEntryAutomation from "./components/WarbaEntryAutomation";
import EndingBalanceAutomation from "./components/EndingBalanceAutomation";
import MergePdfsAutomation from "./components/MergePdfsAutomation";
import POSEntryAutomation from "./components/POSEntryAutomation";
import POSReport from "./components/POSReport";
import SmartMergeAutomation from "./components/SmartMergeAutomation";
import Convert001To49Automation from "./components/Convert001To49Automation";
import PdfQaComponent from "./components/PdfQaComponent";
import PdfKeywordSearchComponent from "./components/PdfKeywordSearchComponent";
import RenamerComponent from "./components/RenamerComponent";

import { useAppStore } from "./store/useAppStore";
import { ChevronLeft } from "lucide-react";
import { AlertTriangleIcon } from "./components/icons";
import { AppMode } from "./types";

const ApiKeyWarningBanner: React.FC<{ onInfoClick: () => void }> = ({
  onInfoClick,
}) => (
  <div
    className="bg-red-900/50 border-l-4 border-red-500 text-red-200 p-4 mb-8 rounded-r-lg animate-fade-in"
    role="alert"
  >
    <div className="flex items-center">
      <AlertTriangleIcon className="h-8 w-8 text-red-400 mr-4 flex-shrink-0" />
      <div className="flex-grow">
        <p className="font-bold">Action Required: API Key Not Found</p>
        <p className="text-sm">
          AI features are disabled because the Google Gemini API key is not
          configured. Please set the{" "}
          <code className="bg-red-800/50 text-red-200 px-1.5 py-0.5 rounded">
            GEMINI_API_KEY
          </code>{" "}
          environment variable in your hosting environment.
        </p>
      </div>
      <button
        onClick={onInfoClick}
        className="ml-4 flex-shrink-0 text-sm font-semibold underline hover:text-white whitespace-nowrap"
      >
        How to fix this
      </button>
    </div>
  </div>
);

export default function App() {
  const mode = useAppStore((state) => state.appMode);
  const setMode = useAppStore((state) => state.setAppMode);
  const llmConfig = useAppStore((state) => state.llmConfig);

  const isApiKeyMissing = llmConfig.provider === 'gemini' && !import.meta.env.VITE_GEMINI_API_KEY;

  const handleNavChange = (navId: NavItemId) => {
    switch (navId) {
      case "dashboard":         setMode("home"); break;
      case "invoices":          setMode("entry"); break;
      case "bank_statements":   setMode("warba_entry"); break;
      case "journal_entries":   setMode("entry"); break;
      case "ocr_queue":         setMode("keyword_search"); break;
      case "ai_models":         setMode("ai_settings"); break;
      case "processing_jobs":   setMode("pos_report"); break;
      case "settings":          setMode("ai_settings"); break;
    }
  };

  const activeNav: NavItemId =
    mode === "home"             ? "dashboard"
    : mode === "entry"          ? "invoices"
    : mode === "warba_entry"    ? "bank_statements"
    : mode === "keyword_search" ? "ocr_queue"
    : mode === "ai_settings"    ? "ai_models"
    : mode === "pos_report"     ? "processing_jobs"
    : "dashboard";

  return (
    <DashboardLayout activeNav={activeNav} onNavChange={handleNavChange}>
      {/* API Key Warning */}
      {isApiKeyMissing && (
        <div className="mb-6">
          <ApiKeyWarningBanner onInfoClick={() => setMode("ai_settings")} />
        </div>
      )}

      {/* Back button for sub-tools */}
      {mode !== "home" && (
        <button
          onClick={() => setMode("home")}
          className="flex items-center gap-2 mb-5 px-3 py-1.5 text-sm text-slate-400 hover:text-slate-200 rounded-lg hover:bg-white/5 transition-colors border border-transparent hover:border-white/10"
        >
          <ChevronLeft size={16} />
          Back to Dashboard
        </button>
      )}

      {/* Pages */}
      {mode === "home" && (
        <DashboardHome onNavigate={(m) => setMode(m as AppMode)} />
      )}
      {mode === "ai_settings" && <AISettings />}
      {mode === "entry" && <MerchantEntryAutomation />}
      {mode === "rename" && <RenamerComponent />}
      {mode === "warba_entry" && <WarbaEntryAutomation />}
      {mode === "keyword_search" && <PdfKeywordSearchComponent />}
      {mode === "search" && <PdfQaComponent />}
      {mode === "convert_001_to_49" && <Convert001To49Automation />}
      {mode === "ending_balance" && <EndingBalanceAutomation />}
      {mode === "merge_pdfs" && <MergePdfsAutomation />}
      {mode === "pos_entry" && <POSEntryAutomation />}
      {mode === "pos_report" && <POSReport />}
      {mode === "smart_merge" && <SmartMergeAutomation />}
    </DashboardLayout>
  );
}
