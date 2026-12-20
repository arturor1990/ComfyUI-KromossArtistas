// Node "🎨 Kromoss Artists (covers)": shows the cover of every artist in the list (like LoRA Manager)
// and receives artists sent from the /artistas page ("➜ Send to workflow").
import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import { t } from "./i18n.js";

const TYPE = "KromossArtistasLista";
export const lastRandom = new Map(); // id del nodo -> [artistas que salieron en la ultima ejecucion]
window.__kromossLastRandom = lastRandom;
const openExplorer = (name) => window.open("/artistas" + (name ? "?a=" + encodeURIComponent(name) : ""), "_blank");

function toast(detail, severity = "info") {
    const tb = app.extensionManager?.toast;
    if (tb?.add) tb.add({ severity, summary: t("title"), detail, life: 3500 });
    else console.log("[Kromoss Artists]", detail);
}

// "@a:1.2, ~@b" <-> [{name, w, on}]   ("~" delante = desactivado, como el check de LoRA Manager)
function parse(text) {
    return String(text || "").split(/[,\n]/).map((p) => p.trim()).filter(Boolean).map((p) => {
        let on = true;
        if (p.startsWith("~")) { on = false; p = p.slice(1).trim(); }
        if (p.startsWith("(") && p.endsWith(")")) p = p.slice(1, -1).trim(); // (@x:1.1), sin tocar "nombre (serie)"
        const m = p.match(/^(.*?)\s*:\s*([0-9]*\.?[0-9]+)$/);
        const name = (m ? m[1] : p).trim().replace(/^@/, "");
        return { name, w: m ? Number(m[2]) : 1, on };
    });
}
function join(items) {
    return items.map((i) => (i.on ? "" : "~") + `@${i.name}` + (Math.abs(i.w - 1) < 1e-6 ? "" : `:${+i.w.toFixed(2)}`)).join(", ");
}

const cache = new Map(); // texto en minusculas -> {name, slug, t}
// nombres MOSS-TARD (para no marcarlos en rojo cuando la lista del nodo es MOSS-TARD o Ambas)
let MT = null;
async function mtNames() {
    if (MT) return MT;
    try { const r = await api.fetchApi("/artistas_moss/lista?formato=2"); const d = await r.json();
        MT = new Set((d["MOSS-TARD"] || []).map((n) => n.toLowerCase().replace(/_/g, " ").trim())); }
    catch { MT = new Set(); }
    return MT;
}
async function lookup(names) {
    // lo que se pregunto hace mas de 15 s se vuelve a pedir (portadas nuevas hechas desde la web)
    const viejo = Date.now() - 15000;
    const pend = names.filter((n) => { const c = cache.get(n.toLowerCase()); return !c || (c.at || 0) < viejo; });
    if (pend.length) {
        try {
            const r = await api.fetchApi("/artistas/api/lookup", {
                method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texts: pend }),
            });
            const d = await r.json();
            for (const it of d.items || []) cache.set(String(it.raw).toLowerCase(), { ...it, at: Date.now() });
        } catch (e) { console.warn("[Artistas Kromoss] lookup", e); }
    }
    return names.map((n) => cache.get(n.toLowerCase()) || { raw: n, name: null });
}

