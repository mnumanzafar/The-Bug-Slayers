# 🛡️ MNZ · The Bug Slayers (v2.1) — Complete Step-by-Step User Guide
**AI-Augmented SEO & Generative Engine Optimization (GEO) Precision Auditing Platform**

---

## 📌 1. What Does This Platform Do?
**The Bug Slayers (v2.1)** helps any website rank higher in **both**:
1. **Traditional Search Engines** (Google, Bing) via Technical SEO, Core Web Vitals, Schema.org JSON-LD, Backlinks, and Topic Clusters.
2. **AI Answer Engines** (ChatGPT Search, Perplexity, Google AI Overviews/SGE, Claude, Gemini) via **Generative Engine Optimization (GEO)**, Hybrid RAG Retrieval (`BM25 + Dense + Cross-Encoder`), Faithfulness Verification, and Ready-to-Paste Fix-Packs.

---

## 🚀 2. How to Start & Launch the Project

### Step A: Start the Web Interface (Required)
Open PowerShell in your project folder (`E:\The Bug Slayers`) and run:
```powershell
cd "E:\The Bug Slayers\frontend"
npm.cmd install
npm.cmd run dev
```
* Open the URL shown in your terminal (e.g., `http://127.0.0.1:5173` or `http://localhost:8501`) in Chrome or Edge.
* **Note:** Even without starting the Python backend, the Vite server includes a **Live HTML/DOM Scraper (`/__live_inspect`)** and **Mock-Data Mode (`F-04`)**, so all 21 screens and the MNZ Extension work out of the box!

### Step B: Start the Live Python FastAPI Backend (Optional — For Full API & MCP Mode)
If you want to switch the header toggle from **Mock Mode (`F-04`)** to **Live API Mode**, open a **second** PowerShell window:
```powershell
cd "E:\The Bug Slayers"
.\.venv\Scripts\python.exe -m backend.main
```
* This starts the local API server at `http://127.0.0.1:8000` (API docs at `http://127.0.0.1:8000/docs`).

---

## 🧭 3. Understanding the Top Bar & Sidebar Controls

### Top Header Controls
1. **Breadcrumb Bar (Top-Left):** Shows where you are (`Workspace ▸ Category ▸ Screen X of 21`) and displays your currently audited **Target URL**, **Topic**, and **★ Unified v2 Score**.
2. **Language & RTL Switcher (`EN | اردو (RTL) | Roman UR`):**
   * Click **`اردو (RTL)`** to flip the interface into Right-to-Left Urdu mode while keeping URLs and code Left-to-Right.
   * Click **`Roman UR [Exp]`** for Roman Urdu query normalization support.
3. **`MNZ Extension` Button:**
   * Click this button to open the **MNZ Live DOM Inspector Popup** right inside the web app.
   * Click any of the **5 Quick Website Presets** (`Wikipedia SEO`, `GitHub`, `Python Docs`, `Daraz.pk`, `Weak HTTP Blog`) or type any URL and click **`▶ Run Extension & Verify Page`**.
   * The button turns **Bright Green (`🟢 MNZ Verified`)**, displays real extracted HTML tags (`Title`, `H1/H2`, `JSON-LD`, `Images with Alt`, `Word Count`), and updates all 21 screens.
4. **`Mock Mode (F-04)` / `Live API Mode` Toggle:** Switches between instant frontend-computed audits and the Python FastAPI backend (`127.0.0.1:8000`).
5. **`🤖 Ask Copilot` Button:** Jumps straight to **Screen 20 (SEO Copilot)** to chat with the AI assistant about your audit.
6. **Guided 5-Step Workflow Bar:** Located right below the header—lets you jump across the 5 core stages of an audit in one click.

### Left Collapsible Sidebar (`«` / `»`)
* Click **`«`** at the top of the sidebar to collapse it into a compact icon bar (giving charts and tables more room), or **`»`** to expand it.
* Use **`🔍 Filter 21 screens...`** to search any screen by name or number.
* Click any of the **6 Accordion Headings** to expand or fold that group of screens.
* At the bottom of every page, use the **`← Previous Screen` / `Next Screen →`** buttons to walk through all 21 screens in order.

---

## 🛠️ 4. Step-by-Step Workflow: How to Audit & Fix Any Website

### Step 1: Enter Your Website & Competitor URLs (Screens 1, 2 & 13)
* **Screen 1 (`Input & Configuration`):**
  1. **Target URL to Audit:** Paste the webpage you want to rank (e.g., `https://yourwebsite.com/blog/ai-guide`).
  2. **Target Topic / Primary Search Query:** Type the main keyword/topic you want to rank #1 for (e.g., `"Enterprise AI SEO Optimization"`).
  3. **Competitor / Reference URLs:** Paste 1 to 3 URLs of top-ranking competitors on Google for that same topic.
  4. Click **`🚀 Launch Full SEO & GEO Audit`**.
* **Screen 2 (`Crawl Status & Trace`):**
  * Watch the 10-stage pipeline progress bar (`100%`) and inspect the execution time (`ms`) of each audit stage.
* **Screen 13 (`Site Health & Crawler View`):**
  * Check multi-page site crawl health (broken links, orphan pages, duplicate titles) and compare **What Googlebot Sees** vs. **What AI Crawlers (`GPTBot`, `ClaudeBot`, `PerplexityBot`) See**.

---

### Step 2: Diagnose Technical SEO & AI Retrieval (Screens 3, 4 & 6)
* **Screen 3 (`Technical SEO & GEO`):**
  * Review your **Technical SEO Score (`0–100`)** and individual `Pass / Warning / Fail` checks across Meta Tags, Canonical URLs, Heading Hierarchy (`H1–H6`), Image Alt Tags, HTTPS Security, and `robots.txt` AI Crawler permissions.
  * Inspect the **Ready-to-Paste `Schema.org JSON-LD` code** generated for your page.
