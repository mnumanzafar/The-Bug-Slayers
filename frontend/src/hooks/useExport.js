/**
 * Report & Role-Pack Export Hook (`frontend/src/hooks/useExport.js`)
 * Supports PDF, JSON, CSV, Executive 1-Page PDF, Developer JSON Pack,
 * Content Brief Markdown (`V-67`), and Fix Pack bundle downloads (`V-52`).
 */

import { useCallback, useState } from "react";
import { MOCK_JOB_ID, MOCK_OPTIMIZATION_LAB, MOCK_UNIFIED_REPORT } from "../mock/mockDataStore.js";

function triggerBrowserDownload(filename, content, mimeType = "application/json") {
  if (typeof window === "undefined" || typeof document === "undefined") {
    return { filename, size: content.length, mimeType };
  }
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
  return { filename, size: content.length, mimeType };
}

export function useExport(jobId = MOCK_JOB_ID, mockMode = true) {
  const [exportingFormat, setExportingFormat] = useState(null);
  const [lastExported, setLastExported] = useState(null);

  const downloadExport = useCallback(
    async (format = "json") => {
      setExportingFormat(format);
      try {
        const cleanFormat = format.toLowerCase();
        if (!mockMode && jobId && jobId !== MOCK_JOB_ID) {
          const endpointMap = {
            pdf: `/api/audit/${jobId}/export/pdf`,
            json: `/api/audit/${jobId}/export/json`,
            csv: `/api/audit/${jobId}/export/csv`,
            executive: `/api/audit/${jobId}/export/role/executive`,
            developer: `/api/audit/${jobId}/export/role/developer`,
            content: `/api/audit/${jobId}/export/role/content`,
            fixpack: `/api/fixpack/${jobId}/download`,
          };
          const targetUrl = endpointMap[cleanFormat] || endpointMap.json;
          const res = await fetch(targetUrl);
          if (res.ok) {
            const textOrBytes = await res.text();
            const ext = cleanFormat === "executive" ? "pdf" : cleanFormat === "content" ? "md" : cleanFormat;
            const info = triggerBrowserDownload(`audit_${jobId}.${ext}`, textOrBytes, res.headers.get("content-type") || "text/plain");
            setLastExported(info);
            return info;
          }
        }

        // Deterministic Mock / Fallback Export Generation
        if (cleanFormat === "csv") {
          const csvRows = [
            "recommendation_id,priority,priority_score,roadmap_horizon,title,evidence_label",
            ...MOCK_UNIFIED_REPORT.recommendations.map(
              (r) => `"${r.recommendation_id}","${r.priority}",${r.priority_score},"${r.roadmap_horizon}","${r.title}","${r.evidence_label}"`
            ),
          ].join("\n");
          const info = triggerBrowserDownload(`audit_${jobId}.csv`, csvRows, "text/csv");
          setLastExported(info);
          return info;
        }

        if (cleanFormat === "content") {
          const md = [
            `# Content Writer Brief — ${MOCK_UNIFIED_REPORT.topic}`,
            `Target URL: ${MOCK_UNIFIED_REPORT.target_url}`,
            `Unified Score v2: ${MOCK_UNIFIED_REPORT.unified_score_v2}/100`,
            "",
            "## Priority Content Actions",
            ...MOCK_UNIFIED_REPORT.recommendations.map(
              (r, idx) => `${idx + 1}. **${r.title}** (${r.priority.toUpperCase()} — ${r.roadmap_horizon})\n   ${r.description}`
            ),
          ].join("\n");
          const info = triggerBrowserDownload(`content_brief_${jobId}.md`, md, "text/markdown");
          setLastExported(info);
          return info;
        }

        if (cleanFormat === "fixpack") {
          const payload = JSON.stringify(MOCK_OPTIMIZATION_LAB.fix_pack, null, 2);
          const info = triggerBrowserDownload(`fixpack_${jobId}.json`, payload, "application/json");
          setLastExported(info);
          return info;
        }

        const jsonContent = JSON.stringify(MOCK_UNIFIED_REPORT, null, 2);
        const ext = cleanFormat === "pdf" || cleanFormat === "executive" ? "pdf" : "json";
        const info = triggerBrowserDownload(`audit_${jobId}_${cleanFormat}.${ext}`, jsonContent, "application/json");
        setLastExported(info);
        return info;
      } finally {
        setExportingFormat(null);
      }
    },
    [jobId, mockMode]
  );

  return {
    exportingFormat,
    lastExported,
    downloadExport,
  };
}