const CSS = `
.kart-wrap { display:flex; flex-direction:column; height:100%; box-sizing:border-box; padding:4px; gap:4px; font:12px sans-serif; color:#ddd; }
.kart-head { display:flex; align-items:center; gap:6px; padding:2px 4px; color:#aaa; }
.kart-head input { accent-color:#4a8bd6; }
.kart-list { display:flex; flex-direction:column; gap:3px; overflow:auto; flex:1; }
.kart-row { display:flex; align-items:center; gap:6px; background:#26282e; border:1px solid #34373f; border-radius:6px; padding:3px 6px; }
.kart-row.off { opacity:.45; }
.kart-row.bad { border-color:#a33; }
.kart-row input[type=checkbox] { accent-color:#4a8bd6; margin:0; }
.kart-row .im { width:28px; height:38px; border-radius:3px; background:#3a3d46 center/cover no-repeat; flex:none; display:flex; align-items:center; justify-content:center; color:#777; font-size:13px; cursor:zoom-in; }
.kart-row .nm { flex:1; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kart-row .st { display:flex; align-items:center; gap:2px; flex:none; }
.kart-row .st button { background:none; border:none; color:#aaa; cursor:pointer; padding:0 3px; font-size:13px; }
.kart-row .st button:hover { color:#fff; }
.kart-row .st span { width:34px; text-align:center; background:#1c1d22; border-radius:4px; padding:1px 0; }
.kart-row .x { background:none; border:none; color:#888; cursor:pointer; padding:0 2px; }
.kart-row .x:hover { color:#e55; }
.kart-empty { color:#888; padding:6px; }
.kart-head .sp { flex:1; }
.kart-head button, .kart-row .go { background:#33363f; border:1px solid #444; color:#ddd; border-radius:4px; cursor:pointer; padding:1px 6px; font-size:11px; }
.kart-row .go { background:none; border:none; color:#888; padding:0 2px; }
.kart-row .go:hover { color:#7fb6ff; }
.kart-rand { background:#22304a; border:1px solid #3f5f8a; border-radius:6px; padding:5px; color:#cfe3ff; display:flex; flex-direction:column; gap:4px; }
.kart-rand button { background:#33363f; border:1px solid #444; color:#ddd; border-radius:4px; cursor:pointer; padding:1px 6px; font-size:11px; }
.kart-rand .kart-row .go { background:none; border:none; }
.kart-list.dim { opacity:.35; }
.kpick { position:fixed; z-index:99998; background:#1e2027; border:1px solid #4a4f5c; border-radius:8px; box-shadow:0 10px 40px #000c;
  padding:6px; display:flex; flex-direction:column; gap:6px; font:12px sans-serif; color:#ddd; }
.kpick-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(92px, 1fr)); gap:6px; overflow-y:auto; overscroll-behavior:contain; }
.kpick-it { background:#2a2d36; border:2px solid transparent; border-radius:6px; overflow:hidden; cursor:pointer; display:flex; flex-direction:column; }
.kpick-it.sel { border-color:#4a8cff; }
.kpick-it:hover { border-color:#6a7385; }
.kpick-it .th { width:100%; aspect-ratio:3/4; background:#3a3d46 center/cover no-repeat; display:flex; align-items:center; justify-content:center; font-size:22px; color:#8a90a0; }
.kpick-it .nm { padding:3px 4px 1px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-size:11px; }
.kpick-it .nm b { color:#ffd479; font-weight:600; }
.kpick-it .ct { padding:0 4px 3px; font-size:10px; color:#8a90a0; }
.kpick-foot { color:#8a90a0; font-size:11px; display:flex; justify-content:space-between; }
.kart-prev { position:fixed; z-index:99999; pointer-events:none; border:1px solid #555; border-radius:6px; box-shadow:0 8px 30px #000a; background:#111; }
.kart-prev img { display:block; width:220px; border-radius:6px; }
`;
function addCss() {
    if (document.getElementById("kart-css")) return;
    const st = document.createElement("style"); st.id = "kart-css"; st.textContent = CSS; document.head.appendChild(st);
}

let prevEl = null;
function showPrev(url, ev) {
    if (!url) return;
    if (!prevEl) { prevEl = document.createElement("div"); prevEl.className = "kart-prev"; prevEl.innerHTML = "<img>"; document.body.appendChild(prevEl); }
    prevEl.firstChild.src = url; prevEl.style.display = "block";
    const x = Math.min(ev.clientX + 16, innerWidth - 240), y = Math.min(ev.clientY - 40, innerHeight - 340);
    prevEl.style.left = x + "px"; prevEl.style.top = Math.max(8, y) + "px";
}
function hidePrev() { if (prevEl) prevEl.style.display = "none"; }

