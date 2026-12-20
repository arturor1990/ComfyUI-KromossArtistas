# 🎨 Kromoss Artists for ComfyUI

A visual browser for the **Kromoss artist embeddings**, plus a node that applies them, with a cover image for every artist.
Pick an artist by how their style looks, not by guessing names.

![Artist browser](docs/browser.png)

> ## Credits
>
> **The artist list and the artist embeddings are the work of [lodestones](https://huggingface.co/lodestones).**
> lodestones built the artist table (thousands of artists, and it keeps growing), trained the embeddings and wrote the official ComfyUI node:
> **[lodestones/kromoss-artist-embeddings](https://huggingface.co/lodestones/kromoss-artist-embeddings)** (CC BY-NC 4.0, non-commercial),
> for the **[Kromoss](https://huggingface.co/lodestones/Kromoss)** model (Apache 2.0), also by lodestones.
>
> This repository contains **none** of their files or code. It is only a browser and a helper node that use their official node.
> The real work is theirs, so please follow and support lodestones.
>
> The browser is inspired by **[ComfyUI-Lora-Manager](https://github.com/willmiao/ComfyUI-Lora-Manager)** by willmiao,
> and works together with it when it is installed (see [LoRA Manager](#lora-manager-optional)).

---

## What it does

### Artist browser (`/artistas`)

- A grid of every artist in the table, with search, sorting (most popular, A → Z, recently generated, random) and filters
  (with or without a cover, favorites, categories, popularity). Filters can be saved as presets.
- One **cover** per artist plus **examples**, generated in your own ComfyUI queue:
  **⚡ Regenerate** for one artist, **⚡ Generate missing** for many, or **Own prompt** to try your own text.
- Favorites, categories (furry, anime, realistic…), a random artist button, **Copy** `@name` and **➜ Send to workflow**.
- **⟳ Update list** downloads the latest artist table from lodestones' Hugging Face repo.

![Artist view](docs/artist.png)

### Node: 🎨 Kromoss Artists (covers)

![Node](docs/node.png)

- A list of artists, each with its cover, an on/off checkbox and its own strength (`@artist:1.2`).
  A `~` in front of a name turns it off without deleting it.
- Type part of a name in the box and a **search with thumbnails** opens. Use the arrow keys and Enter or Tab to pick one.
- **random**: a different artist on every run, taken from the filter you have in the browser.
- The node writes `@artist` at the start of the prompt, so the artist is saved with the image
  (and with LoRA Manager recipes).
- `@artist` or `by artist` written directly in your prompt also works.
- **🌐 Browser** opens the web browser; the 🔍 on a row opens that artist in it.
- **Right-click a generated image** to save it as the cover or as an example of the artist used.

![Search with thumbnails](docs/picker.png)

### 11 languages

English, Español, Deutsch, Français, Русский, 日本語, 한국어, 简体中文, 繁體中文, العربية, עברית.
The node follows the ComfyUI language. The browser follows it too, and you can change it in **⚙ Settings**.

---

## Installation

### 1. The Kromoss model

You need **[Kromoss](https://huggingface.co/lodestones/Kromoss)** working in ComfyUI. From that repo:

| File | Folder |
|---|---|
| `diffusion_models/kromoss_int8_convrot_OPD-priming.safetensors` | `ComfyUI/models/diffusion_models/` |
| `text_encoders/qwen3.5_9b_bf16.safetensors` | `ComfyUI/models/text_encoders/` |
| `vae/flux2-vae_small.safetensors` | `ComfyUI/models/vae/` |
| `8-steps-dmd2-lora.safetensors` (optional turbo, 8 steps) | `ComfyUI/models/loras/` |

### 2. lodestones' official node

From **[lodestones/kromoss-artist-embeddings](https://huggingface.co/lodestones/kromoss-artist-embeddings)**,
copy the folder `comfyui/kromoss_artist_embeddings` into `ComfyUI/custom_nodes/`
(or unzip `kromoss_artist_embeddings.zip` there).

### 3. This node

```
cd ComfyUI/custom_nodes
git clone https://github.com/arturor1990/ComfyUI-KromossArtistas
```

There are no extra Python requirements.

### 4. The artist table

The table `artist_embeddings_nolora.safetensors` goes in `ComfyUI/models/embeddings/`.
You can download it from [lodestones/kromoss-artist-embeddings](https://huggingface.co/lodestones/kromoss-artist-embeddings),
or open the browser after restarting: if the table is missing it shows a **⬇ Download it from Hugging Face** button.

Restart ComfyUI.

---

## Configuration

Open the browser at `http://127.0.0.1:8188/artistas` (or with the 🎨 button in the ComfyUI top bar, or from **Extensions** in the menu)
and press **⚙ Settings**. These settings are only used to generate covers and examples; your own workflows are not affected.

| Setting | What it is |
|---|---|
| **Prompts** | The prompts used for covers and examples. Add, edit or remove them in the list. Each image takes one at random, with a random seed. Covers only use prompts with a single character. |
| **Examples per click** | How many images **Generate examples** makes. |
| **Negative** | Negative prompt. |
| **Model (UNET)**, **Text encoder**, **VAE** | Your Kromoss files. If one is not found, the browser asks you to pick it here before generating. |
| **Turbo LoRA** / **Turbo strength** | Optional 8-step turbo LoRA. Choose "(no turbo)" to not use it, and raise the steps. |
| **Steps / CFG** | 8 / 1 with the turbo LoRA. |
| **Width × height** | Size of the covers and examples. |
| **Embedding strength** | Strength of the artist embedding. |
| **Max in queue** | How many jobs the browser keeps in the ComfyUI queue at the same time. |
| **Language** | Language of the browser (Auto follows ComfyUI). |

Then press **⚡ Generate missing** to fill in the covers, or **⚡ Regenerate** on a single artist.

---

## Using the node

Put **🎨 Kromoss Artists (covers)** between your CLIP (or LoRA loader) and the text encoders:

```
CLIP ──► [🎨 Kromoss Artists] ──clip──► CLIP Text Encode (positive)
prompt ─►        │             └─clip──► CLIP Text Encode (negative)
                 └──text──► positive prompt
```

- Write artists in the **artists** box (`@tom fischbach, @tail-blazer:1.15`) or pick them with the search.
- Leave the box empty to use only the `@artist` you write in your prompt.
- The **artists** output gives the `@artist` text that was used, if you want to save or show it.

A ready-to-use workflow is in [`example_workflows/`](example_workflows/). It only uses core ComfyUI nodes
(turbo LoRA and an optional normal LoRA loader) and also shows up in ComfyUI's **Templates** browser.

---

## LoRA Manager (optional)

If **[ComfyUI-Lora-Manager](https://github.com/willmiao/ComfyUI-Lora-Manager)** by willmiao is installed:

- covers and examples are saved with its **Save Image** node, so they keep the full metadata;
- LoRA trigger words that start with `@` are protected: the node never mistakes them for an artist;
- because the node writes `@artist` into the prompt, LoRA Manager recipes keep the artist.

Without LoRA Manager everything still works, using this package's own save node.

---

## Files it writes

- `output/kromoss_artistas/`: covers, and `output/kromoss_artistas/ex/`: examples
- `user/kromoss_artistas.json`: favorites, categories, presets, settings and the random filter
- `user/kromoss_artistas_prompts.json`: the prompt used for each image

## License

The code in this repository is MIT.
The Kromoss artist list, the embeddings and the official node are © lodestones, CC BY-NC 4.0:
**no commercial use**, and always credit lodestones.
