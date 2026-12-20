import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import { t } from "./i18n.js";

// Boton en la barra de ComfyUI + entrada de menu que abren el gestor web /artistas
const openArtistas = () => {
    const base = window.location.pathname.replace(/\/[^/]*$/, "");
    window.open(`${window.location.origin}${base}/artistas`, "_blank");
};

const KROMOSS_TYPES = new Set(["KromossArtistTextEncode", "KromossArtistEmbedApply", "KromossArtistasLista"]);
let lastImage = null; // ultima imagen generada en esta sesion de ComfyUI

const clean = (s) => {
    let t = String(s).trim();
    if (t.startsWith("(") && t.endsWith(")")) t = t.slice(1, -1).trim(); // (@x:1.1), sin tocar "nombre (serie)"
    return t.replace(/\s*:\s*[0-9]*\.?[0-9]+\s*$/, "").replace(/^@/, "").trim();
};

// Candidatos del flujo (incluye subgrafos):
//  - nodo oficial Kromoss: su campo "artists"
//  - nodo "🎨 Artistas MOSS (@)": los @artista / "by artista" escritos en los prompts
function candidatesInGraph() {
    const out = []; // [{name, sure}]
    const seen = new Set();
    const add = (name, sure) => {
        const n = clean(name);
        if (!n || n.length > 60 || seen.has(n.toLowerCase())) return;
        seen.add(n.toLowerCase()); out.push({ name: n, sure });
    };
    let artistasMoss = false;
    const texts = [];
    const visit = (graph) => {
        for (const n of graph?._nodes || graph?.nodes || []) {
            if (n.subgraph) visit(n.subgraph);
            if (n.mode === 2 || n.mode === 4) continue; // silenciado / bypass
            const t = n.comfyClass || n.type;
            if (t === "KromossArtistasLista") {
                const azar = (n.widgets || []).find((x) => x.name === "al_azar")?.value;
                if (azar) {
                    // modo al azar: el que salio en la ultima ejecucion (lo avisa el servidor)
                    for (const nm of window.__kromossLastRandom?.get(String(n.id)) || []) add(nm, true);
                } else {
                    const w = (n.widgets || []).find((x) => x.name === "artistas");
                    for (const part of String(w?.value || "").split(/[,\n]/)) if (!part.trim().startsWith("~")) add(part, true);
                }
                // este nodo tambien aplica los @artista escritos en el prompt (como Artistas MOSS en Kromoss)
                artistasMoss = true;
                continue;
            }
            if (KROMOSS_TYPES.has(t)) {
                const w = (n.widgets || []).find((x) => x.name === "artists" || x.name === "artistas");
                for (const part of String(w?.value || "").split(/[,\n]/)) add(part, true);
            }
            if (t === "ArtistasMOSS") {
                const lista = (n.widgets || []).find((x) => x.name === "lista")?.value;
                const act = (n.widgets || []).find((x) => x.name === "activado")?.value;
                if (lista !== "MOSS-TARD" && act !== false) artistasMoss = true;
            }
            for (const w of n.widgets || []) if (typeof w.value === "string" && w.value.length > 2) texts.push(w.value);
        }
    };
    visit(app.graph);
    if (artistasMoss) {
        for (const tx of texts) {
            for (const m of tx.matchAll(/(@|\bby\s+)([^,@\n]*)/gi)) add(m[2], false);
        }
    }
    return out;
}

// Cache de validacion contra la tabla Kromoss: nombre en minusculas -> nombre real | null
const resolved = new Map();
async function refreshResolved() {
    const pend = candidatesInGraph().map((c) => c.name).filter((n) => !resolved.has(n.toLowerCase()));
    if (!pend.length) return;
    try {
        for (const n of pend) {
            const r = await api.fetchApi("/artistas/api/resolve", {
                method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texts: [n] }),
            });
            const d = await r.json();
            resolved.set(n.toLowerCase(), (d.names || [])[0] || null);
        }
    } catch (e) { /* sin servidor: se valida al hacer clic */ }
}

// Artistas validos del flujo para el menu
function artistsInGraph() {
    refreshResolved(); // deja lista la cache para la proxima vez
    const out = [];
    for (const c of candidatesInGraph()) {
        const k = c.name.toLowerCase();
        if (resolved.has(k)) { const r = resolved.get(k); if (r && !out.includes(r)) out.push(r); }
        else if (c.sure && !out.includes(c.name)) out.push(c.name); // se valida en el servidor al hacer clic
    }
    return out;
}

