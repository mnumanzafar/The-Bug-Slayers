import React from "react";
import ReactDOM from "react-dom/client";
import { initTheme } from "./utils/theme.js";
import App from "./App.jsx";

/* Design-system layers: tokens → base (all pages & shell use CSS Modules + tokens) */
import "./styles/tokens.css";
import "./styles/base.css";

/* Set light/dark theme before first paint */
initTheme();

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

