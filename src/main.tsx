import { APP_HTML_B64, decode } from './appData';
import { bootApp } from './appRuntime';

  // src/main.tsx
  function showError(msg) {
    let el = document.getElementById("boot-error");
    if (!el) {
      el = document.createElement("pre");
      el.id = "boot-error";
      el.style.cssText = "padding:16px;font:12px/1.5 monospace;white-space:pre-wrap;color:#6d2f27;background:#fbf8f1";
      document.body.appendChild(el);
    }
    el.textContent += msg + "\n";
  }
  window.__wtlErr = showError;
  window.addEventListener("error", (e) => {
    showError("error: " + e.message + " @ " + (e.filename || "") + ":" + e.lineno + ":" + e.colno);
  });
  window.addEventListener("unhandledrejection", (e) => {
    showError("rejection: " + String(e && e.reason && e.reason.stack || e && e.reason || ""));
  });
  var root = document.getElementById("root") ?? document.body;
  var _m0 = performance.now();
  root.innerHTML = decode(APP_HTML_B64);
  window.__wtlInject = Math.round(performance.now() - _m0);
  try {
    bootApp();
  } catch (err) {
    showError(String(err?.stack || err));
    throw err;
  }
