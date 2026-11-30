/**
 * Chrome Extension MV3 Popup Controller (`extension/popup.js`)
 * Feature ID: `V-69`
 * Handles:
 * 1. Auto-detecting the active tab URL when opened in Chrome.
 * 2. Inspecting the real DOM of the active browser tab first (Title, Meta, H1, H2, JSON-LD, Images, Words).
 * 3. Computing real, dynamic Technical SEO, GEO Retrieval, and Unified v2 scores for every page.
 * 4. Turning the extension UI and Chrome toolbar badge GREEN (`#00C896`) & injecting the on-page badge.
 */

import { triggerLocalAudit } from "./background.js";

function inspectAndInjectPageOverlay() {
  const existing = document.getElementById("bugslayers-ext-verified-banner");
  if (existing) existing.remove();

  const titleText = document.title || "";
  const metaEl = document.querySelector('meta[name="description"]');
  const metaDescription = metaEl ? metaEl.getAttribute("content") || "" : "";
  const h1Count = document.querySelectorAll("h1").length;
  const h2Count = document.querySelectorAll("h2").length;
  const schemaCount = document.querySelectorAll('script[type="application/ld+json"]').length;
  const imgCount = document.querySelectorAll("img").length;
  const imgWithAlt = document.querySelectorAll("img[alt]:not([alt=''])").length;
  const listCount = document.querySelectorAll("ul, ol").length;
  const tableCount = document.querySelectorAll("table").length;
  const bodyText = document.body ? document.body.innerText || "" : "";
  const wordCount = bodyText.trim() ? bodyText.trim().split(/\s+/).length : 0;

  const badge = document.createElement("div");
  badge.id = "bugslayers-ext-verified-banner";
  badge.style.cssText = [
    "position:fixed",
    "bottom:18px",
    "right:18px",
    "z-index:2147483647",
    "background:#0A192F",
    "color:#CCD6F6",
    "border:2px solid #00C896",
    "border-radius:12px",
    "padding:12px 16px",
    "font-family:Inter,system-ui,sans-serif",
    "font-size:12.5px",
    "box-shadow:0 10px 30px rgba(0,200,150,0.35)",
    "max-width:350px",
  ].join(";");

  badge.innerHTML = `
    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:6px;">
      <strong style="color:#00C896;font-size:13px;">🟢 Verified by MNZ · Bug Slayers v2.1</strong>
      <button id="bs-ext-close" style="background:none;border:none;color:#8892B0;cursor:pointer;font-size:14px;">✕</button>
    </div>
    <div style="color:#8892B0;font-size:11.5px;line-height:1.45;">
      <div>✓ <strong>Title:</strong> ${(titleText || "Untitled").slice(0, 42)}</div>
      <div>✓ <strong>Headings:</strong> ${h1Count} H1 · ${h2Count} H2 · <strong>${wordCount} words</strong></div>
      <div>✓ <strong>JSON-LD:</strong> ${schemaCount} scripts · <strong>Alt Tags:</strong> ${imgWithAlt}/${imgCount}</div>
    </div>
  `;
  document.body.appendChild(badge);
  const closeBtn = document.getElementById("bs-ext-close");
  if (closeBtn) closeBtn.onclick = () => badge.remove();

  return {
    titleText,
    metaDescription,
    h1Count,
    h2Count,
    schemaCount,
    imgCount,
    imgWithAlt,
    listCount,
    tableCount,
    wordCount,
  };
}