// ---------- buscador con miniaturas para el cuadro "artistas" del nodo ----------
let KR = null, KRat = 0; // [{n, k, c, s, t}] y cuando se pidio
let escribiendoPicker = false;
async function kromossList() {
    if (KR && Date.now() - KRat < 15000) return KR;
    KRat = Date.now();
    try {
        const r = await api.fetchApi("/artistas/api/artists"); const d = await r.json();
        KR = (d.artists || []).map(([n, c, s, t]) => ({ n, k: normName(n), c, s, t }));
    } catch { KR = KR || []; }
    return KR;
}
let MTL = null; // nombres MOSS-TARD para buscar (sin portada)
async function mossTardList() {
    if (MTL) return MTL;
    try { const r = await api.fetchApi("/artistas_moss/lista?formato=2"); const d = await r.json();
        MTL = (d["MOSS-TARD"] || []).map((n, i) => ({ n, k: normName(n), c: null, s: null, t: 0, mt: true, i })); }
    catch { MTL = []; }
    return MTL;
}
const normName = (x) => String(x).toLowerCase().replace(/[_\s]+/g, " ").trim();
// sin espacios ni signos: "fisch" encuentra "tom fischbach", "tomfisch" tambien
const squash = (x) => normName(x).replace(/[^a-z0-9\u00c0-\uffff]/g, "");
function rank(items, q) {
    const k = normName(q), z = squash(q);
    if (!k) return items.slice();
    const out = [];
    for (const a of items) {
        let sc = -1;
        if (a.k === k) sc = 0;
        else if (a.k.startsWith(k)) sc = 1;
        else if ((" " + a.k).includes(" " + k) || a.k.includes("(" + k)) sc = 2;   // empieza una palabra
        else if (a.k.includes(k)) sc = 3;                                          // en medio de una palabra
        else if (z && squash(a.n).includes(z)) sc = 4;                              // ignorando espacios/signos
        if (sc >= 0) out.push([sc, a]);
    }
    out.sort((x, y) => x[0] - y[0] || (y[1].c ?? -1) - (x[1].c ?? -1) || x[1].k.localeCompare(y[1].k));
    return out.map((x) => x[1]);
}
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
function hl(name, q) {
    const k = normName(q); const n = String(name);
    const i = k ? n.toLowerCase().replace(/_/g, " ").indexOf(k) : -1;
    return i < 0 ? esc(n) : esc(n.slice(0, i)) + "<b>" + esc(n.slice(i, i + k.length)) + "</b>" + esc(n.slice(i + k.length));
}

// El cuadro que se ve puede ser el textarea clasico (tw.element) o la copia que dibuja la interfaz nueva (Vue):
// se detecta por delegacion en el documento y se engancha a cualquiera de los dos.
function pickerTarget(ta) {
    if (!(ta instanceof HTMLTextAreaElement)) return null;
    const host = ta.closest?.('[data-node-type="KromossArtistasLista"][data-node-id]');
    let node = null, tw = null;
    if (host) {
        if (!ta.closest('[data-widget-name="artistas"]')) return null;
        node = app.graph?.getNodeById?.(Number(host.dataset.nodeId)) || app.graph?.getNodeById?.(host.dataset.nodeId);
    } else {
        for (const n of allNodes(app.graph)) {
            const w = n.widgets?.find((x) => x.name === "artistas");
            if ((n.comfyClass || n.type) === TYPE && w && (w.element === ta || w.inputEl === ta)) { node = n; break; }
        }
    }
    tw = node?.widgets?.find((x) => x.name === "artistas");
    return node && tw && node.__kartSetText ? { node, tw } : null;
}
function pickerOn(ta) {
    if (ta.__kpick) return ta.__kpick;
    const t = pickerTarget(ta); if (!t) return null;
    ta.__kpick = attachPicker(t.node, t.tw, ta, (v) => t.node.__kartSetText(v));
    return ta.__kpick;
}

