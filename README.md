# Seedance 2.6 ComfyUI — Custom Nodes

[![Powered by MuAPI](https://img.shields.io/badge/Powered%20by-MuAPI-6366f1?style=flat-square)](https://muapi.ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> ⚠️ **Status (December 11, 2026): Seedance 2.6 is not released.** ByteDance has not officially announced it, and there is no public API, release date or pricing. Reported-but-unconfirmed specs (from a [Renoise announcement](https://renoise.ai/models/seedance-2-6)): single takes up to 45 seconds and up to 70 reference inputs. The `seedance-2.6-*` endpoint IDs in this project are **placeholders** and will not work until MuAPI adds them. Today you can use the live Seedance 2.5 endpoints by overriding the endpoint IDs (below). Track status at [muapi.ai/seedance-2.6](https://muapi.ai/seedance-2.6).

ComfyUI custom nodes for the **Seedance 2.6 API** via [MuAPI](https://muapi.ai/seedance-2.6): text-to-video, image-to-video and reference-to-video with no GPU. Get a key at [muapi.ai/access-keys](https://muapi.ai/access-keys).

## Nodes

| Node | Endpoint (placeholder) |
| --- | --- |
| 🔑 Seedance 2.6 API Key | — |
| 🌱 Seedance 2.6 Text-to-Video | `seedance-2.6-text-to-video` |
| 🌱 Seedance 2.6 Image-to-Video | `seedance-2.6-image-to-video` |
| 🌱 Seedance 2.6 Reference-to-Video | `seedance-2.6-reference-to-video` |
| 🌱 Seedance 2.6 Save Video | — |

Endpoint IDs are set with `SEEDANCE26_T2V_ENDPOINT`, `SEEDANCE26_I2V_ENDPOINT` and `SEEDANCE26_REF_ENDPOINT`. Defaults are the placeholder `seedance-2.6-*` IDs; point them at `seedance-2.5-text-to-video` / `seedance-2.5-image-to-video` to use the live model today.

## Installation

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/Anil-matcha/seedance-2.6-comfyui.git
pip install -r seedance-2.6-comfyui/requirements.txt
```

Restart ComfyUI and load `Seedance26_T2V_Example.json` via **File → Load**.

## API key

Use the **🔑 Seedance 2.6 API Key** node, set `MUAPI_API_KEY`, or configure the MuAPI CLI (`~/.muapi/config.json`).

## Requirements

Python 3.8+, `requests`, `Pillow`, `numpy`, `opencv-python`. ComfyUI supplies PyTorch.

## Related projects

- [Seedance 2.6 on MuAPI](https://muapi.ai/seedance-2.6) — landing page and launch status
- [MuAPI video generation guide](https://muapi.ai/docs/video-generation) — shared async workflow
- [MuAPI API keys](https://muapi.ai/access-keys) — create a key
- [Seedance-2.6-API](https://github.com/Anil-matcha/Seedance-2.6-API) — Python guide
- [seedance-2.6-mcp](https://github.com/Anil-matcha/seedance-2.6-mcp) — MCP server
- [seedance-2.6-comfyui](https://github.com/Anil-matcha/seedance-2.6-comfyui) — ComfyUI nodes
- [n8n-nodes-seedance26](https://github.com/Anil-matcha/n8n-nodes-seedance26) — n8n node
- [Seedance-3-API](https://github.com/Anil-matcha/Seedance-3-API) — Seedance 3 project
- [awesome-seedance-2.5-api-prompts](https://github.com/Anil-matcha/awesome-seedance-2.5-api-prompts) — Seedance 2.5 prompts
- [awesome-ai-video-models](https://github.com/Anil-matcha/awesome-ai-video-models) — video model hub

<sub>Keywords: Seedance 2.6 ComfyUI, Seedance 2.6 API, Seedance 2.6 custom nodes, Seedance 2.6 workflow.</sub>

> ⚠️ Output must comply with MuAPI's and the underlying provider's terms and applicable law.

## License

MIT. See [LICENSE](LICENSE).