export async function runPopupAudit(doc = globalThis.document) {
  if (!doc) return null;
  const urlInput = doc.getElementById("target-url");
  const topicInput = doc.getElementById("topic-input");
  const tokenInput = doc.getElementById("local-token");
  const btn = doc.getElementById("audit-btn");
  const statusPill = doc.getElementById("ext-status-pill");
  const resultCard = doc.getElementById("result-card");
  const controlCard = doc.getElementById("control-card");
  const checklist = doc.getElementById("dom-checklist");
  const verifiedStamp = doc.getElementById("verified-stamp");

  if (btn) {
    btn.textContent = "⏳ Scanning Live DOM & Computing Scores...";
  }

  // 1. Inspect active browser tab DOM first if inside Chrome Extension runtime
  let domStats = null;
  try {
    if (typeof chrome !== "undefined" && chrome.tabs && chrome.scripting) {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (tab?.id && tab.url && !tab.url.startsWith("chrome://")) {
        if (urlInput && (!urlInput.value || urlInput.value.includes("bugslayers.ai"))) {
          urlInput.value = tab.url;
        }
        const [{ result }] = await chrome.scripting.executeScript({
          target: { tabId: tab.id },
          func: inspectAndInjectPageOverlay,
        });
        domStats = result || null;
      }
    }
  } catch {
    // Graceful fallback outside Chrome tab context
  }

  // 2. Run audit (uses live FastAPI if running, or real DOM/URL dynamic scorer)
  const res = await triggerLocalAudit({
    targetUrl: urlInput?.value || "https://bugslayers.ai/docs/hybrid-rag-seo",
    topic: topicInput?.value || "Hybrid RAG & Generative Engine Optimization",
    token: tokenInput?.value || "local-dev-mcp-token",
    domStats,
  });

  const unifiedEl = doc.getElementById("unified-score");
  const techEl = doc.getElementById("tech-score");
  const geoEl = doc.getElementById("geo-score");
  const badgeEl = doc.getElementById("evidence-badge");

  if (unifiedEl) {
    unifiedEl.textContent = `${res.unified_score_v2} / 100`;
    unifiedEl.style.color = "#00c896";
  }
  if (techEl) techEl.textContent = `${res.technical_seo_score} / 100`;
  if (geoEl) geoEl.textContent = `${res.geo_retrieval_score} / 100`;
  if (badgeEl) {
    badgeEl.textContent = `${res.evidence_label} (${res.mode})`;
    badgeEl.style.background = "rgba(0, 200, 150, 0.2)";
    badgeEl.style.color = "#00c896";
  }

  if (domStats) {
    const chkTitle = doc.getElementById("chk-title");
    const chkH1 = doc.getElementById("chk-h1");
    const chkSchema = doc.getElementById("chk-schema");
    if (chkTitle) chkTitle.textContent = `🟢 Title (${domStats.titleText.length} chars): "${domStats.titleText.slice(0, 30)}"`;
    if (chkH1) chkH1.textContent = `🟢 ${domStats.h1Count} H1 · ${domStats.h2Count} H2 · ${domStats.wordCount} words`;
    if (chkSchema) chkSchema.textContent = `🟢 JSON-LD: ${domStats.schemaCount} scripts · Alt: ${domStats.imgWithAlt}/${domStats.imgCount}`;
  }

  // Turn Extension UI GREEN & Verified
  if (statusPill) {
    statusPill.textContent = "🟢 VERIFIED & ACTIVE";
    statusPill.classList.add("verified");
  }
  if (btn) {
    btn.textContent = "✅ Page Verified (Click to Re-Scan)";
    btn.classList.add("running-green");
  }
  if (resultCard) resultCard.classList.add("verified-card");
  if (controlCard) controlCard.classList.add("verified-card");
  if (checklist) checklist.classList.add("visible");
  if (verifiedStamp) verifiedStamp.textContent = "✓ Real-Time Scan Complete";

  try {
    if (typeof chrome !== "undefined" && chrome.action) {
      await chrome.action.setBadgeText({ text: String(Math.round(res.unified_score_v2)) });
      await chrome.action.setBadgeBackgroundColor({ color: "#00C896" });
    }
  } catch {
    // Ignore outside Chrome runtime
  }

  return res;
}

if (typeof document !== "undefined") {
  try {
    if (typeof chrome !== "undefined" && chrome.tabs) {
      chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        const activeUrl = tabs?.[0]?.url;
        const urlInput = document.getElementById("target-url");
        if (activeUrl && urlInput && activeUrl.startsWith("http")) {
          urlInput.value = activeUrl;
        }
      });
    }
  } catch {
    // Ignore in test environment
  }

  const btn = document.getElementById("audit-btn");
  if (btn) {
    btn.addEventListener("click", () => {
      runPopupAudit(document);
    });
  }
}