function attachPicker(node, tw, ta, setText) {
    ta.dataset.kartPicker = "1";
    let box = null, items = [], sel = 0, shown = 0, tok = null;
    const PAGE = 60;
    const cerrar = () => { if (box) { box.remove(); box = null; } tok = null; hidePrev(); };
    // la palabra que se esta escribiendo: desde la ultima coma/salto hasta el cursor
    function token() {
        const c = ta.selectionStart; if (c !== ta.selectionEnd) return null;
        const v = ta.value; let a = c; while (a > 0 && !/[,\n]/.test(v[a - 1])) a--;
        let b = c; while (b < v.length && !/[,\n]/.test(v[b])) b++;
        const raw = v.slice(a, b);
        const q = v.slice(a, c).replace(/^\s*~?\s*\(?\s*@?/, "").replace(/:\s*[0-9.]*\)?\s*$/, "");
        return { a, b, raw, q };
    }
    function pintar(append) {
        const grid = box.querySelector(".kpick-grid");
        if (!append) { grid.innerHTML = ""; shown = 0; }
        const frag = document.createDocumentFragment();
        for (let i = shown; i < Math.min(items.length, shown + PAGE); i++) {
            const a = items[i];
            const it = document.createElement("div"); it.className = "kpick-it" + (i === sel ? " sel" : ""); it.dataset.i = i;
            const th = document.createElement("div"); th.className = "th";
            if (a.s && a.t) {
                const u = `/artistas/thumb/${a.s}?t=${a.t}`; th.style.backgroundImage = `url(${u})`;
                th.onmouseenter = (e) => showPrev(u, e); th.onmousemove = (e) => showPrev(u, e); th.onmouseleave = hidePrev;
            } else th.textContent = a.mt ? "MT" : (a.n[0] || "?").toUpperCase();
            const nm = document.createElement("div"); nm.className = "nm"; nm.innerHTML = hl(a.n, tok?.q || ""); nm.title = a.n;
            const ct = document.createElement("div"); ct.className = "ct"; ct.textContent = a.mt ? "MOSS-TARD" : t("pk_imgs", { c: a.c }) + (a.t ? "" : t("pk_nocover"));
            it.append(th, nm, ct);
            it.onmousedown = (e) => { e.preventDefault(); e.stopPropagation(); sel = i; elegir(); };
            frag.appendChild(it);
        }
        shown = Math.min(items.length, shown + PAGE);
        grid.appendChild(frag);
        box.querySelector(".kpick-foot span").textContent = t("pk_found", { n: items.length.toLocaleString() });
    }
    function ubicar() {
        if (!box) return;
        const r = ta.getBoundingClientRect();
        const w = Math.max(360, Math.min(560, r.width));
        const debajo = window.innerHeight - r.bottom - 12, arriba = r.top - 12;
        const h = Math.min(420, Math.max(debajo, arriba));
        box.style.width = w + "px"; box.style.left = Math.max(6, Math.min(r.left, window.innerWidth - w - 6)) + "px";
        box.querySelector(".kpick-grid").style.maxHeight = (h - 34) + "px";
        if (debajo >= 220 || debajo >= arriba) { box.style.top = (r.bottom + 4) + "px"; box.style.bottom = ""; }
        else { box.style.top = ""; box.style.bottom = (window.innerHeight - r.top + 4) + "px"; }
    }
    function marcar() {
        box?.querySelectorAll(".kpick-it").forEach((el) => el.classList.toggle("sel", Number(el.dataset.i) === sel));
        const el = box?.querySelector(`.kpick-it[data-i="${sel}"]`); el?.scrollIntoView({ block: "nearest" });
    }
    async function buscar() {
        const tk = token();
        if (!tk || (!tk.q.trim() && !/@\s*$/.test(ta.value.slice(tk.a, ta.selectionStart)))) return cerrar();
        const modo = node.widgets?.find((w) => w.name === "lista")?.value || "Kromoss";
        let base = modo === "MOSS-TARD" ? [] : await kromossList();
        if (modo !== "Kromoss") {
            const vistos = new Set(base.map((a) => a.k));
            base = base.concat((await mossTardList()).filter((a) => !vistos.has(a.k)));
        }
        if (document.activeElement !== ta) return cerrar();
        tok = tk; items = rank(base, tk.q); sel = 0;
        if (!items.length) return cerrar();
        if (!box) {
            box = document.createElement("div"); box.className = "kpick";
            box.innerHTML = `<div class="kpick-grid"></div><div class="kpick-foot"><span></span><em>${t("pk_help")}</em></div>`;
            const grid = box.querySelector(".kpick-grid");
            grid.addEventListener("scroll", () => { if (grid.scrollTop + grid.clientHeight > grid.scrollHeight - 80 && shown < items.length) pintar(true); });
            grid.addEventListener("wheel", (e) => e.stopPropagation(), { passive: true });
            box.addEventListener("mousedown", (e) => e.preventDefault());
            document.body.appendChild(box);
        }
        pintar(false); ubicar();
    }
    function elegir() {
        const a = items[sel]; if (!a || !tok) return cerrar();
        const v = ta.value;
        const off = /^\s*~/.test(tok.raw) ? "~" : "";
        const m = tok.raw.match(/:\s*([0-9]*\.?[0-9]+)\s*\)?\s*$/);
        const peso = m && Math.abs(Number(m[1]) - 1) > 1e-6 ? `:${m[1]}` : "";
        const antes = v.slice(0, tok.a).replace(/\s*$/, "");
        const despues = v.slice(tok.b).replace(/^\s*,?\s*/, "");
        const pieza = `${off}@${a.n}${peso}`;
        const nuevo = (antes ? antes + " " : "") + pieza + ", " + despues;
        const cursor = (antes ? antes.length + 1 : 0) + pieza.length + 2;
        cerrar();
        const final = nuevo.replace(/,\s*$/, ", ");
        setText(final);
        if (ta.value !== final) { ta.value = final; escribiendoPicker = true; ta.dispatchEvent(new Event("input", { bubbles: true })); escribiendoPicker = false; }
        ta.focus(); ta.setSelectionRange(cursor, cursor);
    }
    ta.addEventListener("click", () => { if (box) buscar(); });
    ta.addEventListener("blur", () => setTimeout(cerrar, 150));
    ta.addEventListener("keydown", (e) => {
        if (!box) return;
        const cols = Math.max(1, Math.round(box.querySelector(".kpick-grid").clientWidth / 98));
        const mover = (d) => { e.preventDefault(); e.stopPropagation(); sel = Math.max(0, Math.min(items.length - 1, sel + d));
            while (sel >= shown && shown < items.length) pintar(true); marcar(); };
        if (e.key === "ArrowDown") mover(cols);
        else if (e.key === "ArrowUp") mover(-cols);
        else if (e.key === "ArrowRight") mover(1);
        else if (e.key === "ArrowLeft") mover(-1);
        else if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); e.stopPropagation(); elegir(); }
        else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); cerrar(); }
    }, true);
    window.addEventListener("resize", ubicar);
    return { buscar };
}

