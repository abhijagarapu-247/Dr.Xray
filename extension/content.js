(() => {
  // Set to false to show a "Scan This Email" prompt card instead of scanning automatically
  const AUTO_SCAN = true;

  const HOST_ID = "dr-xray-shadow-host";
  let lastSignature = "";
  let currentEmail = null;
  let minimizedForSig = "";
  let activeScanId = 0;
  let scanTimer = null;
  let checkScheduled = false;

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function stopTimer() {
    if (scanTimer) {
      clearInterval(scanTimer);
      scanTimer = null;
    }
  }

  function ensureWidget() {
    let host = document.getElementById(HOST_ID);
    if (host) return host.shadowRoot;

    host = document.createElement("div");
    host.id = HOST_ID;
    host.style.cssText =
      "position:fixed;bottom:20px;right:20px;z-index:2147483647;font-family:-apple-system,BlinkMacSystemFont,'Inter',sans-serif;";
    document.body.appendChild(host);

    const shadow = host.attachShadow({ mode: "open" });
    shadow.innerHTML = `
      <style>
        @keyframes xr-spin {
          to { transform: rotate(360deg); }
        }
        @keyframes xr-indeterminate {
          0% { transform: translateX(-100%); }
          100% { transform: translateX(300%); }
        }
        @keyframes xr-pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.4; }
        }
        .card {
          width: 320px;
          background: #10141c;
          color: #f1f5f9;
          border: 1px solid rgba(255, 255, 255, 0.12);
          border-radius: 12px;
          box-shadow: 0 18px 40px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.05);
          overflow: hidden;
          font-size: 13px;
          line-height: 1.4;
        }
        .fab {
          display: none;
          align-items: center;
          gap: 8px;
          background: #10141c;
          color: #f1f5f9;
          border: 1px solid rgba(255, 255, 255, 0.16);
          border-radius: 999px;
          padding: 8px 14px 8px 10px;
          font-size: 12px;
          font-weight: 600;
          cursor: pointer;
          box-shadow: 0 12px 28px rgba(0, 0, 0, 0.5);
        }
        .fab:hover { background: #181f2c; border-color: rgba(255, 255, 255, 0.28); }
        .header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 10px 14px;
          border-bottom: 1px solid rgba(255, 255, 255, 0.08);
          background: #0b0e14;
        }
        .brand {
          display: flex;
          align-items: center;
          gap: 8px;
          font-weight: 600;
          font-size: 13px;
        }
        .xr-badge {
          width: 22px;
          height: 22px;
          border-radius: 6px;
          background: rgba(16, 185, 129, 0.12);
          border: 1px solid rgba(16, 185, 129, 0.3);
          color: #34d399;
          font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
          font-size: 10px;
          font-weight: 700;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        .live-dot {
          width: 7px;
          height: 7px;
          border-radius: 50%;
          background: #34d399;
          display: none;
          animation: xr-pulse 1.1s ease-in-out infinite;
        }
        .close-btn {
          background: transparent;
          border: none;
          color: #94a3b8;
          font-size: 16px;
          cursor: pointer;
          padding: 0 4px;
          line-height: 1;
        }
        .close-btn:hover { color: #ffffff; }
        .body { padding: 14px; }
        .scan-head {
          display: flex;
          align-items: center;
          gap: 10px;
          margin-bottom: 10px;
        }
        .spinner {
          width: 18px;
          height: 18px;
          border-radius: 50%;
          border: 2px solid rgba(52, 211, 153, 0.2);
          border-top-color: #34d399;
          animation: xr-spin 0.75s linear infinite;
          flex-shrink: 0;
        }
        .scan-title { font-weight: 600; color: #f8fafc; font-size: 13px; }
        .scan-meta {
          font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
          font-size: 11px;
          color: #94a3b8;
          word-break: break-all;
          margin-bottom: 10px;
        }
        .score-row {
          display: flex;
          align-items: baseline;
          justify-content: space-between;
          margin-bottom: 10px;
        }
        .score-num {
          font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
          font-size: 38px;
          font-weight: 700;
          letter-spacing: -0.04em;
          line-height: 1;
        }
        .pill {
          font-size: 11px;
          font-weight: 600;
          padding: 3px 9px;
          border-radius: 6px;
          border: 1px solid rgba(255, 255, 255, 0.12);
        }
        .pill-safe { background: rgba(16, 185, 129, 0.14); color: #34d399; border-color: rgba(16, 185, 129, 0.35); }
        .pill-warn { background: rgba(245, 158, 11, 0.14); color: #fbbf24; border-color: rgba(245, 158, 11, 0.35); }
        .pill-risk { background: rgba(239, 68, 68, 0.16); color: #f87171; border-color: rgba(239, 68, 68, 0.38); }
        .bar-track {
          width: 100%;
          height: 6px;
          background: rgba(255, 255, 255, 0.1);
          border-radius: 999px;
          overflow: hidden;
          margin-bottom: 12px;
          position: relative;
        }
        .bar-fill { height: 100%; border-radius: 999px; transition: width 300ms ease; }
        .bar-indeterminate {
          width: 35%;
          height: 100%;
          border-radius: 999px;
          background: linear-gradient(90deg, transparent, #34d399, transparent);
          animation: xr-indeterminate 1.1s ease-in-out infinite;
        }
        .stats {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 8px;
          margin-bottom: 10px;
        }
        .stat-box {
          background: #0b0e14;
          border: 1px solid rgba(255, 255, 255, 0.07);
          border-radius: 8px;
          padding: 8px 10px;
        }
        .stat-label {
          font-size: 10px;
          text-transform: uppercase;
          letter-spacing: 0.06em;
          color: #64748b;
          margin-bottom: 2px;
        }
        .stat-val {
          font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
          font-size: 13px;
          font-weight: 600;
        }
        .findings {
          background: #0b0e14;
          border: 1px solid rgba(255, 255, 255, 0.07);
          border-radius: 8px;
          padding: 8px 10px;
          margin-bottom: 10px;
          font-size: 11.5px;
          color: #cbd5e1;
          max-height: 92px;
          overflow-y: auto;
        }
        .finding-item { margin-bottom: 4px; }
        .finding-item:last-child { margin-bottom: 0; }
        .tag-red { color: #fca5a5; font-weight: 600; }
        .tag-amber { color: #fcd34d; font-weight: 600; }
        .note {
          font-size: 10.5px;
          color: #64748b;
          margin-bottom: 12px;
        }
        .actions { display: flex; gap: 8px; }
        .btn {
          flex: 1;
          padding: 8px 10px;
          border-radius: 8px;
          font-size: 12px;
          font-weight: 600;
          cursor: pointer;
          transition: background 150ms ease;
        }
        .btn-primary {
          background: #f8fafc;
          color: #080a0e;
          border: 1px solid #f8fafc;
        }
        .btn-primary:hover { background: #e2e8f0; }
        .btn-secondary {
          background: rgba(255, 255, 255, 0.05);
          color: #cbd5e1;
          border: 1px solid rgba(255, 255, 255, 0.12);
          flex: 0 0 auto;
        }
        .btn-secondary:hover { background: rgba(255, 255, 255, 0.1); color: #ffffff; }
        .muted { color: #94a3b8; font-size: 12px; }
      </style>

      <button class="fab" id="xrFab">
        <span class="xr-badge">XR</span>
        <span>Scan Email</span>
      </button>

      <div class="card" id="xrCard">
        <div class="header">
          <div class="brand">
            <span class="xr-badge">XR</span>
            <span>Dr.Xray</span>
            <span class="live-dot" id="xrLiveDot" title="Actively scanning"></span>
          </div>
          <button class="close-btn" id="xrClose" title="Minimize">&times;</button>
        </div>
        <div class="body" id="xrBody"></div>
      </div>
    `;

    shadow.getElementById("xrClose").addEventListener("click", () => {
      minimizedForSig = lastSignature;
      showMinimized();
    });

    shadow.getElementById("xrFab").addEventListener("click", () => {
      minimizedForSig = "";
      triggerScan(true);
    });

    return shadow;
  }

  function hideAll() {
    stopTimer();
    const host = document.getElementById(HOST_ID);
    if (host) host.style.display = "none";
  }

  function showCard(scanning = false) {
    const shadow = ensureWidget();
    const host = document.getElementById(HOST_ID);
    host.style.display = "block";
    shadow.getElementById("xrCard").style.display = "block";
    shadow.getElementById("xrFab").style.display = "none";
    shadow.getElementById("xrLiveDot").style.display = scanning ? "inline-block" : "none";
  }

  function showMinimized() {
    stopTimer();
    const shadow = ensureWidget();
    const host = document.getElementById(HOST_ID);
    host.style.display = "block";
    shadow.getElementById("xrCard").style.display = "none";
    shadow.getElementById("xrFab").style.display = "inline-flex";
  }

  function extractOpenGmailEmail() {
    const bodies = Array.from(document.querySelectorAll(".a3s.aiL")).filter(
      (el) => el.offsetParent !== null && (el.innerText || "").trim().length > 0
    );
    if (bodies.length === 0) return null;

    const bodyEl = bodies[bodies.length - 1];
    const bodyText = bodyEl.innerText.trim();
    const subjectEl = document.querySelector("h2.hP");
    const subject = subjectEl ? subjectEl.innerText.trim() : "(No Subject)";

    const msgContainer = bodyEl.closest(".adn, .gs, .h7") || document;
    const senderEl =
      msgContainer.querySelector("span[email]") || document.querySelector(".gD[email]");
    const senderEmail = senderEl ? senderEl.getAttribute("email") : "unknown@unknown";

    const hrefs = Array.from(bodyEl.querySelectorAll("a[href]"))
      .map((a) => a.href)
      .filter((h) => /^https?:\/\//i.test(h) && !h.startsWith("https://mail.google.com"));
    const uniqueHrefs = [...new Set(hrefs)];
    const extraLinks = uniqueHrefs.filter((u) => !bodyText.includes(u)).slice(0, 8);

    let raw = `From: ${senderEmail}\nSubject: ${subject}\n\n${bodyText}`;
    if (extraLinks.length > 0) {
      raw += `\n\n--- Hidden / Anchor URLs ---\n${extraLinks.join("\n")}`;
    }

    const sig = `${senderEmail}|${subject}|${bodyText.slice(0, 120)}`;
    return { sig, raw, senderEmail, subject, linkCount: uniqueHrefs.length };
  }

  function renderPrompt(info) {
    stopTimer();
    showCard(false);
    const shadow = ensureWidget();
    shadow.getElementById("xrBody").innerHTML = `
      <div class="scan-title" style="margin-bottom:4px;">Ready to inspect email</div>
      <div class="scan-meta">${esc(info.senderEmail)} · ${info.linkCount} link${info.linkCount === 1 ? "" : "s"}</div>
      <div class="actions">
        <button class="btn btn-primary" id="xrStartScan">Scan This Email</button>
      </div>
    `;
    shadow.getElementById("xrStartScan").addEventListener("click", () => executeScan(info));
  }

  function renderScanning(info) {
    stopTimer();
    showCard(true);
    const shadow = ensureWidget();
    const startedAt = Date.now();
    shadow.getElementById("xrBody").innerHTML = `
      <div class="scan-head">
        <div class="spinner"></div>
        <div>
          <div class="scan-title">Actively scanning email...</div>
          <div style="font-size:11px;color:#94a3b8;">Checking links, domains &amp; social tactics</div>
        </div>
      </div>
      <div class="scan-meta">
        ${esc(info.senderEmail)}<br>
        <span style="color:#64748b;">Detected ${info.linkCount} link${info.linkCount === 1 ? "" : "s"} · <span id="xrElapsed">0.0s</span></span>
      </div>
      <div class="bar-track"><div class="bar-indeterminate"></div></div>
    `;
    scanTimer = setInterval(() => {
      const el = shadow.getElementById("xrElapsed");
      if (el) el.textContent = `${((Date.now() - startedAt) / 1000).toFixed(1)}s`;
    }, 100);
  }

  function renderError(errMsg) {
    stopTimer();
    showCard(false);
    const shadow = ensureWidget();
    shadow.getElementById("xrBody").innerHTML = `
      <div style="color:#f87171;font-weight:600;margin-bottom:6px;">Local Engine Unreachable</div>
      <div class="muted" style="margin-bottom:10px;">Make sure Dr.Xray is running on <code>127.0.0.1:8000</code>.<br>(${esc(errMsg)})</div>
      <div class="actions">
        <button class="btn btn-secondary" id="xrRescan">Retry</button>
      </div>
    `;
    shadow.getElementById("xrRescan").addEventListener("click", () => triggerScan(true));
  }

  function renderResult(data) {
    stopTimer();
    showCard(false);
    const shadow = ensureWidget();
    const score = Number(data.trust_score ?? 0);
    const verdict = data.verdict || "Unknown";

    let pillClass = "pill-safe";
    let barColor = "#10b981";
    if (score < 50) {
      pillClass = "pill-risk";
      barColor = "#ef4444";
    } else if (score < 80) {
      pillClass = "pill-warn";
      barColor = "#f59e0b";
    }

    const urls = data.url_analyses || [];
    const riskyUrls = urls.filter((u) => u.risk_level === "high" || u.typosquat_match);
    const flags = data.psychological_flags || [];

    const items = [];
    riskyUrls.slice(0, 2).forEach((u) => {
      const detail = u.typosquat_match
        ? `Mimics ${u.typosquat_match}`
        : `Domain age: ${u.domain_age_days ?? "?"}d`;
      items.push(
        `<div class="finding-item"><span class="tag-red">URL:</span> ${esc(u.final_domain || u.original_url)} (${esc(detail)})</div>`
      );
    });
    flags.slice(0, 2).forEach((f) => {
      items.push(
        `<div class="finding-item"><span class="tag-amber">${esc(f.tactic || "Flag")}:</span> "${esc((f.quote || "").slice(0, 55))}"</div>`
      );
    });

    const findingsHtml = items.length
      ? `<div class="findings">${items.join("")}</div>`
      : `<div class="findings" style="color:#94a3b8;">No high-risk URLs or manipulation tactics detected in email body.</div>`;

    shadow.getElementById("xrBody").innerHTML = `
      <div class="score-row">
        <div class="score-num">${esc(score)}</div>
        <span class="pill ${pillClass}">${esc(verdict)}</span>
      </div>
      <div class="bar-track">
        <div class="bar-fill" style="width:${Math.max(4, Math.min(100, score))}%;background:${barColor};"></div>
      </div>
      <div class="stats">
        <div class="stat-box">
          <div class="stat-label">URLs Scanned</div>
          <div class="stat-val">${urls.length} <span style="color:${riskyUrls.length ? "#f87171" : "#64748b"};font-weight:500;">(${riskyUrls.length} risky)</span></div>
        </div>
        <div class="stat-box">
          <div class="stat-label">Social Flags</div>
          <div class="stat-val" style="color:${flags.length ? "#fbbf24" : "#34d399"};">${flags.length}</div>
        </div>
      </div>
      ${findingsHtml}
      <div class="note">Header auth (SPF/DKIM) is hidden in Gmail DOM — use Deep Scan for full inspection.</div>
      <div class="actions">
        <button class="btn btn-secondary" id="xrRescan">Rescan</button>
        <button class="btn btn-primary" id="xrDeepScan">Deep Scan in Dr.Xray &nearr;</button>
      </div>
    `;

    shadow.getElementById("xrRescan").addEventListener("click", () => triggerScan(true));
    shadow.getElementById("xrDeepScan").addEventListener("click", () => {
      if (currentEmail) {
        chrome.runtime.sendMessage({ type: "DEEP_SCAN", raw_email: currentEmail.raw });
      }
    });
  }

  function executeScan(info) {
    const scanId = ++activeScanId;
    currentEmail = info;
    renderScanning(info);

    chrome.runtime.sendMessage(
      { type: "SCAN_EMAIL", raw_email: info.raw },
      (resp) => {
        if (scanId !== activeScanId) return;
        if (chrome.runtime.lastError) {
          renderError(chrome.runtime.lastError.message);
          return;
        }
        if (!resp || !resp.ok) {
          renderError(resp ? resp.error : "No response");
          return;
        }
        renderResult(resp.data);
      }
    );
  }

  function triggerScan(force = false) {
    const extracted = extractOpenGmailEmail();
    if (!extracted) {
      lastSignature = "";
      currentEmail = null;
      hideAll();
      return;
    }

    if (!force && extracted.sig === lastSignature) return;
    if (!force && extracted.sig === minimizedForSig) {
      showMinimized();
      return;
    }

    lastSignature = extracted.sig;
    currentEmail = extracted;

    if (!force && !AUTO_SCAN) {
      renderPrompt(extracted);
      return;
    }

    executeScan(extracted);
  }

  // Throttle (not debounce) so background Gmail mutations can't starve the pop-up
  function scheduleCheck() {
    if (checkScheduled) return;
    checkScheduled = true;
    setTimeout(() => {
      checkScheduled = false;
      triggerScan(false);
    }, 150);
  }

  const observer = new MutationObserver((mutations) => {
    const host = document.getElementById(HOST_ID);
    if (host && mutations.every((m) => host.contains(m.target))) return;
    scheduleCheck();
  });

  observer.observe(document.body, { childList: true, subtree: true });
  window.addEventListener("hashchange", scheduleCheck);
  scheduleCheck();
})();