* **Screen 4 (`GEO Retrieval Audit`):**
  * See your **GEO Retrieval Score** across $N=10$ stochastic query runs.
  * Inspect which chunks of your page are retrieved by **BM25 (Keyword)**, **BGE Dense (Semantic Vector)**, **Reciprocal Rank Fusion (RRF)**, and **Cross-Encoder Reranking**, plus the **SHAP Feature Importance** chart showing *why* chunks ranked high or low.
* **Screen 6 (`RAG Evidence Engine`):**
  * View the exact sentences from competitor pages that AI engines prefer to cite, highlighted character-by-character, alongside a **Suggested Section Outline** you should add to beat them.

---

### Step 3: Uncover Content Gaps, Backlinks & Competitor Strategy (Screens 5, 9, 10, 11 & 12)
* **Screen 5 (`Content Coverage Audit`):**
  * Breaks your topic into **10–25 intent-tagged sub-questions** (`Informational`, `Commercial`, `Transactional`).
  * Classifies every sub-question into:
    * **🟢 Covered:** Your page already answers this well.
    * **🔴 Type A Gap (Missing Subtopic):** Competitors answer this, but your page is missing it completely.
    * **🟡 Type C Gap (Structural Weakness):** You mention the topic, but it needs a clean 40–60 word BLUF answer capsule or HTML table.
    * **⭐ Gold Opportunity:** Neither you nor your competitors answer this well—publish this first to capture #1 AI citations!
* **Screen 9 (`Backlink Insights`):** Check internal link anchor text, PageRank flow, and high-authority external citation targets.
* **Screen 10 (`Content Strategy`):** View your Hub-and-Spoke Topic Cluster map and Cannibalization alerts.
* **Screen 11 (`Competitive Comparison`):** Side-by-side radar and matrix comparison of your page against all competitors.
* **Screen 12 (`Competitor Discovery`):** Automatically discovers new SERP and AI competitors for your topic and filters out non-competitor noise (e.g., dictionaries/forums).

---

### Step 4: Check AI Visibility, Brand Truth & Authenticity (Screens 14, 15 & 16)
* **Screen 14 (`AI Visibility Tracker`):**
  * Measures your **Share-of-Model (SoM %)** across **OpenAI, Perplexity, Google Gemini/SGE, and Claude** across a 50–120 prompt universe.
* **Screen 15 (`Brand Truth & Claims`):**
  * Detects **AI Hallucinations** about your brand (e.g., if an AI quotes the wrong pricing or features for your product) and generates a **Brand Fact-Sheet JSON-LD** to correct them.
* **Screen 16 (`Content Authenticity v2`):**
  * Evaluates whether your content looks like generic AI fluff (`AI-Likeness Band`, `Burstiness`, `Unique Information Gain`) and flags repetitive paragraphs to humanize.

---

### Step 5: Generate Fixes in the Lab & Export Your Report (Screens 17, 18, 20, 7, 8, 19 & 21)
* **Screen 17 (`Optimization Lab` — Your Auto-Fix Engine):**
  * **Counterfactual "What-If" Sandbox:** Toggle improvements (like adding a BLUF Answer Capsule, FAQ Schema, or Comparison Table) to see your predicted score jump *before* editing your site.
  * **Before / After Rewrite Diff:** View the exact rewritten HTML/Markdown paragraphs and copy/download your **Deployable Fix-Pack** (`JSON-LD` + `llms.txt` + `Meta Tags` + `Rewritten Sections`).
* **Screen 18 (`Experience & Images`):** Check Core Web Vitals (`LCP`, `INP`, `CLS`), mobile viewport sizing, and AI-generated `alt` text for every image.
* **Screen 20 (`SEO Copilot`):** Ask natural-language questions (e.g., *"What are the top 3 changes I should make today to beat Competitor A?"*) and get grounded answers with clickable citations.
* **Screen 7 (`Unified Report & Export`):**
  * View your executive **Unified Score v1 & v2**, **90% Conformal Prediction Interval**, and prioritized **30-60-90 Day Action Roadmap**, and export to **JSON / Markdown / HTML / PDF**.
* **Screens 8, 19 & 21 (`Methodology`, `Monitoring & GSC`, `Validation & Benchmarks`):**
  * Review the mathematical formulas (**Screen 8**), track Google Search Console traffic & EWMA ranking drift alerts (**Screen 19**), and inspect scientific ablation benchmarks & hardware profiling (**Screen 21**).

---

## 🧩 5. How to Load the Real Chrome Extension in Google Chrome
In addition to the built-in **`MNZ Extension`** button in the web app header, you can install the standalone browser extension in Chrome:
1. Open Chrome and navigate to `chrome://extensions/`
2. Enable **Developer mode** (toggle in the top-right corner).
3. Click **Load unpacked** (top-left button) and select the folder:
   `E:\The Bug Slayers\extension`
4. Pin **MNZ · The Bug Slayers** to your Chrome toolbar.
5. Visit **any website**, click the **MNZ icon** in Chrome, and click **`▶ Run Extension & Verify Page`**:
   * The toolbar badge turns **GREEN** with your live score.
   * It scans the live webpage's DOM (`<title>`, `<h1>`, `<h2>`, `JSON-LD`, `img alt`, word count).
   * It injects a floating **`🟢 Verified by MNZ · Bug Slayers v2.1`** badge onto the bottom-right corner of the live website!