function setup(node) {
    addCss();
    const tw = node.widgets?.find((w) => w.name === "artistas");
    if (!tw) return;
    const wrap = document.createElement("div");
    wrap.className = "kart-wrap";
    const head = document.createElement("div"); head.className = "kart-head";
    const rnd = document.createElement("div"); rnd.className = "kart-rand"; rnd.style.display = "none";
    const list = document.createElement("div"); list.className = "kart-list";
    wrap.append(rnd, head, list);
    const azarW = () => node.widgets?.find((w) => w.name === "al_azar");
    const spacer = () => { const d = document.createElement("span"); d.className = "sp"; return d; };
    const explorerBtn = () => { const b = document.createElement("button"); b.textContent = t("explorer"); b.title = t("explorer_tip");
        b.onclick = (e) => { e.stopPropagation(); openExplorer(); }; return b; };
    let lastRndKey = null, poolN = null, poolT = 0;
    async function poolCount() {
        if (Date.now() - poolT < 5000 && poolN !== null) return poolN;
        poolT = Date.now();
        try { const r = await api.fetchApi("/artistas/api/filtro_azar"); poolN = (await r.json()).n; } catch { poolN = null; }
        return poolN;
    }
    async function drawRandom() {
        const on = !!azarW()?.value;
        list.classList.toggle("dim", on);
        const got = lastRandom.get(String(node.id)) || [];
        const n = on ? await poolCount() : null;
        const key = on + "|" + got.join(",") + "|" + n;
        if (key === lastRndKey) return;
        lastRndKey = key;
        if (!on) { rnd.style.display = "none"; return; }
        rnd.style.display = "flex"; rnd.innerHTML = "";
        const info = document.createElement("div"); info.className = "kart-azar-info";
        info.textContent = t("rnd_info", { n: n == null ? "?" : n.toLocaleString() });
        const fx = document.createElement("button"); fx.textContent = t("filter"); fx.title = t("filter_tip");
        fx.onclick = (e) => { e.stopPropagation(); openExplorer(); };
        const top = document.createElement("div"); top.style.cssText = "display:flex;align-items:center;gap:6px;width:100%";
        info.style.flex = "1"; top.append(info, fx); rnd.appendChild(top);
        if (!got.length) return;
        const [f] = await lookup([got[0]]);
        const row = document.createElement("div"); row.className = "kart-row"; row.style.width = "100%"; row.style.boxSizing = "border-box";
        const ic = document.createElement("span"); ic.textContent = "🎲"; ic.title = t("rnd_last");
        const im = document.createElement("div"); im.className = "im";
        if (f?.slug && f.t) { const u = `/artistas/thumb/${f.slug}?t=${f.t}`; im.style.backgroundImage = `url(${u})`;
            im.onmouseenter = (e) => showPrev(u, e); im.onmousemove = (e) => showPrev(u, e); im.onmouseleave = hidePrev; }
        else im.textContent = (got[0][0] || "?").toUpperCase();
        const nm = document.createElement("div"); nm.className = "nm"; nm.textContent = got[0];
        const go = document.createElement("button"); go.className = "go"; go.textContent = "🔍"; go.title = t("view");
        go.onclick = (e) => { e.stopPropagation(); openExplorer(got[0]); };
        const keep = document.createElement("button"); keep.className = "go"; keep.textContent = "📌"; keep.title = t("pin_tip");
        keep.onclick = (e) => { e.stopPropagation(); const w = azarW(); if (w) { w.value = false; w.callback?.(false); } node.__kartAdd(got[0]); drawRandom(); };
        row.append(ic, im, nm, go, keep);
        rnd.appendChild(row);
    }
    const dw = node.addDOMWidget("portadas", "kromoss_portadas", wrap, { serialize: false, getMinHeight: () => 150 });
    if (dw) dw.serialize = false;

    let last = null, busy = false;
    const setText = (v) => {
        tw.value = v;
        tw.callback?.(v);
        if (tw.element) tw.element.value = v;
        node.setDirtyCanvas?.(true, true);
        render(true);
    };
    node.__kartSetText = (v) => setText(v);
    async function render(force) {
        const v = String(tw.value || "") + "\u0000" + (node.widgets?.find((w) => w.name === "lista")?.value || "");
        if (!force && v === last) return;
        if (busy) return;
        busy = true; last = v;
        try {
            const items = parse(String(tw.value || ""));
            await drawRandom();
            if (!items.length) {
                head.innerHTML = ""; head.append(spacer(), explorerBtn());
                list.innerHTML = ""; { const d = document.createElement("div"); d.className = "kart-empty"; d.textContent = t("empty"); list.appendChild(d); }
                return;
            }
            const info = await lookup(items.map((i) => i.name));
            const nOn = items.filter((i) => i.on).length;
            head.innerHTML = "";
            const all = document.createElement("input"); all.type = "checkbox";
            all.checked = nOn === items.length; all.indeterminate = nOn > 0 && nOn < items.length;
            all.title = t("all_tip");
            all.onchange = () => { items.forEach((i) => (i.on = all.checked)); setText(join(items)); };
            const lab = document.createElement("span"); lab.textContent = t("active", { a: nOn, b: items.length });
            head.append(all, lab, spacer(), explorerBtn());
            list.innerHTML = "";
            const modo = node.widgets?.find((w) => w.name === "lista")?.value || "Kromoss";
            const mt = modo === "Kromoss" ? new Set() : await mtNames();
            items.forEach((it, i) => {
                const f = info[i] || {};
                const enMT = !f.name && mt.has(String(it.name).toLowerCase().replace(/_/g, " ").trim());
                const enK = !!f.name && modo !== "MOSS-TARD";
                const ok = enK || enMT;
                const row = document.createElement("div");
                row.className = "kart-row" + (it.on ? "" : " off") + (ok ? "" : " bad");
                row.title = ok ? (enMT ? "MOSS-TARD" : "") : t("not_in", { name: it.name, list: modo });
                const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = it.on; cb.title = t("toggle");
                cb.onchange = () => { items[i].on = cb.checked; setText(join(items)); };
                const im = document.createElement("div"); im.className = "im";
                const url = f.slug && f.t ? `/artistas/thumb/${f.slug}?t=${f.t}` : "";
                if (url) {
                    im.style.backgroundImage = `url(${url})`;
                    im.onmouseenter = (e) => showPrev(url, e);
                    im.onmousemove = (e) => showPrev(url, e);
                    im.onmouseleave = hidePrev;
                } else im.textContent = enMT ? "MT" : f.name ? (f.name[0] || "?").toUpperCase() : "?";
                const nm = document.createElement("div"); nm.className = "nm"; nm.textContent = f.name || it.name;
                const st = document.createElement("div"); st.className = "st";
                const minus = document.createElement("button"); minus.textContent = "‹"; minus.title = "-0.05";
                const val = document.createElement("span"); val.textContent = it.w.toFixed(2);
                const plus = document.createElement("button"); plus.textContent = "›"; plus.title = "+0.05";
                const step = (d) => { items[i].w = Math.max(0, Math.round((it.w + d) * 100) / 100); setText(join(items)); };
                minus.onclick = (e) => { e.stopPropagation(); step(-0.05); };
                plus.onclick = (e) => { e.stopPropagation(); step(0.05); };
                val.title = t("dbl");
                val.ondblclick = () => {
                    const r = prompt(t("strength_of", { name: f.name || it.name }), it.w.toFixed(2));
                    if (r !== null && !isNaN(parseFloat(r))) { items[i].w = Math.max(0, parseFloat(r)); setText(join(items)); }
                };
                st.append(minus, val, plus);
                const x = document.createElement("button"); x.className = "x"; x.textContent = "✕"; x.title = t("remove");
                x.onclick = (e) => { e.stopPropagation(); hidePrev(); items.splice(i, 1); setText(join(items)); };
                const go = document.createElement("button"); go.className = "go"; go.textContent = "🔍"; go.title = t("view");
                go.onclick = (e) => { e.stopPropagation(); openExplorer(f.name || it.name); };
                row.append(cb, im, nm, st, go, x);
                list.appendChild(row);
            });
        } finally { busy = false; setTimeout(() => render(), 50); }
    }
    node.__kartRender = render;
    node.__kartAdd = (name) => {
        const items = parse(tw.value);
        const ya = items.find((i) => i.name.toLowerCase() === name.toLowerCase());
        if (ya) { if (ya.on) return false; ya.on = true; setText(join(items)); return true; }
        items.push({ name, w: 1, on: true });
        setText(join(items));
        return true;
    };
    node.__kartRandom = drawRandom;
    let ticks = 0;
    const timer = setInterval(() => {
        if (!node.graph) { clearInterval(timer); hidePrev(); return; }
        // cada ~16 s se redibuja aunque no cambie el texto, para que salgan las portadas nuevas
        render(++ticks % 20 === 0); drawRandom(); azarLabels();
    }, 800);
    // textos del interruptor "al_azar" en el idioma de ComfyUI (no pasan por nodeDefs)
    function azarLabels() {
        const w = azarW(); if (!w?.options) return;
        const on = t("azar_on"), off = t("azar_off");
        if (w.options.on !== on) w.options.on = on;
        if (w.options.off !== off) w.options.off = off;
    }
    azarLabels();
    render(true);
}

