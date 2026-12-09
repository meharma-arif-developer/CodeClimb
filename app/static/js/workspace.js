(function () {
  const cfg = JSON.parse(document.getElementById("cfg").textContent);
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const key = "cc-draft-" + cfg.id;
  const out = document.getElementById("results");
  const buttons = ["btn-run", "btn-submit", "btn-reset"].map(id => document.getElementById(id));
  // All server text is inserted with textContent (never innerHTML) to prevent XSS.
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

  if (typeof window.require === "undefined") {  // Monaco CDN unreachable: use a plain textarea so the workspace still works
    window.monaco = { editor: { setTheme() {}, create(host, opts) {
      const ta = document.createElement("textarea");
      ta.className = "form-control font-monospace h-100"; ta.spellcheck = false; ta.value = opts.value; ta.style.resize = "none";
      ta.onkeydown = e => { if (e.key === "Tab") { e.preventDefault(); ta.setRangeText("    ", ta.selectionStart, ta.selectionEnd, "end"); ta.dispatchEvent(new Event("input")); } };
      host.append(ta);
      return { getValue: () => ta.value, setValue: v => { ta.value = v; ta.dispatchEvent(new Event("input")); },
               onDidChangeModelContent: cb => ta.addEventListener("input", cb), getDomNode: () => ta };
    } } };
    window.require = (deps, cb) => cb(); window.require.config = () => {};
  }

  async function loadHistory() {
    const box = document.getElementById("history");
    try {
      const rows = await (await fetch("/api/submissions?challenge_id=" + cfg.id)).json();
      box.replaceChildren();
      if (!rows.length) { box.textContent = "No submissions yet."; return; }
      rows.forEach(r => box.append(el("div", "", `${new Date(r.created_at + "Z").toLocaleString()} · ${r.status} · ${r.passed}/${r.total}`)));
    } catch (e) { box.textContent = "Could not load history."; }
  }
  loadHistory();

  document.getElementById("btn-hint").onclick = async function () {
    const box = document.getElementById("hints");
    try {
      const resp = await fetch("/api/hints/" + cfg.id + "/next", { method: "POST", headers: { "X-CSRFToken": csrf } });
      const d = await resp.json().catch(() => ({}));
      if (!resp.ok) { box.append(el("div", "small text-secondary", d.error || "Could not load hint.")); return; }
      const card = el("div", "alert alert-info py-2 mb-2");
      const pre = el("pre", "mb-0 mt-1", d.content); pre.style.whiteSpace = "pre-wrap";
      card.append(el("strong", "", d.label), pre); box.append(card);
      if (!d.has_more) this.disabled = true;
    } catch (e) { box.append(el("div", "small text-secondary", "Network error.")); }
  };

  require.config({ paths: { vs: "https://cdn.jsdelivr.net/npm/monaco-editor@0.45.0/min/vs" } });
  require(["vs/editor/editor.main"], function () {
    let saved = null; try { saved = localStorage.getItem(key); } catch (e) {}
    const editor = monaco.editor.create(document.getElementById("editor"), {
      value: saved || cfg.starter, language: "cpp", theme: "vs-dark", automaticLayout: true,
      minimap: { enabled: false }, fontSize: 14, lineNumbers: "on" });
    const themeBox = document.getElementById("theme");
    try { const t = localStorage.getItem("cc-theme"); if (t) { themeBox.value = t; monaco.editor.setTheme(t); } } catch (e) {}
    themeBox.onchange = () => { monaco.editor.setTheme(themeBox.value); try { localStorage.setItem("cc-theme", themeBox.value); } catch (e) {} };
    // Draft is kept in the browser so code is never lost if execution fails.
    editor.onDidChangeModelContent(() => { try { localStorage.setItem(key, editor.getValue()); } catch (e) {} });
    // Optional learning aid only: easy to bypass, not a security control.
    if (cfg.noPaste) editor.getDomNode().addEventListener("paste", e => { e.preventDefault(); e.stopPropagation(); }, true);

    function render(r) {
      out.replaceChildren();
      const ok = r.status === "Accepted";
      out.append(el("span", "badge " + (ok ? "text-bg-success" : "text-bg-danger"), r.status));
      out.append(el("span", "ms-2", `${r.passed}/${r.total} tests passed · ${r.time_ms} ms · ${r.memory_kb} KB`));
      if (r.points_awarded) out.append(el("div", "text-success mt-1", `+${r.points_awarded} points!`));
      if (r.new_achievements && r.new_achievements.length) out.append(el("div", "text-primary mt-1", "Achievement unlocked: " + r.new_achievements.join(", ")));
      if (r.message) out.append(el("pre", "bg-light p-2 rounded mt-2", r.message));
      (r.tests || []).forEach(t => {
        const row = el("div", "mt-2");
        row.append(el("strong", t.passed ? "text-success" : "text-danger", `Test ${t.n}${t.hidden ? " (hidden)" : ""}: ${t.passed ? "Passed" : "Failed"}`));
        if (!t.hidden && !t.passed && t.expected !== undefined) row.append(el("pre", "bg-light p-2 rounded mb-0", `Expected: ${t.expected}\nGot: ${t.actual}`));
        out.append(row);
      });
    }

    async function send(url, label) {
      buttons.forEach(b => b.disabled = true);
      out.textContent = label;
      try {
        const resp = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
          body: JSON.stringify({ challenge_id: cfg.id, source_code: editor.getValue() }) });
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) out.textContent = data.error || (resp.status === 429 ? "Too many requests. Please wait a moment." : "Request failed.");
        else { render(data); if (url === "/api/submit") loadHistory(); }
      } catch (e) { out.textContent = "Network error. Your code is safe in the editor; try again."; }
      buttons.forEach(b => b.disabled = false);
    }
    document.getElementById("btn-run").onclick = () => send("/api/run", "Running sample tests...");
    document.getElementById("btn-submit").onclick = () => send("/api/submit", "Evaluating all tests...");
    document.getElementById("btn-reset").onclick = () => { if (confirm("Reset to the starter code?")) editor.setValue(cfg.starter); };
  });
})();
