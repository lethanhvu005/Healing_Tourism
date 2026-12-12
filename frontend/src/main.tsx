import React from "react";
import ReactDOM from "react-dom/client";
import "./styles/fonts.css";
import "./styles/global.css";
import "./styles/app.css";
import "./features/home/styles/home.css";
import "./features/home/styles/hero-carousel.css";
import "./features/home/styles/motion.css";
import App from "./app/App";
import AppProviders from "./app/AppProviders";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <AppProviders><App /></AppProviders>
  </React.StrictMode>,
);
