import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ThemeProvider } from "./lib/theme";
import { LangProvider } from "./lib/i18n";
import { FarmProvider } from "./lib/farm";
import App from "./App";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ThemeProvider>
      <LangProvider>
        <FarmProvider>
          <BrowserRouter>
            <App />
          </BrowserRouter>
        </FarmProvider>
      </LangProvider>
    </ThemeProvider>
  </React.StrictMode>,
);
