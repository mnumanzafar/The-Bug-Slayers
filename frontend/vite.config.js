import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

/**
 * Vite Dev Server Middleware (`/__live_inspect?url=...`)
 * Fetches any live public URL from Node.js (bypassing browser CORS restrictions)
 * and extracts real HTML/DOM SEO & GEO telemetry (<title>, <meta description>,
 * <h1>/<h2>/<h3> headings, Schema.org JSON-LD scripts, canonical tag, image alt ratio,
 * word count, tables/lists, HTTP status, and response time in ms).
 */
function liveSeoDomInspectorPlugin() {
  return {
    name: "live-seo-dom-inspector",
    configureServer(server) {
      server.middlewares.use("/__live_inspect", async (req, res) => {
        try {
          const reqUrl = new URL(req.url || "", "http://127.0.0.1");
          const targetUrl = (reqUrl.searchParams.get("url") || "").trim();
          const topic = (reqUrl.searchParams.get("topic") || "").trim();

          if (!targetUrl || !/^https?:\/\//i.test(targetUrl)) {
            res.statusCode = 400;
            res.setHeader("Content-Type", "application/json");
            res.end(JSON.stringify({ ok: false, error: "Invalid URL" }));
            return;
          }

          const t0 = Date.now();
          const controller = new AbortController();
          const timer = setTimeout(() => controller.abort(), 6500);

          const response = await fetch(targetUrl, {
            signal: controller.signal,
            headers: {
              "User-Agent":
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 BugSlayersAudit/2.1",
              Accept: "text/html,application/xhtml+xml",
            },
          });
          clearTimeout(timer);

          const html = await response.text();
          const latencyMs = Date.now() - t0;

          const titleMatch = html.match(/<title[^>]*>([\s\S]*?)<\/title>/i);
          const pageTitle = titleMatch
            ? titleMatch[1].replace(/\s+/g, " ").trim()
            : "";

          const metaDescMatch =
            html.match(
              /<meta[^>]+name=["']description["'][^>]+content=["']([^"']*)["']/i
            ) ||
            html.match(
              /<meta[^>]+content=["']([^"']*)["'][^>]+name=["']description["']/i
            );
          const metaDescription = metaDescMatch ? metaDescMatch[1].trim() : "";

          const canonicalMatch = html.match(
            /<link[^>]+rel=["']canonical["'][^>]+href=["']([^"']*)["']/i
          );
          const canonicalUrl = canonicalMatch ? canonicalMatch[1].trim() : "";

          const h1Matches = [...html.matchAll(/<h1[^>]*>([\s\S]*?)<\/h1>/gi)];
          const h1Texts = h1Matches
            .map((m) => m[1].replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim())
            .filter(Boolean);

          const h2Matches = [...html.matchAll(/<h2[^>]*>([\s\S]*?)<\/h2>/gi)];
          const h2Texts = h2Matches
            .map((m) => m[1].replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim())
            .filter(Boolean)
            .slice(0, 12);

          const h3Count = (html.match(/<h3[\s>]/gi) || []).length;
          const jsonLdCount = (
            html.match(/type=["']application\/ld\+json["']/gi) || []
          ).length;

          const imgTags = html.match(/<img\b[^>]*>/gi) || [];
          const imgCount = imgTags.length;
          const imgWithAlt = imgTags.filter((tag) =>
            /\balt=["'][^"']+["']/i.test(tag)
          ).length;

          const tableCount = (html.match(/<table[\s>]/gi) || []).length;
          const listCount = (html.match(/<(ul|ol)[\s>]/gi) || []).length;

          const cleanText = html
            .replace(/<script[\s\S]*?<\/script>/gi, " ")
            .replace(/<style[\s\S]*?<\/style>/gi, " ")
            .replace(/<[^>]+>/g, " ")
            .replace(/\s+/g, " ")
            .trim();
          const words = cleanText ? cleanText.split(" ") : [];
          const wordCount = words.length;

          // Topic keyword match percentage
          const topicTokens = topic
            .toLowerCase()
            .split(/[^a-z0-9]+/)
            .filter((w) => w.length > 2);
          const lowerText = (pageTitle + " " + metaDescription + " " + cleanText.slice(0, 15000)).toLowerCase();
          const matchedTokens = topicTokens.filter((t) => lowerText.includes(t));
          const topicMatchRatio =
            topicTokens.length > 0
              ? matchedTokens.length / topicTokens.length
              : 0.75;

          res.statusCode = 200;
          res.setHeader("Content-Type", "application/json");
          res.end(
            JSON.stringify({
              ok: true,
              source: "Observed (Live HTTP Fetch)",
              statusCode: response.status,
              latencyMs,
              finalUrl: response.url || targetUrl,
              pageTitle,
              metaDescription,
              canonicalUrl,
              h1Count: h1Texts.length,
              firstH1: h1Texts[0] || "",
              h2Count: h2Matches.length,
              h2Texts,
              h3Count,
              jsonLdCount,
              imgCount,
              imgWithAlt,
              tableCount,
              listCount,
              wordCount,
              topicMatchRatio,
            })
          );
        } catch (err) {
          res.statusCode = 200;
          res.setHeader("Content-Type", "application/json");
          res.end(
            JSON.stringify({
              ok: false,
              source: "Rule / Heuristic Analyzer",
              error: String(err?.message || err),
            })
          );
        }
      });
    },
  };
}

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react(), liveSeoDomInspectorPlugin()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: true,
  },
});
