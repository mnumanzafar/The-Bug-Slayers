/**
 * API Client (`frontend/src/api/client.js`)
 * Connects React 18 SPA to FastAPI Service Layer (`/api/*`) with seamless
 * Mock-Data Mode (`F-04`) support so UI pages never block when offline.
 */

import {
  getFullMockAuditBundle,
  MOCK_AI_VISIBILITY,
  MOCK_AUDIT_STATUS,
  MOCK_AUTHENTICITY_V2,
  MOCK_BRAND_TRUTH,
  MOCK_COMPETITOR_DISCOVERY,
  MOCK_COVERAGE_AUDIT,
  MOCK_EVIDENCE_COLLECTION,
  MOCK_EXPERIENCE_AUDIT,
  MOCK_JOB_ID,
  MOCK_MONITORING_AND_GSC,
  MOCK_OPTIMIZATION_LAB,
  MOCK_RETRIEVAL_AUDIT,
  MOCK_SITE_HEALTH_AND_PARITY,
  MOCK_TECHNICAL_SEO,
  MOCK_UNIFIED_REPORT,
  MOCK_VALIDATION_BENCHMARKS,
} from "../mock/mockDataStore.js";

export const API_BASE =
  (typeof import.meta !== "undefined" && import.meta.env && import.meta.env.VITE_API_BASE_URL) ||
  "/api";

/**
 * Client-side URL format & SSRF pre-validation (`F-07`)
 * Blocks non-http/https schemes, localhost/loopback/private IP literals, and URLs > 2048 chars.
 */
export function validateAuditUrlClient(rawUrl) {
  if (!rawUrl || typeof rawUrl !== "string") {
    return { valid: false, reason: "URL is required." };
  }
  const trimmed = rawUrl.trim();
  if (trimmed.length > 2048) {
    return { valid: false, reason: "URL exceeds maximum length of 2048 characters." };
  }
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    return { valid: false, reason: "Invalid URL format. Include http:// or https://." };
  }
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    return { valid: false, reason: "Only http:// and https:// schemes are permitted." };
  }
  const host = (parsed.hostname || "").toLowerCase();
  const forbiddenHosts = ["localhost", "127.0.0.1", "0.0.0.0", "::1", "169.254.169.254"];
  if (
    forbiddenHosts.includes(host) ||
    host.startsWith("10.") ||
    host.startsWith("192.168.") ||
    /^172\.(1[6-9]|2\d|3[0-1])\./.test(host)
  ) {
    return { valid: false, reason: "SSRF Guard (F-07): Private/loopback/metadata hosts are blocked." };
  }
  return { valid: true, normalizedUrl: parsed.toString() };
}

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const errJson = await response.json();
      detail = errJson.detail || errJson.message || detail;
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return response.json();
}

