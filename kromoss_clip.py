"""CLIP wrapper that understands `@artist` / `by artist` (Kromoss artist embeddings) inside any prompt.

The artist table math comes from the official `kromoss_artist_embeddings` custom node by lodestones
(https://huggingface.co/lodestones/kromoss-artist-embeddings, CC BY-NC 4.0). It is NOT copied here:
it is imported at runtime from the installed official package.
"""
from __future__ import annotations

import importlib
import json
import os
import re
import sys
from pathlib import Path

import folder_paths

EMB_NAME = "artist_embeddings_nolora.safetensors"
_WEIGHT_RE = re.compile(r"^(.*?)\s*:\s*([0-9]*\.?[0-9]+)$")


def official_store():
    """The `artist_store` module of the official Kromoss package (already loaded by ComfyUI)."""
    import nodes
    for cls_name in ("KromossArtistEmbedApply", "KromossArtistTextEncode"):
        cls = nodes.NODE_CLASS_MAPPINGS.get(cls_name)
        mod = sys.modules.get(getattr(cls, "__module__", "")) if cls is not None else None
        if mod is None:
            continue
        pkg = mod.__package__ or mod.__name__.rpartition(".")[0]
        try:
            return importlib.import_module(f"{pkg}.artist_store")
        except Exception:
            pass
        st = sys.modules.get(f"{pkg}.artist_store")
        if st is not None:
            return st
    raise RuntimeError(
        "Kromoss Artists needs the official 'kromoss_artist_embeddings' custom node by lodestones. "
        "Install it from https://huggingface.co/lodestones/kromoss-artist-embeddings (comfyui/ folder).")


def table_path() -> Path | None:
    for d in folder_paths.get_folder_paths("embeddings"):
        p = Path(d) / EMB_NAME
        if p.is_file():
            return p
    return None


def load_table():
    """(table tensor, vocab) of the Kromoss artist table, cached by the official package."""
    p = table_path()
    if p is None:
        raise FileNotFoundError(f"{EMB_NAME} not found in models/embeddings. "
                                "Download it from the Kromoss Artists page (/artistas).")
    return official_store().load_table_and_vocab(p)


