"""Kromoss Artists: a LoRA-Manager-style browser for the Kromoss artist embeddings, plus a node.

Page: http://<comfy>/artistas
- Lists the artists of the Kromoss artist table (vocab_json embedded in the safetensors).
- One cover per artist (+ examples), generated in the ComfyUI queue, saved in output/kromoss_artistas/
- Favorites, categories and settings in user/kromoss_artistas.json
- "Update": downloads the latest table from Hugging Face (keeps a .bak of the previous one).
Node "🎨 Kromoss Artists (covers)": artist list with covers, applies the style and writes @artist in the prompt.

Artist embeddings and the official node: lodestones, https://huggingface.co/lodestones/kromoss-artist-embeddings
(CC BY-NC 4.0). This package does not include them.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import threading
import time
import urllib.request
from pathlib import Path

import folder_paths
from aiohttp import web
from server import PromptServer

NODE_CLASS_MAPPINGS: dict = {}
NODE_DISPLAY_NAME_MAPPINGS: dict = {}
WEB_DIRECTORY = "./web"

HERE = Path(__file__).parent
EMB_NAME = "artist_embeddings_nolora.safetensors"
HF_BASE = "https://huggingface.co/lodestones/kromoss-artist-embeddings"
THUMB_SUB = "kromoss_artistas"

DEFAULT_SETTINGS = {
    "negative": "watermark, signature, text, patreon",
    "steps": 8,
    "cfg": 1.0,
    "width": 832,
    "height": 1248,
    "unet": "kromoss_int8_convrot_OPD-priming.safetensors",
    "turbo": "lodestones-8-steps-dmd2-lora.safetensors",
    "turbo_strength": 1.0,
    "clip": "qwen3.5_9b_w4a8_gptq.safetensors",
    "vae": "flux2-vae_small.safetensors",
    "strength": 1.0,
    "max_in_queue": 6,
    "examples_per_click": 4,
    "example_prompts": "\n".join([
        'An illustration of an anthro fox woman with orange fur, a fluffy tail and green eyes, wearing a cozy knit sweater and jeans, smiling at the viewer. Cowboy shot, simple cozy room background.',
        'An illustration of an anthro cat woman with tabby fur reading a book in a cozy cafe, wearing a cream cardigan and a long skirt, warm afternoon light.',
        'An illustration of an anthro dragon woman with teal scales and small horns, wearing a leather adventurer jacket and boots, standing on a cliff at sunset, full body.',
        'An illustration of an anthro wolf man chef in a white chef uniform cooking in a busy restaurant kitchen, dynamic pose.',
        'An illustration of an anthro bunny woman gardening in a sunny backyard, wearing overalls, a straw hat and rubber boots, smiling.',
        'An illustration of an anthro tiger man in a tank top lifting weights in a gym, confident grin, upper body.',
        'An illustration of an anthro deer woman in a long winter coat and scarf walking through a snowy park at night, soft lamplight.',
        'An illustration of an anthro otter girl in a swimsuit relaxing on a pier by a lake, sunny summer day, full body.',
        'An illustration of an anthro raccoon mechanic in greasy overalls fixing a motorcycle in a garage, holding a wrench.',
        'An illustration of an anthro shark woman in a leather jacket playing an electric guitar on a concert stage, dramatic lights.',
        'An illustration of an anthro husky boy in a school uniform waving at the viewer in a school hallway, cheerful.',
        'An illustration of an anthro lioness queen in an elegant golden dress sitting on a throne, regal pose, full body.',
        'An illustration of a young woman with long black hair and freckles, wearing a dark green hoodie, soft window light, upper body.',
        'An illustration of a cheerful young man with messy brown hair riding a bicycle through a sunny city street, wearing a denim jacket, full body.',
        'An illustration of a woman knight in shining silver armor holding a sword, standing in a misty forest, dramatic lighting, full body.',
        'An illustration of an elderly man with a white beard and round glasses repairing a clock in a cluttered workshop, warm lamp light.',
        'An illustration of a girl in a yellow raincoat with a red umbrella jumping in puddles on a rainy street, full body.',
        'An illustration of a witch with a pointed hat and long purple hair brewing a glowing potion in a cauldron, cozy cottage interior.',
        'An illustration of a woman in a red summer dress walking on a beach at sunset, wind in her hair, full body.',
        'An illustration of a young woman with short pink hair and headphones sitting at a desk with a computer, night room lit by monitor glow.',
        'An illustration of a muscular man in a black tank top and cargo pants standing in a neon-lit cyberpunk alley, rain.',
        'An illustration of a smiling woman in a business suit holding a coffee cup in a modern office, upper body.',
        'An illustration of an elf archer with long blond hair and green clothes aiming a bow in an ancient forest, full body.',
        'An illustration of a woman with dark skin and curly hair dancing in a colorful flower field, joyful, full body.',
        'An illustration of a samurai in traditional armor standing under falling cherry blossoms, katana at his side.',
        'An illustration of a maid with a black and white uniform carrying a tray of tea in a Victorian mansion, full body.',
        'An illustration of a cozy fantasy village street at dusk with lanterns, cobblestones and a small bakery, no characters.',
        'An illustration of a cute small dragon sleeping on a pile of gold coins inside a cave, warm glow.',
        'An illustration of a mecha robot standing in a ruined city at sunset, epic scale.',
        'An illustration of a still life of a bowl of fruit, a teapot and flowers on a wooden table, soft daylight.',
        'An illustration of an anthro fox man detective in a trench coat and fedora standing under a streetlight on a rainy night.',
        'An illustration of an anthro snow leopard woman skiing down a snowy mountain slope, dynamic action pose.',
        'An illustration of an anthro horse woman cowgirl in a cowboy hat and boots leaning on a wooden fence at a ranch.',
        'An illustration of an anthro red panda girl baking cookies in a warm kitchen, flour on her apron, smiling.',
        'An illustration of an anthro bear man lumberjack in a plaid shirt holding an axe in a pine forest.',
        'An illustration of an anthro bat girl in a gothic black dress sitting on a windowsill under a full moon.',
        'An illustration of an anthro crocodile man bartender mixing a cocktail behind a neon-lit bar counter.',
        'An illustration of an anthro kangaroo woman boxer in a boxing ring with red gloves, fighting stance.',
        'An illustration of an anthro owl man librarian with spectacles sorting old books on tall shelves.',
        'An illustration of an anthro hyena woman punk with a mohawk and studded jacket skateboarding in a skatepark.',
        'An illustration of an anthro goat man farmer carrying a basket of apples in an orchard at golden hour.',
        'An illustration of an anthro dolphin woman lifeguard sitting on a lifeguard tower at the beach.',
        'An illustration of an anthro rabbit man magician in a tuxedo pulling cards from his sleeve on a theater stage.',
        'An illustration of an anthro wolf woman astronaut floating inside a space station, earth visible through the window.',
        'An illustration of an anthro fennec fox girl explorer in desert clothes standing on a sand dune near ancient ruins.',
        'An illustration of an anthro dog man firefighter in full gear holding a hose, smoke in the background.',
        'An illustration of an anthro lizard woman scientist in a lab coat holding a glowing test tube in a laboratory.',
        'An illustration of an anthro cheetah woman sprinter running on a stadium track, motion blur.',
        'An illustration of an anthro panda man monk meditating on a mountain temple terrace among clouds.',
        'An illustration of an anthro squirrel girl painter with a beret painting on an easel in a park.',
        'An illustration of an anthro dragon man blacksmith hammering a glowing sword at an anvil in a forge.',
        'An illustration of an anthro mouse woman baker holding a large loaf of bread in a rustic bakery.',
        'An illustration of an anthro coyote man musician playing an acoustic guitar by a campfire in the desert at night.',
        'An illustration of an anthro sheep woman knitting a scarf in a rocking chair by the fireplace.',
        'An illustration of an anthro lion man king in royal robes holding a scepter in a grand hall.',
        'An illustration of an anthro skunk girl gamer with headphones sitting on a beanbag chair holding a controller.',
        'An illustration of an anthro deer man archer in leather armor drawing a bow in an autumn forest.',
        'An illustration of an anthro cat man pirate captain with a tricorn hat standing at the helm of a ship.',
        'An illustration of an anthro fox woman ninja in a dark outfit crouching on a rooftop at night.',
        'An illustration of an anthro wolf couple dancing a waltz in an elegant ballroom.',
        'An illustration of a woman pilot in a leather flight jacket and goggles standing next to a vintage airplane.',
        'An illustration of a young man barista making latte art behind a cafe counter.',
        'An illustration of a woman astronaut in a white spacesuit on the surface of the moon, earth in the sky.',
        'An illustration of a man in a suit and tie walking through a busy train station, motion blur crowd.',
        'An illustration of a girl with twin braids riding a horse through a meadow of wildflowers.',
        'An illustration of a woman detective in a long coat examining a clue with a magnifying glass in a dim office.',
        'An illustration of a man surfer riding a big wave, splashing water, sunny day.',
        'An illustration of a woman ballerina mid-leap on a theater stage under a spotlight.',
        'An illustration of a viking warrior woman with braided red hair holding an axe on a snowy shore.',
        'An illustration of a young man wizard reading a floating spellbook in a magical library.',
        'An illustration of a woman chef plating a fancy dish in a modern restaurant kitchen.',
        'An illustration of a punk rock girl with colorful hair singing into a microphone at a concert.',
        'An illustration of a man mountain climber reaching the summit of a snowy peak, flag in hand.',
        'An illustration of a woman in a kimono holding a paper umbrella on a bridge in a japanese garden.',
        'An illustration of a cyberpunk hacker girl with neon implants typing on a holographic keyboard.',
        'An illustration of a man in a cowboy outfit riding a horse across a desert canyon at sunset.',
        'An illustration of a woman doctor in scrubs smiling in a hospital hallway.',
        'An illustration of a teenage boy skateboarder doing a kickflip in a city plaza.',
        'An illustration of a gothic woman in a black lace dress holding a candle in a dark castle corridor.',
        'An illustration of a woman florist arranging bouquets in a sunny flower shop.',
        'An illustration of a man knight in dark armor on horseback in front of a burning castle.',
        'An illustration of a woman scientist looking through a microscope in a high-tech laboratory.',
        'An illustration of a girl reading under a big tree on a sunny afternoon, cat sleeping beside her.',
        'An illustration of a man fisherman in a raincoat on a small boat in stormy sea.',
        'An illustration of a woman rock climber hanging from a cliff wall above the ocean.',
        'An illustration of a fantasy sorceress casting a fire spell, glowing magic circles around her hands.',
        'An illustration of a woman in a winter coat and scarf drinking hot cocoa at a christmas market.',
        'An illustration of a young man soldier in futuristic armor holding a rifle on an alien planet.',
        'An illustration of a woman dj with headphones at a turntable in a nightclub with laser lights.',
        'An illustration of a pirate woman captain with a sword standing on a ship deck in a storm.',
        'An illustration of a woman tennis player serving the ball on a clay court, dynamic pose.',
        'An illustration of a man painter in an apron standing in his messy art studio full of canvases.',
        'An illustration of a woman in a vintage 1950s dress posing next to a classic car.',
        'An illustration of a dark elf assassin with white hair and twin daggers in a moonlit forest.',
        'An illustration of a man and a woman sharing an umbrella on a rainy city street at night.',
    ]),
}


# prompt usado en cada imagen: {"<slug>": prompt de la portada, "<slug>__<id>": prompt del ejemplo}
def _prompts_file() -> Path:
    return Path(folder_paths.get_user_directory()) / "kromoss_artistas_prompts.json"


def _prompts_load() -> dict:
    try:
        return json.loads(_prompts_file().read_text(encoding="utf-8"))
    except Exception:
        return {}


def _prompts_save(d: dict) -> None:
    p = _prompts_file()
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding="utf-8")
    os.replace(tmp, p)


def _prompt_move(src_key: str, dst_key: str | None) -> None:
    d = _prompts_load()
    v = d.pop(src_key, None)
    if dst_key and v is not None:
        d[dst_key] = v
    _prompts_save(d)


def _user_file() -> Path:
    return Path(folder_paths.get_user_directory()) / "kromoss_artistas.json"


def _load_user() -> dict:
    p = _user_file()
    data = {}
    if p.is_file():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data.setdefault("favorites", [])
    data.setdefault("tags", {})
    data.setdefault("presets", [])
    saved = dict(data.get("settings") or {})
    if str(saved.get("example_prompts", "")).startswith(_OLD_EXAMPLES_SIG):
        saved.pop("example_prompts")  # era la lista por defecto vieja: usar la nueva mezclada
    old_cover = saved.pop("prompt", None)  # ya no hay prompt de portada fijo: la portada usa el pool
    saved.pop("seed", None)
    if old_cover and old_cover.strip() and old_cover not in str(saved.get("example_prompts", DEFAULT_SETTINGS["example_prompts"])):
        saved["example_prompts"] = str(saved.get("example_prompts", DEFAULT_SETTINGS["example_prompts"])).rstrip() + "\n" + old_cover.strip()
    s = dict(DEFAULT_SETTINGS)
    s.update(saved)
    data["settings"] = s
    return data


_OLD_EXAMPLES_SIG = "A portrait of an anthro wolf woman with silver fur and blue eyes"  # lista vieja (solo furros)


def _save_user(data: dict) -> None:
    # solo se guardan los ajustes que el usuario cambio; lo demas sigue los valores por defecto
    data = dict(data)
    data["settings"] = {k: v for k, v in (data.get("settings") or {}).items()
                        if k in DEFAULT_SETTINGS and v != DEFAULT_SETTINGS[k]}
    p = _user_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def _emb_path() -> Path | None:
    for d in folder_paths.get_folder_paths("embeddings"):
        p = Path(d) / EMB_NAME
        if p.is_file():
            return p
    return None


def _read_header(p: Path) -> dict:
    with open(p, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        return json.loads(f.read(n)).get("__metadata__", {}) or {}


_vocab_cache: dict = {"key": None, "meta": None, "artists": None}


def _vocab():
    p = _emb_path()
    if p is None:
        return None, []
    st = p.stat()
    key = (str(p), st.st_mtime_ns, st.st_size)
    if _vocab_cache["key"] != key:
        md = _read_header(p)
        vj = json.loads(md.get("vocab_json", "{}"))
        counts = vj.get("counts", {})
        artists = [(a, int(counts.get(a, 0))) for a in vj.get("artists", [])]
        meta = {k: md.get(k) for k in ("num_artists", "completed_batches", "total_batches", "updated_at", "target_artists")}
        meta["file"] = str(p)
        meta["size_mb"] = round(st.st_size / 1e6, 2)
        _vocab_cache.update(key=key, meta=meta, artists=artists)
    return _vocab_cache["meta"], _vocab_cache["artists"]


def slug(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:60] or "x"
    return f"{base}_{hashlib.sha1(name.encode('utf-8')).hexdigest()[:6]}"


def _thumb_dir() -> Path:
    return Path(folder_paths.get_output_directory()) / THUMB_SUB


_STRAY_RE = re.compile(r"^([a-z0-9_]+_[0-9a-f]{6})_(\d{4,})\.webp$")


def _settle_covers() -> None:
    """El nodo de guardado de LoRA Manager no sobrescribe: si la portada ya existe crea <slug>_0001.webp.
    La imagen mas nueva pasa a ser la portada (regenerar = reemplazar)."""
    d = _thumb_dir()
    if not d.is_dir():
        return
    groups: dict = {}
    for e in os.scandir(d):
        m = _STRAY_RE.match(e.name)
        if m:
            groups.setdefault(m.group(1), []).append(Path(e.path))
    for sl, files in groups.items():
        files.sort(key=lambda f: f.stat().st_mtime)
        newest = files[-1]
        for f in files[:-1]:
            try:
                f.unlink()
            except OSError:
                pass
        try:
            os.replace(newest, d / f"{sl}.webp")
        except OSError:
            pass


def _thumbs() -> dict:
    _settle_covers()
    d = _thumb_dir()
    out = {}
    if d.is_dir():
        for e in os.scandir(d):
            if e.name.endswith(".webp"):
                out[e.name[:-5]] = int(e.stat().st_mtime)
    return out


def _ex_dir() -> Path:
    return _thumb_dir() / "ex"


def _examples_all() -> dict:
    """slug -> cantidad de ejemplos extra (archivos ex/<slug>__<id>.webp)."""
    out: dict = {}
    d = _ex_dir()
    if d.is_dir():
        for e in os.scandir(d):
            if e.name.endswith(".webp") and "__" in e.name:
                sl = e.name.rsplit("__", 1)[0]
                out[sl] = out.get(sl, 0) + 1
    return out


def _examples(sl: str) -> list:
    d = _ex_dir()
    if not d.is_dir():
        return []
    items = [(e.name, int(e.stat().st_mtime)) for e in os.scandir(d)
             if e.name.endswith(".webp") and e.name.rsplit("__", 1)[0] == sl]
    return sorted(items, key=lambda x: x[1])


# ---------------- actualizacion desde Hugging Face ----------------
_upd = {"state": "idle", "done": 0, "total": 0, "msg": ""}


def _download(url: str, dst: Path, track: bool) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "kromoss-artistas"})
    with urllib.request.urlopen(req, timeout=60) as r, open(dst, "wb") as f:
        if track:
            _upd["total"] = int(r.headers.get("Content-Length") or 0)
            _upd["done"] = 0
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
            if track:
                _upd["done"] += len(b)


def _do_update():
    try:
        cur = _emb_path()
        target_dir = cur.parent if cur else Path(folder_paths.get_folder_paths("embeddings")[0])
        target_dir.mkdir(parents=True, exist_ok=True)
        dst = target_dir / EMB_NAME
        part = target_dir / (EMB_NAME + ".part")
        _upd.update(state="downloading", msg="downloading")
        _download(f"{HF_BASE}/resolve/main/{EMB_NAME}", part, True)
        md = _read_header(part)
        new_n = int(md.get("num_artists") or 0)
        if new_n <= 0 or "vocab_json" not in md:
            part.unlink(missing_ok=True)
            raise RuntimeError("the downloaded file is not a valid artist table")
        side_part = target_dir / "artist_embeddings_nolora.json.part"
        try:
            _download(f"{HF_BASE}/resolve/main/artist_embeddings_nolora.json", side_part, False)
        except Exception:
            side_part = None
        old_n = int(_read_header(dst).get("num_artists") or 0) if dst.is_file() else 0
        if dst.is_file():
            shutil.copy2(dst, dst.with_suffix(".safetensors.bak"))
        os.replace(part, dst)
        side = target_dir / "artist_embeddings_nolora.json"
        if side_part and side_part.is_file():
            if side.is_file():
                shutil.copy2(side, side.with_suffix(".json.bak"))
            os.replace(side_part, side)
        elif side.is_file():
            # un sidecar viejo tendria prioridad sobre el vocab embebido: lo apartamos
            os.replace(side, side.with_suffix(".json.bak"))
        _upd.update(state="done", msg=f"{old_n} -> {new_n}", old=old_n, new=new_n)
    except Exception as exc:
        _upd.update(state="error", msg=str(exc))


def _missing_models(st: dict) -> list:
    """Model files in the generation settings that are not installed (the defaults are the author's files)."""
    out = []
    for key, folder in (("unet", "diffusion_models"), ("clip", "text_encoders"), ("vae", "vae"), ("turbo", "loras")):
        v = st.get(key)
        try:
            ok = not v or v in folder_paths.get_filename_list(folder)
        except Exception:
            ok = True
        if not ok:
            out.append(v)
    return out


# ---------------- rutas ----------------
routes = PromptServer.instance.routes


@routes.get("/artistas")
async def _page(request):
    return web.FileResponse(HERE / "page" / "index.html", headers={"Cache-Control": "no-cache"})


@routes.get("/artistas/i18n/{kind}/{lang}.json")
async def _i18n(request):
    kind, lang = request.match_info["kind"], request.match_info["lang"]
    if kind not in ("page", "node") or not re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", lang):
        raise web.HTTPNotFound()
    p = HERE / "i18n" / kind / f"{lang}.json"
    if not p.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(p, headers={"Cache-Control": "no-cache", "Content-Type": "application/json; charset=utf-8"})


@routes.get("/artistas/api/artists")
async def _artists(request):
    meta, artists = _vocab()
    if meta is None:
        return web.json_response({"error": "no_table", "file": EMB_NAME}, status=404)
    th = _thumbs()
    exs = _examples_all()
    user = _load_user()
    rows = []
    for name, c in artists:
        s = slug(name)
        rows.append([name, c, s, th.get(s, 0), exs.get(s, 0)])
    return web.json_response({"meta": meta, "artists": rows, "favorites": user["favorites"], "tags": user["tags"], "presets": user["presets"],
                              "settings": user["settings"], "thumb_sub": THUMB_SUB, "missing": _missing_models(user["settings"])})


@routes.get("/artistas/api/thumbs")
async def _thumbs_route(request):
    return web.json_response({"thumbs": _thumbs(), "examples": _examples_all()})


def _safe_ex(name: str) -> Path:
    if not re.fullmatch(r"[a-z0-9_]+__[a-z0-9]+\.webp", name or ""):
        raise web.HTTPBadRequest(text="invalid name")
    return _ex_dir() / name


@routes.get("/artistas/api/examples/{slug}")
async def _examples_route(request):
    sl = request.match_info["slug"]
    if not re.fullmatch(r"[a-z0-9_]+", sl):
        raise web.HTTPNotFound()
    return web.json_response([{"file": f, "t": t} for f, t in _examples(sl)])


@routes.get("/artistas/ex/{file}")
async def _ex_file(request):
    # la URL va sin ".webp" para que gestores de descarga (IDM) no la atrapen
    f = request.match_info["file"]
    p = _safe_ex(f if f.endswith(".webp") else f + ".webp")
    if not p.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(p, headers={"Cache-Control": "max-age=31536000", "Content-Type": "image/webp", "Content-Disposition": "inline"})


@routes.post("/artistas/api/example_delete")
async def _ex_delete(request):
    b = await request.json()
    p = _safe_ex(b.get("file"))
    if p.is_file():
        p.unlink()  # borrado definitivo (lo pidio el usuario)
        _prompt_move(p.stem, None)
    return web.json_response({"ok": True})


@routes.post("/artistas/api/example_cover")
async def _ex_cover(request):
    """Pone un ejemplo como portada; la portada anterior pasa a ser un ejemplo."""
    b = await request.json()
    p = _safe_ex(b.get("file"))
    if not p.is_file():
        raise web.HTTPNotFound()
    sl = p.name.rsplit("__", 1)[0]
    cover = _thumb_dir() / f"{sl}.webp"
    tmp = _thumb_dir() / f"{sl}.webp.swap"
    shutil.move(str(p), str(tmp))
    if cover.is_file():
        old = _ex_dir() / f"{sl}__p{int(time.time())}.webp"
        shutil.move(str(cover), str(old))
        _prompt_move(sl, old.stem)
    os.replace(tmp, cover)
    _prompt_move(p.stem, sl)
    os.utime(cover, None)
    return web.json_response({"ok": True, "t": int(cover.stat().st_mtime)})


@routes.get("/artistas/thumb/{slug}")
async def _thumb(request):
    s = request.match_info["slug"]
    if not re.fullmatch(r"[a-z0-9_]+", s):
        raise web.HTTPNotFound()
    _settle_covers()
    p = _thumb_dir() / f"{s}.webp"
    if not p.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(p, headers={"Cache-Control": "max-age=31536000", "Content-Type": "image/webp", "Content-Disposition": "inline"})


@routes.post("/artistas/api/favorite")
async def _fav(request):
    b = await request.json()
    user = _load_user()
    favs = [f for f in user["favorites"] if f != b.get("name")]
    if b.get("fav"):
        favs.append(b["name"])
    user["favorites"] = favs
    _save_user(user)
    return web.json_response({"ok": True, "favorites": favs})


@routes.post("/artistas/api/tags")
async def _tags(request):
    """Categorias de un artista: {"name": ..., "tags": ["furry", "anime"]}"""
    b = await request.json()
    user = _load_user()
    tags = sorted({re.sub(r"\s+", " ", str(t)).strip().lower()[:40] for t in (b.get("tags") or []) if str(t).strip()})
    if tags:
        user["tags"][b["name"]] = tags
    else:
        user["tags"].pop(b.get("name"), None)
    _save_user(user)
    return web.json_response({"ok": True, "tags": tags})


def _resolve_name(raw: str):
    """'@Tom_Fischbach:1.2' / '(@x:1.1)' -> nombre exacto del vocab, o None."""
    _, artists = _vocab()
    t = str(raw or "").strip()
    if t.startswith("(") and t.endswith(")"):  # solo la envoltura (@x:1.1), no el ')' de "nombre (serie)"
        t = t[1:-1].strip()
    t = re.sub(r"\s*:\s*[0-9]*\.?[0-9]+\s*$", "", t).strip().lstrip("@").strip().lower()
    names = {n.lower(): n for n, _ in artists}
    for cand in (t, t.replace("_", " ")):
        if cand in names:
            return names[cand]
    return None


@routes.post("/artistas/api/resolve")
async def _resolve(request):
    """Lista de textos de artistas (del nodo Kromoss) -> nombres validos."""
    b = await request.json()
    out = []
    for txt in b.get("texts") or []:
        for part in re.split(r"[,\n]", str(txt)):
            n = _resolve_name(part)
            if n and n not in out:
                out.append(n)
    return web.json_response({"names": out})


@routes.post("/artistas/api/from_output")
async def _from_output(request):
    """Guarda una imagen generada en ComfyUI como portada o ejemplo de un artista.
    body: {name, filename, subfolder, type, as: 'cover'|'example'}"""
    from PIL import Image
    b = await request.json()
    name = _resolve_name(b.get("name"))
    if not name:
        return web.json_response({"error": "unknown_artist", "name": b.get("name")}, status=400)
    base = folder_paths.get_directory_by_type(b.get("type") or "output")
    if base is None:
        return web.json_response({"error": "invalid image type"}, status=400)
    src = (Path(base) / (b.get("subfolder") or "") / (b.get("filename") or "")).resolve()
    if not str(src).startswith(str(Path(base).resolve())) or not src.is_file():
        return web.json_response({"error": "image not found"}, status=404)
    sl = slug(name)
    _ex_dir().mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGB")
    if b.get("as") == "cover":
        cover = _thumb_dir() / f"{sl}.webp"
        if cover.is_file():
            old = _ex_dir() / f"{sl}__p{int(time.time())}.webp"
            shutil.move(str(cover), str(old))
            _prompt_move(sl, old.stem)
        _prompt_move(sl, None)  # la imagen viene del flujo: su prompt no se conoce
        im.save(cover, "WEBP", quality=88, method=4)
        dst = cover
    else:
        dst = _ex_dir() / f"{sl}__u{int(time.time() * 1000):x}.webp"
        im.save(dst, "WEBP", quality=88, method=4)
    return web.json_response({"ok": True, "name": name, "file": dst.name})


_KEY_RE = re.compile(r"^[a-z0-9_]+(__[a-z0-9]+)?$")


@routes.post("/artistas/api/prompt_set")
async def _prompt_set(request):
    b = await request.json()
    k = str(b.get("key") or "")
    if not _KEY_RE.match(k):
        return web.json_response({"error": "invalid key"}, status=400)
    d = _prompts_load()
    d[k] = str(b.get("prompt") or "")[:4000]
    _prompts_save(d)
    return web.json_response({"ok": True})


@routes.get("/artistas/api/prompt/{key}")
async def _prompt_get(request):
    return web.json_response({"prompt": _prompts_load().get(request.match_info["key"])})


@routes.post("/artistas/api/presets")
async def _presets(request):
    b = await request.json()
    user = _load_user()
    user["presets"] = [x for x in (b.get("presets") or []) if isinstance(x, dict) and x.get("name")][:50]
    _save_user(user)
    return web.json_response({"ok": True, "presets": user["presets"]})


@routes.post("/artistas/api/settings")
async def _settings(request):
    b = await request.json()
    user = _load_user()
    s = user["settings"]
    for k, v in b.items():
        if k in DEFAULT_SETTINGS:
            s[k] = type(DEFAULT_SETTINGS[k])(v)
    _save_user(user)
    return web.json_response({"ok": True, "settings": s, "missing": _missing_models(s)})


@routes.get("/artistas/api/remote")
async def _remote(request):
    def fetch():
        req = urllib.request.Request(f"{HF_BASE}/raw/main/README.md", headers={"User-Agent": "kromoss-artistas"})
        txt = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        txt = txt.replace("*", "").replace("`", "")
        m = re.search(r"Current table:\s*([\d,]+)\s*/\s*([\d,]+)\s*artists\s*\(([\d.]+)%,\s*(\d+)\s*/\s*(\d+)\s*batches,\s*([\d.]+)\s*MB,\s*last updated\s*([^)]+)\)", txt)
        if not m:
            return {"error": "could not read the repo status"}
        return {"num_artists": int(m.group(1).replace(",", "")), "target_artists": int(m.group(2).replace(",", "")),
                "percent": float(m.group(3)), "completed_batches": int(m.group(4)), "total_batches": int(m.group(5)),
                "size_mb": float(m.group(6)), "updated_at": m.group(7).strip()}
    import asyncio
    try:
        data = await asyncio.get_running_loop().run_in_executor(None, fetch)
    except Exception as exc:
        data = {"error": str(exc)}
    return web.json_response(data)


@routes.post("/artistas/api/update")
async def _update(request):
    if _upd["state"] == "downloading":
        return web.json_response(_upd)
    _upd.update(state="downloading", done=0, total=0, msg="starting")
    threading.Thread(target=_do_update, daemon=True).start()
    return web.json_response(_upd)


@routes.get("/artistas/api/update")
async def _update_status(request):
    return web.json_response(_upd)


# ---------- nodo: lista de artistas con portadas ----------
def _filtro_azar() -> dict:
    return _load_user().get("filtro_azar") or {}


def _pool_filtro(f: dict) -> list:
    """Artistas que pasan el filtro guardado del explorador web (mismas reglas que la pagina)."""
    _, artists = _vocab()
    user = _load_user()
    favs, tags = set(user.get("favorites", [])), user.get("tags", {})
    th = _thumbs()
    ex = _examples_all()
    q = str(f.get("q") or "").strip().lower().lstrip("@")
    in_name, in_tags, exact = f.get("inName", True), f.get("inTags", True), f.get("exact", False)
    st, sel = set(f.get("status") or []), set(f.get("tags") or [])
    mode_all, untagged = f.get("tagMode") == "all", bool(f.get("untagged"))
    rangos = {"p200": (200, 10**9), "p100": (100, 199), "p50": (50, 99), "p0": (0, 49)}
    pops = [rangos[k] for k in (f.get("pop") or []) if k in rangos]
    hit = (lambda x: x == q) if exact else (lambda x: q in x)
    out = []
    for n, c in artists:
        tg = tags.get(n, [])
        sl = slug(n)
        if q and not ((in_name and hit(n.lower())) or (in_tags and any(hit(t) for t in tg))):
            continue
        if "with" in st and sl not in th: continue
        if "without" in st and sl in th: continue
        if "ex" in st and not ex.get(sl): continue
        if "fav" in st and n not in favs: continue
        if untagged and tg: continue
        if sel and (not sel.issubset(tg) if mode_all else not (sel & set(tg))): continue
        if pops and not any(lo <= c <= hi for lo, hi in pops): continue
        out.append(n)
    return out


def _artistas_moss_mod():
    """Optional: the private 'ArtistasMOSS' package (MOSS-TARD table). Not required; None if missing."""
    import sys
    try:
        import nodes
        cls = nodes.NODE_CLASS_MAPPINGS.get("ArtistasMOSS")
    except Exception:
        return None
    mod = sys.modules.get(getattr(cls, "__module__", "")) if cls is not None else None
    return mod if mod is not None and hasattr(mod, "ArtistasMOSS") else None


def _lists() -> list:
    return ["Kromoss", "MOSS-TARD", "Ambas"] if _artistas_moss_mod() is not None else ["Kromoss"]


class KromossArtistasLista:
    """Kromoss artists with covers: applies the artist style (Kromoss artist embeddings) and writes
    @artist at the start of the prompt, so LoRA Manager recipes keep the artist.
    Random mode: a different artist on every run, taken from the current filter of the web browser."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "clip": ("CLIP", {"tooltip": "The MOSS text encoder (e.g. from the LoRA loader). Connect its output to the positive and negative prompts."}),
                "texto": ("STRING", {"forceInput": True, "tooltip": "The positive prompt (text)."}),
                "artistas": ("STRING", {"default": "", "multiline": True,
                                        "tooltip": "@artist separated by commas; per-artist strength: @artist:1.2. ~@artist = disabled. "
                                                   "@artist written inside the prompt also works."}),
                "al_azar": ("BOOLEAN", {"default": False, "label_on": "yes: a different one each run",
                                        "label_off": "no: use the list",
                                        "tooltip": "Pick a random artist on every run, from what the filter of the /artistas page shows."}),
                "lista": (_lists(), {"default": "Kromoss", "tooltip": "Artist table to use."}),
            },
        }

    RETURN_TYPES = ("CLIP", "STRING", "STRING")
    RETURN_NAMES = ("clip", "texto", "artistas")
    FUNCTION = "aplicar"
    CATEGORY = "conditioning/moss_image"
    DESCRIPTION = ("Kromoss artists with covers: applies the artist style and writes @artist in the prompt "
                   "(so LoRA Manager recipes keep it).")

    @classmethod
    def IS_CHANGED(cls, clip, texto, artistas, al_azar, lista="Kromoss"):
        if al_azar:
            return float("nan")  # new draw on every run
        return f"{artistas}|{lista}"

    def aplicar(self, clip, texto, artistas, al_azar, lista="Kromoss"):
        import random
        mt = _artistas_moss_mod()
        if lista != "Kromoss" and mt is None:
            lista = "Kromoss"
        if al_azar:
            pool = _pool_filtro(_filtro_azar())
            if not pool:
                raise RuntimeError("🎨 Kromoss Artists: the browser filter leaves no artist to pick at random.")
            chosen = [random.choice(pool)]
            parts = [f"@{chosen[0]}"]
        else:
            parts, chosen = [], []
            for p in re.split(r"[,\n]", str(artistas)):
                p = p.strip()
                if not p or p.startswith("~"):
                    continue
                n = _resolve_name(p)
                if not n and lista != "Kromoss":
                    # MOSS-TARD: the name goes as is and the MOSS-TARD table resolves it
                    n = re.sub(r":\s*[0-9]*\.?[0-9]+\s*\)?$", "", p).strip().lstrip("(").lstrip("@").strip()
                if not n:
                    print(f"[🎨 Kromoss Artists] '{p}' is not in the table, skipped", flush=True)
                    continue
                m = re.search(r":\s*([0-9]*\.?[0-9]+)\s*\)?$", p)
                w = float(m.group(1)) if m else 1.0
                parts.append(f"@{n}" + ("" if abs(w - 1) < 1e-6 else f":{w:g}"))
                chosen.append(n)
        pref = ", ".join(parts)
        t = str(texto or "")
        out_text = (pref + (", " + t if t.strip() else "")) if pref else t

        # a CLIP that understands @artist
        if lista == "Kromoss":
            from .kromoss_clip import clip_with_artists
            clip2 = clip_with_artists(clip)
        else:
            clip2, _ = mt.ArtistasMOSS().aplicar(clip, True, 1.0, "concat", False, 0.74,
                                                 "MossTard_v1_engrams_only_bf16.safetensors", "", lista)
        if chosen:
            print(f"[🎨 Kromoss Artists] {'random: ' if al_azar else ''}{pref}", flush=True)
        return {"ui": {"kromoss_artistas": chosen, "kromoss_azar": [bool(al_azar)]}, "result": (clip2, out_text, pref)}


class KromossArtistasGuardar:
    """Saves the cover/example images generated by the /artistas page (used when LoRA Manager is not installed)."""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"images": ("IMAGE",), "filename_prefix": ("STRING", {"default": "kromoss_artistas/x"})}}

    RETURN_TYPES = ()
    FUNCTION = "guardar"
    OUTPUT_NODE = True
    CATEGORY = "image"

    def guardar(self, images, filename_prefix):
        import numpy as np
        from PIL import Image
        base = Path(folder_paths.get_output_directory()).resolve()
        dst = (base / (str(filename_prefix).strip("/\\") + ".webp")).resolve()
        if not str(dst).startswith(str(base)):
            raise ValueError("filename_prefix must stay inside the output folder")
        dst.parent.mkdir(parents=True, exist_ok=True)
        results = []
        for i, img in enumerate(images):
            arr = np.clip(255.0 * img.cpu().numpy(), 0, 255).astype(np.uint8)
            path = dst if i == 0 else dst.with_name(f"{dst.stem}_{i}.webp")
            Image.fromarray(arr).save(path, "WEBP", quality=88, method=4)
            results.append({"filename": path.name, "subfolder": str(path.parent.relative_to(base)).replace("\\", "/"), "type": "output"})
        return {"ui": {"images": results}}


NODE_CLASS_MAPPINGS["KromossArtistasLista"] = KromossArtistasLista
NODE_DISPLAY_NAME_MAPPINGS["KromossArtistasLista"] = "🎨 Kromoss Artists (covers)"
NODE_CLASS_MAPPINGS["KromossArtistasGuardar"] = KromossArtistasGuardar
NODE_DISPLAY_NAME_MAPPINGS["KromossArtistasGuardar"] = "🎨 Kromoss Artists · save cover"


@routes.post("/artistas/api/filtro_azar")
async def _set_filtro_azar(request):
    b = await request.json()
    user = _load_user()
    user["filtro_azar"] = b if isinstance(b, dict) else {}
    _save_user(user)
    return web.json_response({"ok": True, "n": len(_pool_filtro(user["filtro_azar"]))})


@routes.get("/artistas/api/filtro_azar")
async def _get_filtro_azar(request):
    f = _filtro_azar()
    return web.json_response({"filtro": f, "n": len(_pool_filtro(f))})


@routes.post("/artistas/api/lookup")
async def _lookup(request):
    """{texts:[...]} -> [{raw, name|null, slug, t}] para dibujar las portadas en el nodo."""
    b = await request.json()
    th = _thumbs()
    out = []
    for raw in (b.get("texts") or [])[:200]:
        n = _resolve_name(raw)
        sl = slug(n) if n else None
        out.append({"raw": raw, "name": n, "slug": sl, "t": th.get(sl, 0) if sl else 0})
    return web.json_response({"items": out})


@routes.post("/artistas/api/send")
async def _send(request):
    """Desde la web: manda un artista a los nodos 'Artistas Kromoss (portadas)' de las pestañas de ComfyUI abiertas."""
    b = await request.json()
    n = _resolve_name(b.get("name"))
    if not n:
        return web.json_response({"error": "unknown_artist"}, status=400)
    PromptServer.instance.send_sync("kromoss_artistas_send", {"name": n, "mode": b.get("mode") or "add"})
    return web.json_response({"ok": True, "name": n})


print("[Kromoss Artists] artist browser at /artistas")