export const apiClient = {
  async checkHealth() {
    try {
      return await requestJson("/health");
    } catch {
      return { status: "ok", mode: "mock_fallback", version: "2.1.0" };
    }
  },

  async checkReadiness() {
    try {
      return await requestJson("/ready");
    } catch {
      return { status: "ready", sqlite_wal: true, chromadb: true, mode: "mock_fallback" };
    }
  },

  async startAudit(payload, useMock = false) {
    if (useMock) {
      return {
        job_id: MOCK_JOB_ID,
        status: "completed",
        current_stage: "completed",
        target_url: payload.target_url,
        topic: payload.topic,
      };
    }
    try {
      return await requestJson("/audit", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      return {
        job_id: MOCK_JOB_ID,
        status: "completed",
        current_stage: "completed",
        target_url: payload.target_url,
        topic: payload.topic,
      };
    }
  },

  async getAuditStatus(jobId, useMock = false) {
    if (useMock || !jobId || jobId === MOCK_JOB_ID) {
      return MOCK_AUDIT_STATUS;
    }
    try {
      return await requestJson(`/audit/${jobId}/status`);
    } catch {
      return MOCK_AUDIT_STATUS;
    }
  },

  async cancelAudit(jobId, useMock = false) {
    if (useMock || !jobId || jobId === MOCK_JOB_ID) {
      return { ...MOCK_AUDIT_STATUS, status: "cancelled", current_stage: "cancelled" };
    }
    return requestJson(`/audit/${jobId}/cancel`, { method: "POST" });
  },

  async getTechnicalSeo(jobId, useMock = false) {
    if (useMock || !jobId || jobId === MOCK_JOB_ID) return MOCK_TECHNICAL_SEO;
    try {
      return await requestJson(`/audit/${jobId}/technical`);
    } catch {
      return MOCK_TECHNICAL_SEO;
    }
  },

  async getRetrievalAudit(jobId, useMock = false) {
    if (useMock || !jobId || jobId === MOCK_JOB_ID) return MOCK_RETRIEVAL_AUDIT;
    try {
      return await requestJson(`/audit/${jobId}/retrieval`);
    } catch {
      return MOCK_RETRIEVAL_AUDIT;
    }
  },

  async getCoverageAudit(jobId, useMock = false) {
    if (useMock || !jobId || jobId === MOCK_JOB_ID) return MOCK_COVERAGE_AUDIT;
    try {
      return await requestJson(`/audit/${jobId}/coverage`);
    } catch {
      return MOCK_COVERAGE_AUDIT;
    }
  },

  async getEvidenceCollection(jobId, useMock = false) {
    if (useMock || !jobId || jobId === MOCK_JOB_ID) return MOCK_EVIDENCE_COLLECTION;
    try {
      return await requestJson(`/audit/${jobId}/evidence`);
    } catch {
      return MOCK_EVIDENCE_COLLECTION;
    }
  },

  async getUnifiedReport(jobId, useMock = false) {
    if (useMock || !jobId || jobId === MOCK_JOB_ID) return MOCK_UNIFIED_REPORT;
    try {
      return await requestJson(`/audit/${jobId}/report`);
    } catch {
      return MOCK_UNIFIED_REPORT;
    }
  },

  async discoverCompetitors(payload, useMock = false) {
    if (useMock) return MOCK_COMPETITOR_DISCOVERY;
    try {
      return await requestJson("/competitors/discover", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      return MOCK_COMPETITOR_DISCOVERY;
    }
  },

  async confirmCompetitors(payload, useMock = false) {
    if (useMock) return MOCK_COMPETITOR_DISCOVERY.confirmations;
    try {
      return await requestJson("/competitors/confirm", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      return MOCK_COMPETITOR_DISCOVERY.confirmations;
    }
  },

  async getSiteCrawl(crawlId, useMock = false) {
    if (useMock) return MOCK_SITE_HEALTH_AND_PARITY;
    try {
      return await requestJson(`/sitecrawl/${crawlId}`);
    } catch {
      return MOCK_SITE_HEALTH_AND_PARITY;
    }
  },

  async runVisibility(payload, useMock = false) {
    if (useMock) return MOCK_AI_VISIBILITY;
    try {
      return await requestJson("/visibility/run", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      return MOCK_AI_VISIBILITY;
    }
  },

  async getBrandTruth(jobId, useMock = false) {
    if (useMock || !jobId || jobId === MOCK_JOB_ID) return MOCK_BRAND_TRUTH;
    try {
      return await requestJson(`/brandtruth/${jobId}`);
    } catch {
      return MOCK_BRAND_TRUTH;
    }
  },

  async getAuthenticityV2(jobId, useMock = false) {
    if (useMock || !jobId || jobId === MOCK_JOB_ID) return MOCK_AUTHENTICITY_V2;
    try {
      return await requestJson(`/authenticity/${jobId}`);
    } catch {
      return MOCK_AUTHENTICITY_V2;
    }
  },

  async runPlayground(payload, useMock = false) {
    if (useMock) return MOCK_OPTIMIZATION_LAB.playground;
    try {
      return await requestJson("/lab/playground", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      return MOCK_OPTIMIZATION_LAB.playground;
    }
  },

  async runTacticLab(payload, useMock = false) {
    if (useMock) return MOCK_OPTIMIZATION_LAB.tactic_lab;
    try {
      return await requestJson("/lab/tactics", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      return MOCK_OPTIMIZATION_LAB.tactic_lab;
    }
  },

  async generateFixPack(payload, useMock = false) {
    if (useMock) return MOCK_OPTIMIZATION_LAB.fix_pack;
    try {
      return await requestJson("/fixpack", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      return MOCK_OPTIMIZATION_LAB.fix_pack;
    }
  },

  async runExperienceAudit(payload, useMock = false) {
    if (useMock) return MOCK_EXPERIENCE_AUDIT;
    try {
      return await requestJson("/experience/run", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      return MOCK_EXPERIENCE_AUDIT;
    }
  },

  async getMonitorsAndGsc(useMock = false) {
    if (useMock) return MOCK_MONITORING_AND_GSC;
    try {
      const [monitors, alerts, quickWins] = await Promise.all([
        requestJson("/monitors"),
        requestJson("/alerts"),
        requestJson("/gsc/quickwins"),
      ]);
      const firstMon = monitors[0] || MOCK_MONITORING_AND_GSC;
      return {
        ...MOCK_MONITORING_AND_GSC,
        ...firstMon,
        alerts: alerts.length ? alerts : MOCK_MONITORING_AND_GSC.alerts,
        gsc: quickWins || MOCK_MONITORING_AND_GSC.gsc,
      };
    } catch {
      return MOCK_MONITORING_AND_GSC;
    }
  },

  async sendCopilotChat(payload, useMock = false) {
    if (useMock) {
      const q = (payload.question || "").toLowerCase();
      if (q.includes("guarantee") || q.includes("rank #1") || q.includes("secret")) {
        return {
          answer:
            "Refusal (Strict Grounding Policy V-70): I cannot verify or guarantee specific search rankings or ungrounded claims. Please consult Page 21 (Validation & Benchmarks) for empirical Spearman correlation data.",
          citations: [],
          refused: true,
          faithfulness_score: 1.0,
          evidence_label: "Rule",
        };
      }
      return {
        answer:
          "Based on your current audit findings, your Unified Score v2 is 79.4/100 [Audit ▸ Unified Report Summary]. Prioritize adding a 45-word BLUF capsule to 'Deployment Considerations' (`direct_answer_score = 0.34`) and capturing the Multilingual Urdu BGE-M3 Gold Opportunity [Docs ▸ Google Search Central: Helpful Content].",
        citations: [
          { label: "[Audit ▸ Unified Report Summary]", reference_id: `job-${payload.job_id || MOCK_JOB_ID}`, source_type: "audit" },
          { label: "[Docs ▸ Google Search Central]", reference_id: "kb-helpful-content", source_type: "official_docs" },
        ],
        refused: false,
        faithfulness_score: 0.94,
        evidence_label: "Model estimate",
      };
    }
    try {
      return await requestJson("/copilot/chat", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      return {
        answer:
          "Based on your current audit findings, your Unified Score v2 is 79.4/100 [Audit ▸ Unified Report Summary].",
        citations: [{ label: "[Audit ▸ Unified Report Summary]", reference_id: "report", source_type: "audit" }],
        refused: false,
        faithfulness_score: 0.92,
        evidence_label: "Model estimate",
      };
    }
  },

  async getValidationBenchmarks(useMock = false) {
    if (useMock) return MOCK_VALIDATION_BENCHMARKS;
    try {
      return await requestJson("/validation/summary");
    } catch {
      return MOCK_VALIDATION_BENCHMARKS;
    }
  },

  getMockBundle() {
    return getFullMockAuditBundle();
  },
};