def lora_triggers() -> set[str]:
    """`@trigger` words of installed LoRAs (from LoRA Manager .metadata.json files), so a LoRA trigger
    like `@kame_3t` is not mistaken for an artist and is left in the prompt."""
    out: set[str] = set()
    for name in folder_paths.get_filename_list("loras"):
        path = folder_paths.get_full_path("loras", name)
        if not path:
            continue
        meta = os.path.splitext(path)[0] + ".metadata.json"
        if not os.path.isfile(meta):
            continue
        try:
            with open(meta, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            continue
        words = list((d.get("civitai") or {}).get("trainedWords") or []) + list(d.get("trigger_words") or [])
        for w in words:
            for part in str(w).split(","):
                part = part.strip()
                if part.startswith("@") and len(part) > 1:
                    out.add(part.lower())
    return out


def find_artists(text: str, vocab, keep=frozenset()):
    """Finds `@name` / `by name` of the Kromoss table in `text`.
    Returns (text_without_them, [ParsedArtist]). Names in `keep` (LoRA triggers) are applied but left in the text."""
    st = official_store()
    cuts, found = [], []
    for m in re.finditer(r"(@|\bby\s+)([^,@\n]*)", text, flags=re.IGNORECASE):
        before = text[:m.start()]
        if m.group(1) == "@":
            if before and before[-1] not in " \t,(\n":
                continue
        elif before.rstrip() and before.rstrip()[-1] not in ",(\n":
            continue
        words = m.group(2).split(" ")
        for k in range(len(words), 0, -1):
            cand = " ".join(words[:k]).rstrip()
            wrapped = cand.endswith(")") and cand.count(")") > cand.count("(")
            name = cand[:-1].rstrip() if wrapped else cand
            weight = 1.0
            mw = _WEIGHT_RE.match(name)
            if mw and st.lookup_artist(vocab, name) is None:
                name, weight = mw.group(1).strip(), float(mw.group(2))
            if not name:
                continue
            idx = st.lookup_artist(vocab, name)
            if idx is None:
                continue
            ini, end = m.start(), m.start(2) + len(cand)
            if wrapped and before.endswith("("):
                ini -= 1
            if text[ini:end].strip().lower() not in keep:
                cuts.append((ini, end))
            if weight > 0:
                found.append(st.ParsedArtist(raw=text[ini:end], name=vocab.artists[idx], index=idx, weight=weight,
                                             offset=vocab.offsets[idx], num_tokens=vocab.token_counts[idx]))
            break
    for ini, end in reversed(cuts):
        text = text[:ini] + text[end:]
    if cuts:
        text = re.sub(r"(^|,)(\s*,)+", r"\1", text)
        text = re.sub(r"[ \t]{2,}", " ", text).strip().strip(",").strip()
    return text, found


def clip_with_artists(base_clip, strength: float = 1.0, mode: str = "concat"):
    """Returns a CLIP clone whose tokenize/encode apply the Kromoss artist embeddings of `@artist` in the text."""
    import comfy.sd

    table, vocab = load_table()
    keep = frozenset(lora_triggers())
    raw = getattr(base_clip, "_kromoss_base_clip", base_clip)

    class KromossArtistClip(comfy.sd.CLIP):
        def __init__(self, src):
            super().__init__(no_init=True)
            c = src.clone()
            # copy everything this ComfyUI version keeps on a CLIP (patcher, tokenizer, metadata...)
            self.__dict__.update(c.__dict__)
            self._kromoss_base_clip = c

        def clone(self, disable_dynamic=False):
            return KromossArtistClip(super().clone(disable_dynamic=disable_dynamic))

        def tokenize(self, text, return_word_ids=False, **kwargs):
            found = []
            clean = text
            if isinstance(text, str) and text.strip():
                t = text.replace("\\(", "(").replace("\\)", ")")  # escape added by some autocomplete nodes
                clean, found = find_artists(t, vocab, keep)
                if found:
                    names = [a.name + ("" if abs(a.weight - 1) < 1e-4 else f":{a.weight:.2g}") for a in found]
                    print(f"[🎨 Kromoss Artists] {', '.join(names)}", flush=True)
                else:
                    clean = text
            tokens = super().tokenize(clean, return_word_ids=return_word_ids, **kwargs)
            if found and isinstance(tokens, dict):
                tokens = dict(tokens)
                tokens["_kromoss_resolved"] = found
            return tokens

        @staticmethod
        def _take(tokens):
            if isinstance(tokens, dict) and "_kromoss_resolved" in tokens:
                tokens = dict(tokens)
                return tokens, tokens.pop("_kromoss_resolved")
            return tokens, None

        @staticmethod
        def _apply(cond_list, found):
            return official_store().apply_artist_prefix_to_conditioning(
                cond_list, table, found, mode=mode, strength=strength,
                bias_mapping="linear", length_comp=0.0, ref_tokens=0)

        def encode_from_tokens_scheduled(self, tokens, unprojected=False, add_dict={}, show_pbar=True):
            tokens, found = self._take(tokens)
            cond = super().encode_from_tokens_scheduled(tokens, unprojected=unprojected, add_dict=add_dict, show_pbar=show_pbar)
            return self._apply(cond, found) if found else cond

        def encode_from_tokens(self, tokens, return_pooled=False, return_dict=False):
            tokens, found = self._take(tokens)
            res = super().encode_from_tokens(tokens, return_pooled=return_pooled, return_dict=return_dict)
            if found and return_dict and isinstance(res, dict) and "cond" in res:
                c = self._apply([[res["cond"], {k: v for k, v in res.items() if k != "cond"}]], found)
                out = dict(c[0][1])
                out["cond"] = c[0][0]
                return out
            return res

    return KromossArtistClip(raw)