function allNodes(graph, out = []) {
    for (const n of graph?._nodes || graph?.nodes || []) {
        if ((n.comfyClass || n.type) === TYPE) out.push(n);
        if (n.subgraph) allNodes(n.subgraph, out);
    }
    return out;
}

app.registerExtension({
    name: "KromossArtistas.Portadas",
    setup() {
        // buscador con miniaturas: se engancha al cuadro "artistas" de este nodo cuando escribes en el
        document.addEventListener("input", (e) => {
            if (escribiendoPicker) return;
            try { pickerOn(e.target)?.buscar(); } catch (err) { console.warn("[Artistas Kromoss] buscador", err); }
        }, true);
        api.addEventListener("executed", (ev) => {
            const d = ev?.detail; const got = d?.output?.kromoss_artistas;
            if (!d || !Array.isArray(got)) return;
            const id = String(d.display_node || d.node).split(":").pop();
            lastRandom.set(id, got);
            for (const n of allNodes(app.graph)) if (String(n.id) === id) n.__kartRandom?.();
        });
        api.addEventListener("kromoss_artistas_send", (ev) => {
            const name = ev?.detail?.name;
            if (!name) return;
            const nodes = allNodes(app.graph);
            if (!nodes.length) {
                toast(t("no_node", { node: t("node_name"), name }), "warn");
                return;
            }
            const sel = Object.values(app.canvas?.selected_nodes || {}).filter((n) => nodes.includes(n));
            const targets = sel.length ? sel : nodes;
            let added = 0;
            for (const n of targets) if (n.__kartAdd?.(name)) added++;
            toast(added ? (targets.length > 1 ? t("added_n", { name, n: added }) : t("added", { name })) : t("already", { name }), added ? "success" : "info");
        });
    },
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData?.name !== TYPE) return;
        const orig = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            const r = orig?.apply(this, arguments);
            try { setup(this); } catch (e) { console.warn("[Artistas Kromoss] nodo", e); }
            if (this.size && this.size[0] < 320) this.setSize?.([320, Math.max(this.size[1], 340)]);
            return r;
        };
    },
});
