// Kromoss Artists: UI strings for the node and the right-click menu.
// English/Spanish are built in; other languages load from /artistas/i18n/node/<lang>.json.
// The language follows ComfyUI's setting (Comfy.Locale).
import { app } from "../../../scripts/app.js";

const D = {
    "en": {
        "title": "Kromoss Artists",
        "azar_on": "yes: a different one each run",
        "azar_off": "no: use the list",
        "node_name": "🎨 Kromoss Artists (covers)",
        "pk_found": "{n} found",
        "pk_imgs": "{c} imgs",
        "pk_nocover": " · no cover",
        "pk_help": "↑↓←→ · Enter/Tab picks · Esc closes",
        "explorer": "🌐 Browser",
        "explorer_tip": "Open the artist browser",
        "rnd_info": "🎲 Random among {n} artists (browser filter)",
        "filter": "🌐 Filter",
        "filter_tip": "Change the filter in the artist browser",
        "rnd_last": "Picked at random in the last run",
        "view": "View in the artist browser",
        "pin_tip": "Pin: move it to the list and turn random off",
        "empty": "Paste @artists above or use \"➜ Send to workflow\" on the artists page.",
        "all_tip": "Enable / disable all",
        "active": "{a}/{b} active",
        "not_in": "\"{name}\" is not in the {list} table",
        "toggle": "Enable / disable",
        "dbl": "Double-click to type the strength",
        "strength_of": "Strength of @{name}",
        "remove": "Remove from the list",
        "no_node": "There is no \"{node}\" node in this workflow for @{name}",
        "added": "@{name} added",
        "added_n": "@{name} added to {n} nodes",
        "already": "@{name} was already in the list",
        "saved_cover": "Cover saved for @{name}",
        "saved_ex": "Example saved for @{name}",
        "save_fail": "Could not save: {e}",
        "m_need_img": "🎨 Artist cover: generate an image first",
        "m_checking": "🎨 Checking @artists… open the menu again",
        "m_none": "🎨 No Kromoss @artists found in the prompts",
        "m_last": " (last image)",
        "m_cover": "🎨 Cover of @{name}{tag}",
        "m_ex": "🎨 Example of @{name}{tag}"
    },
    "es": {
        "title": "Artistas Kromoss",
        "azar_on": "sí: uno distinto cada ejecución",
        "azar_off": "no: usa la lista",
        "node_name": "🎨 Artistas Kromoss (portadas)",
        "pk_found": "{n} encontrados",
        "pk_imgs": "{c} imgs",
        "pk_nocover": " · sin portada",
        "pk_help": "↑↓←→ · Enter/Tab elige · Esc cierra",
        "explorer": "🌐 Explorador",
        "explorer_tip": "Abrir el explorador de artistas",
        "rnd_info": "🎲 Al azar entre {n} artistas (filtro del explorador)",
        "filter": "🌐 Filtro",
        "filter_tip": "Cambiar el filtro en el explorador de artistas",
        "rnd_last": "Salió al azar en la última ejecución",
        "view": "Ver en el explorador de artistas",
        "pin_tip": "Fijar: pasarlo a la lista y apagar el azar",
        "empty": "Pega @artistas arriba o usa \"➜ Enviar al flujo\" en la web de artistas.",
        "all_tip": "Activar / desactivar todos",
        "active": "{a}/{b} activos",
        "not_in": "\"{name}\" no está en la lista {list}",
        "toggle": "Activar / desactivar",
        "dbl": "Doble clic para escribir la fuerza",
        "strength_of": "Fuerza de @{name}",
        "remove": "Quitar de la lista",
        "no_node": "No hay un nodo \"{node}\" en este flujo para @{name}",
        "added": "@{name} agregado",
        "added_n": "@{name} agregado a {n} nodos",
        "already": "@{name} ya estaba en la lista",
        "saved_cover": "Portada guardada para @{name}",
        "saved_ex": "Ejemplo guardado para @{name}",
        "save_fail": "No se pudo guardar: {e}",
        "m_need_img": "🎨 Portada de artista: genera una imagen primero",
        "m_checking": "🎨 Comprobando @artistas… abre el menú otra vez",
        "m_none": "🎨 No encuentro @artistas de Kromoss en los prompts",
        "m_last": " (última imagen)",
        "m_cover": "🎨 Portada de @{name}{tag}",
        "m_ex": "🎨 Ejemplo de @{name}{tag}"
    }
};
const SUPPORTED = ["en", "es", "de", "fr", "ru", "ja", "ko", "zh", "zh-TW", "ar", "he"];
const pending = new Set();

export function lang() {
    let l = null;
    try { l = app.extensionManager?.setting?.get?.("Comfy.Locale") || app.ui?.settings?.getSettingValue?.("Comfy.Locale"); } catch { }
    l = String(l || navigator.language || "en").replace("_", "-");
    if (SUPPORTED.includes(l)) return l;
    const low = l.toLowerCase();
    if (low.startsWith("zh")) return /tw|hk|hant/.test(low) ? "zh-TW" : "zh";
    return SUPPORTED.includes(low.slice(0, 2)) ? low.slice(0, 2) : "en";
}

function ensure(l) {
    if (D[l] || pending.has(l)) return;
    pending.add(l);
    fetch(`/artistas/i18n/node/${l}.json`).then((r) => (r.ok ? r.json() : {})).then((d) => { D[l] = d; }).catch(() => { D[l] = {}; });
}

export function t(key, vars = {}) {
    const l = lang();
    ensure(l);
    const s = D[l]?.[key] ?? D.en[key] ?? key;
    return s.replace(/\{(\w+)\}/g, (_, k) => (vars[k] ?? ""));
}