async function lastFromHistory() {
    if (lastImage) return;
    try {
        const r = await api.fetchApi("/history?max_items=1");
        const h = await r.json();
        let best = null;
        for (const it of Object.values(h)) {
            for (const out of Object.values(it?.outputs || {})) {
                for (const im of out?.images || []) {
                    if (!im?.filename) continue;
                    if ((im.type || "output") === "output") best = im;
                    else if (im.type === "temp" && !best) best = im;
                }
            }
        }
        if (best && !lastImage) lastImage = best;
    } catch {}
}
function currentImage(node) {
    const i = node.imageIndex ?? node.overIndex ?? 0;
    const imgs = node.images || app.nodeOutputs?.[node.id]?.images || app.nodeOutputs?.[String(node.id)]?.images || [];
    if (imgs.length) return imgs[Math.min(Math.max(0, i), imgs.length - 1)];
    // respaldo: la imagen que el nodo esta mostrando (/view?filename=...&subfolder=...&type=...)
    const els = node.imgs || [];
    const el = els[Math.min(Math.max(0, i), els.length - 1)];
    if (el?.src) {
        try {
            const u = new URL(el.src, window.location.href);
            const filename = u.searchParams.get("filename");
            if (filename) return { filename, subfolder: u.searchParams.get("subfolder") || "", type: u.searchParams.get("type") || "output" };
        } catch {}
    }
    return null;
}

async function saveAs(name, img, as) {
    try {
        const r = await api.fetchApi("/artistas/api/from_output", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, filename: img.filename, subfolder: img.subfolder || "", type: img.type || "output", as }),
        });
        const d = await r.json();
        if (!r.ok || d.error) throw new Error(d.error || r.status);
        toast(t(as === "cover" ? "saved_cover" : "saved_ex", { name: d.name }), "success");
    } catch (e) {
        toast(t("save_fail", { e: e.message || e }), "error");
    }
}

function toast(detail, severity) {
    const tb = app.extensionManager?.toast;
    if (tb?.add) tb.add({ severity, summary: t("title"), detail, life: 3500 });
    else alert(detail);
}

app.registerExtension({
    name: "KromossArtistas.Menu",
    commands: [{ id: "KromossArtistas.open", label: t("title"), icon: "pi pi-palette", function: openArtistas }],
    menuCommands: [{ path: ["Extensions"], commands: ["KromossArtistas.open"] }],
    actionBarButtons: [{ icon: "icon-[lucide--palette] size-4", tooltip: t("title"), onClick: openArtistas }],

    setup() {
        // validar los @artista del flujo cuando se ejecuta, asi el menu ya los tiene al hacer clic derecho
        api.addEventListener("execution_start", () => refreshResolved());
        api.addEventListener("executed", (ev) => {
            refreshResolved();
            // recordar la ultima imagen generada (para el menu del nodo de artistas)
            // solo imagenes GENERADAS (output; temp = vista previa como respaldo), nunca las de entrada (input)
            const imgs = ev?.detail?.output?.images;
            if (imgs?.length) {
                const im = imgs[imgs.length - 1];
                const t = im?.type || "output";
                if (im?.filename && t === "output") lastImage = im;
                else if (im?.filename && t === "temp" && (!lastImage || lastImage.type === "temp")) lastImage = im;
            }
        });
        // tras recargar la pagina: la ultima imagen generada sale del historial de ComfyUI
        lastFromHistory();
    },

    // Clic derecho en un nodo con imagen (Save/Preview...) -> guardar como portada/ejemplo del artista del flujo
    async beforeRegisterNodeDef(nodeType) {
        const orig = nodeType.prototype.getExtraMenuOptions;
        nodeType.prototype.getExtraMenuOptions = function (canvas, options) {
            const r = orig?.apply(this, arguments);
            try {
                const cls = this.comfyClass || this.type;
                const isArtistNode = cls === "ArtistasMOSS" || KROMOSS_TYPES.has(cls);
                const own = currentImage(this);
                let img = own || (isArtistNode ? lastImage : null);
                if (!img && isArtistNode) {
                    // respaldo: la imagen GENERADA que muestre algun nodo de guardar/vista previa (nunca una de entrada)
                    for (const n of app.graph?._nodes || app.graph?.nodes || []) {
                        const x = currentImage(n);
                        if (x && (x.type || "output") === "output") img = x;
                    }
                    if (!img) lastFromHistory();
                }
                const names = artistsInGraph();
                if (isArtistNode && !img) {
                    options.push(null, { content: t("m_need_img"), disabled: true });
                } else if (img && isArtistNode && !names.length) {
                    const pending = candidatesInGraph().some((c) => !resolved.has(c.name.toLowerCase()));
                    options.push(null, { content: pending ? t("m_checking") : t("m_none"), disabled: true });
                } else if (img && names.length) {
                    const tag = own ? "" : t("m_last");
                    options.push(null);
                    for (const n of names) {
                        options.push({ content: t("m_cover", { name: n, tag }), callback: () => saveAs(n, img, "cover") });
                        options.push({ content: t("m_ex", { name: n, tag }), callback: () => saveAs(n, img, "example") });
                    }
                }
            } catch (e) { console.warn("[Kromoss Artistas] menu", e); }
            return r;
        };
    },
});
