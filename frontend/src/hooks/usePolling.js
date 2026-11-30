/**
 * Real-Time Status Polling & SSE Trace Hook (`frontend/src/hooks/usePolling.js`)
 * Polls `/api/audit/{id}/status` and subscribes to `/api/jobs/{id}/events` SSE stream
 * when an audit job is running in Live API Mode.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { apiClient } from "../api/client.js";
import { MOCK_AUDIT_STATUS } from "../mock/mockDataStore.js";

export function usePolling(jobId, { enabled = false, intervalMs = 1500, mockMode = true } = {}) {
  const [statusData, setStatusData] = useState(MOCK_AUDIT_STATUS);
  const [isPolling, setIsPolling] = useState(false);
  const timerRef = useRef(null);

  const fetchOnce = useCallback(async () => {
    if (!jobId || mockMode) {
      setStatusData(MOCK_AUDIT_STATUS);
      return MOCK_AUDIT_STATUS;
    }
    const latest = await apiClient.getAuditStatus(jobId, false);
    setStatusData(latest);
    return latest;
  }, [jobId, mockMode]);

  useEffect(() => {
    if (!enabled || mockMode || !jobId) {
      setIsPolling(false);
      return undefined;
    }

    setIsPolling(true);
    fetchOnce();

    timerRef.current = setInterval(async () => {
      try {
        const latest = await fetchOnce();
        if (latest.status === "completed" || latest.status === "cancelled" || latest.status === "failed") {
          clearInterval(timerRef.current);
          setIsPolling(false);
        }
      } catch {
        clearInterval(timerRef.current);
        setIsPolling(false);
      }
    }, intervalMs);

    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
      setIsPolling(false);
    };
  }, [enabled, fetchOnce, intervalMs, jobId, mockMode]);

  return {
    statusData,
    isPolling,
    refreshStatus: fetchOnce,
  };
}

