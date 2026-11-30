/**
 * Audit State Management Hook & Context (`frontend/src/hooks/useAudit.js`)
 * Manages active jobId, Mock-Data Mode (`F-04`) toggle, Language/RTL (`en`, `ur`, `roman_ur`),
 * and live/mock data synchronization across all 21 pages.
 */

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { API_BASE, apiClient, validateAuditUrlClient } from "../api/client.js";
import { getFullMockAuditBundle, MOCK_JOB_ID } from "../mock/mockDataStore.js";

const AuditContext = createContext(null);

export function AuditProvider({ children }) {
  const [mockMode, setMockMode] = useState(true);
  const [language, setLanguage] = useState("en"); // "en" | "ur" | "roman_ur"
  const [jobId, setJobId] = useState(MOCK_JOB_ID);
  const [activePayload, setActivePayload] = useState(null);
  const [bundle, setBundle] = useState(() => getFullMockAuditBundle());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Sync HTML dir="rtl" attribute when Arabic-script Urdu ("ur") is selected (V-45)
  useEffect(() => {
    const isRtl = language === "ur";
    if (typeof document !== "undefined") {
      document.documentElement.setAttribute("dir", isRtl ? "rtl" : "ltr");
      document.documentElement.setAttribute("lang", language === "ur" ? "ur" : "en");
    }
  }, [language]);

  const refreshAuditData = useCallback(
    async (targetJobId = jobId, useMock = mockMode, customPayload = activePayload) => {
      const adaptedBase = getFullMockAuditBundle(customPayload);
      if (useMock) {
        setBundle(adaptedBase);
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const [
          status,
          technicalSeo,
          retrieval,
          coverage,
          evidence,
          report,
          brandTruth,
          authenticityV2,
          competitors,
        ] = await Promise.all([
          apiClient.getAuditStatus(targetJobId, false),
          apiClient.getTechnicalSeo(targetJobId, false),
          apiClient.getRetrievalAudit(targetJobId, false),
          apiClient.getCoverageAudit(targetJobId, false),
          apiClient.getEvidenceCollection(targetJobId, false),
          apiClient.getUnifiedReport(targetJobId, false),
          apiClient.getBrandTruth(targetJobId, false),
          apiClient.getAuthenticityV2(targetJobId, false),
          apiClient.discoverCompetitors(
            {
              job_id: targetJobId,
              target_url: customPayload?.target_url || adaptedBase.report.target_url,
              topic: customPayload?.topic || adaptedBase.report.topic,
              user_supplied_urls: customPayload?.reference_urls || [],
            },
            false
          ),
        ]);
        setBundle({
          ...adaptedBase,
          jobId: targetJobId,
          status,
          technicalSeo,
          retrieval,
          coverage,
          evidence,
          report,
          brandTruth,
          authenticityV2,
          competitors,
        });
      } catch (err) {
        setBundle(adaptedBase);
        setError(err.message || "Failed to refresh live audit data; displaying adapted fallback.");
      } finally {
        setLoading(false);
      }
    },
    [jobId, mockMode, activePayload]
  );

  const startNewAudit = useCallback(
    async (formPayload) => {
      setError(null);
      const urlCheck = validateAuditUrlClient(formPayload.target_url);
      if (!urlCheck.valid) {
        setError(urlCheck.reason);
        throw new Error(urlCheck.reason);
      }

      // Attempt live HTTP DOM inspection via Vite dev middleware (`/__live_inspect`) or production FastAPI (`/api/live-inspect`)
      let liveDom = formPayload.liveDom || null;
      if (!liveDom && typeof fetch !== "undefined") {
        const qs = new URLSearchParams({
          url: urlCheck.normalizedUrl,
          topic: formPayload.topic || "AI SEO & GEO Optimization",
        });
        for (const endpoint of [`/__live_inspect?${qs.toString()}`, `${API_BASE}/live-inspect?${qs.toString()}`]) {
          try {
            const domRes = await fetch(endpoint);
            const contentType = domRes.headers.get("content-type") || "";
            if (domRes.ok && contentType.includes("application/json")) {
              const parsedDom = await domRes.json();
              if (parsedDom && parsedDom.ok) {
                liveDom = parsedDom;
                break;
              }
            }
          } catch {
            // Try next endpoint or fall back to structural analyzer
          }
        }
      }

      const normalizedPayload = {
        ...formPayload,
        target_url: urlCheck.normalizedUrl,
        forceDynamic: true,
        liveDom,
      };
      setActivePayload(normalizedPayload);
      setLoading(true);
      try {
        const res = await apiClient.startAudit(normalizedPayload, mockMode);
        const newJobId = res.job_id || MOCK_JOB_ID;
        setJobId(newJobId);
        await refreshAuditData(newJobId, mockMode, normalizedPayload);
        return getFullMockAuditBundle(normalizedPayload);
      } catch (err) {
        setError(err.message);
        throw err;
      } finally {
        setLoading(false);
      }
    },
    [mockMode, refreshAuditData]
  );

  const cancelCurrentAudit = useCallback(async () => {
    const res = await apiClient.cancelAudit(jobId, mockMode);
    setBundle((prev) => ({
      ...prev,
      status: { ...prev.status, status: "cancelled", current_stage: "cancelled" },
    }));
    return res;
  }, [jobId, mockMode]);

  const sendCopilotMessage = useCallback(
    async (questionText) => {
      if (!questionText || !questionText.trim()) return;
      const userMsg = { role: "user", content: questionText.trim() };
      setBundle((prev) => ({
        ...prev,
        copilotMessages: [...prev.copilotMessages, userMsg],
      }));

      const reply = await apiClient.sendCopilotChat(
        { job_id: jobId, question: questionText.trim() },
        mockMode
      );
      const assistantMsg = {
        role: "assistant",
        content: reply.answer,
        citations: reply.citations || [],
        refused: Boolean(reply.refused),
        faithfulness_score: reply.faithfulness_score ?? 0.94,
        evidence_label: reply.evidence_label || "Model estimate",
      };
      setBundle((prev) => ({
        ...prev,
        copilotMessages: [...prev.copilotMessages, assistantMsg],
      }));
      return assistantMsg;
    },
    [jobId, mockMode]
  );

  const value = {
    mockMode,
    setMockMode,
    language,
    setLanguage,
    isRtl: language === "ur",
    jobId,
    setJobId,
    bundle,
    setBundle,
    loading,
    error,
    setError,
    startNewAudit,
    cancelCurrentAudit,
    refreshAuditData,
    sendCopilotMessage,
  };

  return React.createElement(AuditContext.Provider, { value }, children);
}

export function useAudit() {
  const ctx = useContext(AuditContext);
  if (!ctx) {
    throw new Error("useAudit must be used within an <AuditProvider>");
  }
  return ctx;
}

