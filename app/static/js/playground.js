(function () {
  const T = {
    hello: { html: "<h1>Hello, CodeClimb!</h1>\n<p>Edit me and watch the result.</p>", css: "body { font-family: sans-serif; padding: 1rem; }\nh1 { color: #3B82F6; }", js: "console.log('ready');" },
    flex: { html: '<div class="row">\n  <div class="card">One</div>\n  <div class="card">Two</div>\n  <div class="card">Three</div>\n</div>', css: ".row { display: flex; gap: 12px; padding: 1rem; }\n.card { flex: 1; padding: 24px; border-radius: 12px; background: #EAF2FF; text-align: center; font-family: sans-serif; }", js: "" },
    counter: { html: '<button id="b">Clicked 0 times</button>', css: "button { font-size: 1.1rem; padding: .6rem 1.2rem; border-radius: 10px; border: 0; background: #3B82F6; color: #fff; }", js: "let n = 0;\ndocument.getElementById('b').addEventListener('click', () => {\n  n++;\n  document.getElementById('b').textContent = 'Clicked ' + n + ' times';\n});" }
  };
  const box = { html: document.getElementById("pg-html"), css: document.getElementById("pg-css"), js: document.getElementById("pg-js") };
  const frame = document.getElementById("pg-frame");
  const KEY = "cc-playground";
  function render() {
    // sandbox="allow-scripts" without allow-same-origin: user code cannot touch this site, its cookies or storage
    frame.srcdoc = "<!doctype html><html><head><meta charset='utf-8'><style>" + box.css.value + "</style></head><body>" + box.html.value + "<script>" + box.js.value + "<\/script></body></html>";
    try { localStorage.setItem(KEY, JSON.stringify({ html: box.html.value, css: box.css.value, js: box.js.value })); } catch (e) {}
  }
  function load(t) { box.html.value = t.html; box.css.value = t.css; box.js.value = t.js; render(); }
  let saved = null; try { saved = JSON.parse(localStorage.getItem(KEY)); } catch (e) {}
  load(saved && typeof saved.html === "string" ? saved : T.hello);
  let timer; Object.values(box).forEach(b => b.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(render, 300); }));
  document.getElementById("pg-load").onclick = () => load(T[document.getElementById("tpl").value]);
})();
