# Seedance 2.6 ComfyUI — Custom Nodes

[![Powered by MuAPI](https://img.shields.io/badge/Powered%20by-MuAPI-6366f1?style=flat-square)](https://muapi.ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Status:** Seedance 2.6 is live on [MuAPI](https://muapi.ai/seedance-2.6). Six endpoints cover text-to-video, image-to-video, first and last frame, reference-to-video, video edit and video extend, at 720p, 1080p and 4K with 4–30 second clips and native audio.

ComfyUI custom nodes for the **Seedance 2.6 API** via [MuAPI](https://muapi.ai/seedance-2.6), no GPU required. Get a key at [muapi.ai/access-keys](https://muapi.ai/access-keys).

## Nodes

| Node | Endpoint |
| --- | --- |
| 🔑 Seedance 2.6 API Key | — |
| 🌱 Seedance 2.6 Text-to-Video | `seedance-2.6-intl-text-to-video` |
| 🌱 Seedance 2.6 Image-to-Video | `seedance-2.6-intl-image-to-video` |
| 🌱 Seedance 2.6 First & Last Frame | `seedance-2.6-intl-first-last-frame` |
| 🌱 Seedance 2.6 Reference-to-Video | `seedance-2.6-intl-reference-to-video` |
| 🌱 Seedance 2.6 Video Edit | `seedance-2.6-intl-video-edit` |
| 🌱 Seedance 2.6 Video Extend | `seedance-2.6-intl-video-extend` |
| 🌱 Seedance 2.6 Save Video | — |

Common inputs: `resolution` (`720p`, `1080p`, `4k`), `duration` (4–30 s), `generate_audio` and `seed`. Text-to-video and reference-to-video also take `aspect_ratio` (16:9, 9:16, 1:1, 4:3, 3:4, 21:9). Video Edit keeps the source clip's length (no `duration`); Video Extend's `duration` is the length of the new footage. Reference-to-video accepts up to 10 images, 5 videos and 5 audio clips; refer to them in the prompt as `@Image1`, `@Video1`, `@Audio1`.

The nodes call the Intl route by default. The standard route (`seedance-2.6-<mode>`) and the Spicy route (`seedance-2.6-spicy-<mode>`, relaxed moderation, same six modes and parameters) are available by overriding the endpoint IDs below, for example `SEEDANCE26_T2V_ENDPOINT=seedance-2.6-spicy-text-to-video`.

Endpoint IDs can be overridden with `SEEDANCE26_T2V_ENDPOINT`, `SEEDANCE26_I2V_ENDPOINT`, `SEEDANCE26_FLF_ENDPOINT`, `SEEDANCE26_REF_ENDPOINT`, `SEEDANCE26_EDIT_ENDPOINT` and `SEEDANCE26_EXTEND_ENDPOINT`.

## Pricing

Billed per second of output video.

| Resolution | No reference video | With reference / source video |
| --- | --- | --- |
| 720p | ~~$0.38/s~~ **$0.361/s** | ~~$0.23/s~~ **$0.2185/s** |
| 1080p | ~~$0.95/s~~ **$0.9025/s** | ~~$0.575/s~~ **$0.54625/s** |
| 4K | ~~$1.52/s~~ **$1.444/s** | ~~$0.92/s~~ **$0.874/s** |

Standard and Intl endpoints carry a standing **5% off** (list price shown struck through). Seedance 2.6 Spicy is priced at list x1.15 with no discount: [muapi.ai/seedance-2.6-spicy](https://muapi.ai/seedance-2.6-spicy).

With reference or source video (reference-to-video with videos, video edit, video extend), the lower rate applies to both the billed reference footage and the output. Each clip counts at least 2 seconds, the total is rounded up and capped at 30 seconds, and billed input is at least two thirds of the output duration. Reference images and audio add no charge. See [muapi.ai/seedance-2.6](https://muapi.ai/seedance-2.6) for details.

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

- [Seedance 2.6 on MuAPI](https://muapi.ai/seedance-2.6) — landing page, endpoints and pricing
- [Seedance 2.6 Spicy on MuAPI](https://muapi.ai/seedance-2.6-spicy) — relaxed-moderation tier, same six modes
- [MuAPI video generation guide](https://muapi.ai/docs/video-generation) — shared async workflow
- [MuAPI API keys](https://muapi.ai/access-keys) — create a key
- [Seedance-2.6-API](https://github.com/Anil-matcha/Seedance-2.6-API) — Python guide
- [seedance-2.6-mcp](https://github.com/Anil-matcha/seedance-2.6-mcp) — MCP server
- [seedance-2.6-comfyui](https://github.com/Anil-matcha/seedance-2.6-comfyui) — ComfyUI nodes
- [n8n-nodes-seedance26](https://github.com/Anil-matcha/n8n-nodes-seedance26) — n8n node
- [Seedance-3-API](https://github.com/Anil-matcha/Seedance-3-API) — Seedance 3 project
- [awesome-seedance-2.5-api-prompts](https://github.com/Anil-matcha/awesome-seedance-2.5-api-prompts) — Seedance 2.5 prompts
- [awesome-ai-video-models](https://github.com/Anil-matcha/awesome-ai-video-models) — video model hub

<sub>Keywords: Seedance 2.6 ComfyUI, Seedance 2.6 API, Seedance 2.6 custom nodes, Seedance 2.6 4K, Seedance 2.6 workflow.</sub>

> ⚠️ Output must comply with MuAPI's and the underlying provider's terms and applicable law.

## License

MIT. See [LICENSE](LICENSE).
