# 🎨 Kromoss Artists for ComfyUI

*[Español abajo](#español)*

A LoRA-Manager-style browser for the **Kromoss artist embeddings**, plus a node that applies them with covers.

> **All the credit for the artist embeddings goes to [lodestones](https://huggingface.co/lodestones).**
> The embeddings, the training and the official ComfyUI node are their work:
> **[lodestones/kromoss-artist-embeddings](https://huggingface.co/lodestones/kromoss-artist-embeddings)** (CC BY-NC 4.0, non-commercial)
> for the **[Kromoss](https://huggingface.co/lodestones/Kromoss)** model (Apache 2.0).
> This repository contains **none** of their files or code: it is only a browser and helper node built on top of their official node.
> Please support and follow lodestones.

## What it does

- **Artist browser** at `http://<your-comfy>/artistas` (also a 🎨 button in the ComfyUI top bar):
  - grid of every artist in the table, search, filters (with/without cover, favorites, categories, popularity), presets;
  - one cover per artist plus examples, generated in your ComfyUI queue (**⚡ Generate**, **⚡ Generate missing**, your own prompt);
  - favorites and categories (furry, anime, …), random artist, copy `@name`, **➜ Send to workflow**;
  - **⟳ Update list**: downloads the latest artist table from Hugging Face (it grows every day).
- **Node "🎨 Kromoss Artists (covers)"**:
  - list of artists with their covers, on/off checkbox and strength per artist (`@artist:1.2`);
  - search box with thumbnails (type part of a name);
  - **random** mode: a different artist on every run, taken from the current filter of the browser;
  - writes `@artist` at the start of the prompt, so the artist is saved with the image/recipe (e.g. LoRA Manager recipes);
  - `@artist` / `by artist` written directly in the prompt also works.
- **Right-click on an image** → save it as the cover or an example of the artist used.
- 11 languages: English, Español, Deutsch, Français, Русский, 日本語, 한국어, 简体中文, 繁體中文, العربية, עברית
  (follows the ComfyUI language; can be changed in the browser ⚙ Settings).

## Requirements

1. **ComfyUI** with the **Kromoss** model (MOSS Image) working.
2. The official node by lodestones, **`kromoss_artist_embeddings`**: copy the folder `comfyui/kromoss_artist_embeddings` of
   [lodestones/kromoss-artist-embeddings](https://huggingface.co/lodestones/kromoss-artist-embeddings) into `ComfyUI/custom_nodes/` (or unzip `kromoss_artist_embeddings.zip` there).
3. The artist table **`artist_embeddings_nolora.safetensors`** in `ComfyUI/models/embeddings/`.
   You can download it from the same Hugging Face repo, or just open `/artistas` and press **⬇ Download it from Hugging Face**.
4. Optional: [ComfyUI-Lora-Manager](https://github.com/willmiao/ComfyUI-Lora-Manager). If it is installed its save node is used; otherwise this package's own save node is used.

## Install

```
cd ComfyUI/custom_nodes
git clone https://github.com/arturor1990/ComfyUI-KromossArtistas
```

Restart ComfyUI, then open `http://<your-comfy>/artistas` and choose your models in **⚙ Settings** (UNET, text encoder, VAE, optional turbo LoRA).

## Using the node

Put **🎨 Kromoss Artists (covers)** between your CLIP/LoRA loader and the text encoders:

```
CLIP ──► [🎨 Kromoss Artists] ──clip──► CLIP Text Encode (positive)
prompt ─►        │            └─clip──► CLIP Text Encode (negative)
                 └──text──► positive text
```

Leave the list empty to use only the `@artist` you write in the prompt.

A ready-to-use workflow (plain ComfyUI nodes, turbo LoRA, optional LoRA loader) is in
[`example_workflows/`](example_workflows/); it also shows up in ComfyUI's template browser.

## Files it writes

- `output/kromoss_artistas/` covers and `output/kromoss_artistas/ex/` examples
- `user/kromoss_artistas.json` favorites, categories, presets, settings and the random filter
- `user/kromoss_artistas_prompts.json` the prompt used for each image

## License

The code in this repository is MIT. The Kromoss artist embeddings and the official node are © lodestones, CC BY-NC 4.0: **no commercial use**, and give them credit.

---

## Español

Un explorador tipo LoRA Manager para los **embeddings de artistas de Kromoss**, más un nodo que los aplica con portadas.

> **Todo el crédito de los embeddings de artistas es de [lodestones](https://huggingface.co/lodestones).**
> Los embeddings, el entrenamiento y el nodo oficial de ComfyUI son trabajo suyo:
> **[lodestones/kromoss-artist-embeddings](https://huggingface.co/lodestones/kromoss-artist-embeddings)** (CC BY-NC 4.0, sin uso comercial)
> para el modelo **[Kromoss](https://huggingface.co/lodestones/Kromoss)** (Apache 2.0).
> Este repositorio **no** incluye ninguno de sus archivos ni su código: solo es un explorador y un nodo de ayuda que usa su nodo oficial.
> Apoya y sigue a lodestones.

### Qué hace

- **Explorador de artistas** en `http://<tu-comfy>/artistas` (también un botón 🎨 en la barra de ComfyUI):
  - cuadrícula con todos los artistas de la tabla, buscador, filtros (con/sin portada, favoritos, categorías, popularidad) y preajustes;
  - una portada por artista más ejemplos, generados en tu cola de ComfyUI (**⚡ Generar**, **⚡ Generar pendientes**, prompt propio);
  - favoritos y categorías (furry, anime…), artista al azar, copiar `@nombre`, **➜ Enviar al flujo**;
  - **⟳ Actualizar lista**: baja la última tabla de artistas de Hugging Face (crece cada día).
- **Nodo "🎨 Artistas Kromoss (portadas)"**:
  - lista de artistas con su portada, casilla para activar/desactivar y fuerza por artista (`@artista:1.2`);
  - buscador con miniaturas (escribe parte del nombre);
  - modo **al azar**: un artista distinto en cada ejecución, del filtro que tengas en el explorador;
  - pone `@artista` al principio del prompt, así el artista queda guardado con la imagen/receta (por ejemplo, recetas de LoRA Manager);
  - también sirve escribir `@artista` / `by artista` directamente en el prompt.
- **Clic derecho en una imagen** → guardarla como portada o ejemplo del artista usado.
- 11 idiomas: English, Español, Deutsch, Français, Русский, 日本語, 한국어, 简体中文, 繁體中文, العربية, עברית
  (sigue el idioma de ComfyUI; se cambia en ⚙ Ajustes del explorador).

### Requisitos

1. **ComfyUI** con el modelo **Kromoss** (MOSS Image) funcionando.
2. El nodo oficial de lodestones, **`kromoss_artist_embeddings`**: copia la carpeta `comfyui/kromoss_artist_embeddings` de
   [lodestones/kromoss-artist-embeddings](https://huggingface.co/lodestones/kromoss-artist-embeddings) a `ComfyUI/custom_nodes/` (o descomprime ahí `kromoss_artist_embeddings.zip`).
3. La tabla de artistas **`artist_embeddings_nolora.safetensors`** en `ComfyUI/models/embeddings/`.
   Puedes bajarla del mismo repo de Hugging Face, o abrir `/artistas` y pulsar **⬇ Bajarla de Hugging Face**.
4. Opcional: [ComfyUI-Lora-Manager](https://github.com/willmiao/ComfyUI-Lora-Manager). Si está instalado se usa su nodo de guardado; si no, el de este paquete.

### Instalación

```
cd ComfyUI/custom_nodes
git clone https://github.com/arturor1990/ComfyUI-KromossArtistas
```

Reinicia ComfyUI, abre `http://<tu-comfy>/artistas` y elige tus modelos en **⚙ Ajustes** (UNET, text encoder, VAE y, si quieres, el LoRA turbo).

En [`example_workflows/`](example_workflows/) hay un flujo listo (nodos normales de ComfyUI, LoRA turbo y cargador de LoRA opcional); también aparece en las plantillas de ComfyUI.

### Licencia

El código de este repositorio es MIT. Los embeddings de artistas de Kromoss y el nodo oficial son © lodestones, CC BY-NC 4.0: **sin uso comercial** y dando crédito.
