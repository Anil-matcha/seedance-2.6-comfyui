"""ComfyUI nodes for the Seedance 2.6 API (Intl route).

The nodes call MuAPI directly, so this custom node pack has no dependency on a
Python SDK. Endpoints exposed:

* seedance-2.6-intl-text-to-video
* seedance-2.6-intl-image-to-video
* seedance-2.6-intl-first-last-frame
* seedance-2.6-intl-reference-to-video (image, video and audio references)
* seedance-2.6-intl-video-edit
* seedance-2.6-intl-video-extend

Outputs are 720p, 1080p or 4k, 4-30 seconds. Endpoint IDs can be overridden with
SEEDANCE26_T2V_ENDPOINT, SEEDANCE26_I2V_ENDPOINT, SEEDANCE26_FLF_ENDPOINT,
SEEDANCE26_REF_ENDPOINT, SEEDANCE26_EDIT_ENDPOINT and SEEDANCE26_EXTEND_ENDPOINT.
Use seedance-2.6-<mode> for the standard route or seedance-2.6-spicy-<mode> for Spicy.
"""

import io
import json
import mimetypes
import os
import tempfile
import time

import numpy as np
import requests
import torch
from PIL import Image


BASE_URL = os.getenv("SEEDANCE26_API_BASE_URL", "https://api.muapi.ai/api/v1")
POLL_INTERVAL = 5
MAX_WAIT = 1800

VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v")
AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus")

_NONE_CHOICE = "(none)"
_ASPECT_RATIOS = ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"]
_RESOLUTIONS = ["720p", "1080p", "4k"]


def _input_directory():
    try:
        import folder_paths

        return folder_paths.get_input_directory()
    except Exception:
        return None


def _list_input_files(extensions):
    """Return ComfyUI input files suitable for a dropdown widget."""
    input_dir = _input_directory()
    if not input_dir or not os.path.isdir(input_dir):
        return [_NONE_CHOICE]
    try:
        names = [
            name
            for name in os.listdir(input_dir)
            if os.path.isfile(os.path.join(input_dir, name))
            and name.lower().endswith(extensions)
        ]
    except OSError:
        return [_NONE_CHOICE]
    return [_NONE_CHOICE] + sorted(names)


def _load_api_key(api_key_input=""):
    """Resolve a key from the node, environment, or MuAPI CLI config."""
    if api_key_input and str(api_key_input).strip():
        return str(api_key_input).strip()

    for env_name in ("MUAPI_API_KEY", "SEEDANCE26_API_KEY"):
        value = os.getenv(env_name, "").strip()
        if value:
            return value

    config_path = os.path.expanduser("~/.muapi/config.json")
    if os.path.isfile(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as handle:
                config = json.load(handle)
            value = config.get("api_key") or config.get("MUAPI_API_KEY") or ""
            if str(value).strip():
                return str(value).strip()
        except (OSError, ValueError, TypeError):
            pass

    raise RuntimeError(
        "No MuAPI key found. Paste one into the API Key node, set MUAPI_API_KEY, "
        "or run `muapi auth configure --api-key YOUR_KEY`."
    )


def _api_url(endpoint):
    return f"{BASE_URL.rstrip('/')}/{endpoint.lstrip('/')}"


def _check_response(response):
    if response.status_code == 401:
        raise RuntimeError("MuAPI authentication failed. Check the API key.")
    if response.status_code == 402:
        raise RuntimeError("MuAPI rejected the request because the account lacks credits.")
    if response.status_code == 429:
        raise RuntimeError("MuAPI rate limit reached. Retry the workflow later.")
    if response.ok:
        return

    try:
        detail = response.json()
    except ValueError:
        detail = response.text[:500]
    raise RuntimeError(f"MuAPI HTTP {response.status_code}: {detail}")


def _submit(api_key, endpoint, payload):
    try:
        response = requests.post(
            _api_url(endpoint),
            headers={"x-api-key": api_key, "Content-Type": "application/json"},
            json=payload,
            timeout=120,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"Could not submit the MuAPI request: {exc}") from exc

    _check_response(response)
    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError("MuAPI returned a non-JSON submission response.") from exc

    request_id = data.get("request_id") or data.get("id")
    if not request_id:
        raise RuntimeError(f"MuAPI submission did not include request_id: {data}")
    return str(request_id)


def _poll(api_key, request_id):
    deadline = time.time() + MAX_WAIT
    while time.time() < deadline:
        try:
            response = requests.get(
                _api_url(f"predictions/{request_id}/result"),
                headers={"x-api-key": api_key},
                timeout=60,
            )
        except requests.RequestException as exc:
            raise RuntimeError(f"Could not poll MuAPI request {request_id}: {exc}") from exc

        _check_response(response)
        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError("MuAPI returned a non-JSON polling response.") from exc

        status = str(data.get("status", "")).strip().lower()
        print(f"[Seedance 2.6] {status or 'unknown'} — {request_id}")
        if status in {"completed", "complete", "succeeded", "success", "done"}:
            return data
        if status in {"failed", "failure", "error", "cancelled", "canceled"}:
            error = data.get("error") or data.get("message") or data
            raise RuntimeError(f"Seedance 2.6 generation failed: {error}")

        time.sleep(POLL_INTERVAL)

    raise RuntimeError(f"Timed out waiting for Seedance 2.6 request {request_id}.")


def _output_value(value):
    if isinstance(value, str) and value.strip():
        return value.strip()
    if isinstance(value, dict):
        for key in ("url", "video_url", "image_url", "file_url", "output"):
            found = _output_value(value.get(key))
            if found:
                return found
    if isinstance(value, (list, tuple)):
        for item in value:
            found = _output_value(item)
            if found:
                return found
    return None


def _output_url(result):
    for key in ("outputs", "output", "video_url", "url", "file_url"):
        found = _output_value(result.get(key))
        if found:
            return found
    raise RuntimeError(f"MuAPI result did not contain an output URL: {result}")


def _image_url(result):
    for key in ("outputs", "output", "image_url", "sheet_url", "url", "file_url"):
        found = _output_value(result.get(key))
        if found:
            return found
    raise RuntimeError(f"MuAPI result did not contain an image URL: {result}")


def _download_image(url):
    try:
        response = requests.get(url, timeout=120)
        response.raise_for_status()
        image = Image.open(io.BytesIO(response.content)).convert("RGB")
        array = np.asarray(image).astype(np.float32) / 255.0
        return torch.from_numpy(array).unsqueeze(0)
    except (OSError, ValueError, requests.RequestException) as exc:
        raise RuntimeError(f"Could not download image output: {exc}") from exc


def _first_frame(video_url):
    """Download the generated video and return its first frame as IMAGE."""
    temp_path = None
    try:
        import cv2

        response = requests.get(video_url, timeout=180, stream=True)
        response.raise_for_status()
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as handle:
            temp_path = handle.name
            for chunk in response.iter_content(1024 * 32):
                if chunk:
                    handle.write(chunk)

        capture = cv2.VideoCapture(temp_path)
        ok, frame = capture.read()
        capture.release()
        if not ok:
            raise RuntimeError("the downloaded video had no readable first frame")
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        return torch.from_numpy(rgb).unsqueeze(0)
    except Exception as exc:
        print(f"[Seedance 2.6] Could not decode first frame: {exc}")
        return torch.zeros(1, 64, 64, 3)
    finally:
        if temp_path:
            try:
                os.remove(temp_path)
            except OSError:
                pass


def _image_bytes(image_tensor):
    if image_tensor is None:
        raise ValueError("An image input is required.")
    tensor = image_tensor.detach() if hasattr(image_tensor, "detach") else image_tensor
    if getattr(tensor, "dim", lambda: 0)() == 4:
        tensor = tensor[0]
    array = tensor.cpu().numpy() if hasattr(tensor, "cpu") else np.asarray(tensor)
    if array.ndim != 3:
        raise ValueError("Expected a ComfyUI IMAGE tensor with shape [H, W, C].")
    array = array.astype(np.float32)
    if array.size and float(np.max(array)) > 1.0:
        array /= 255.0
    if array.shape[-1] == 1:
        array = np.repeat(array, 3, axis=-1)
    if array.shape[-1] < 3:
        raise ValueError("The image input must have at least one color channel.")
    array = np.clip(array[..., :3], 0.0, 1.0)
    buffer = io.BytesIO()
    Image.fromarray((array * 255.0).round().astype(np.uint8), "RGB").save(
        buffer, format="JPEG", quality=95
    )
    buffer.seek(0)
    return buffer


def _upload_image(api_key, image_tensor):
    buffer = _image_bytes(image_tensor)
    try:
        response = requests.post(
            _api_url("upload_file"),
            headers={"x-api-key": api_key},
            files={"file": ("image.jpg", buffer, "image/jpeg")},
            timeout=180,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"Could not upload image to MuAPI: {exc}") from exc
    _check_response(response)
    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError("MuAPI returned a non-JSON image upload response.") from exc
    url = _output_value(data)
    if not url:
        raise RuntimeError(f"MuAPI image upload did not return a URL: {data}")
    return url


def _resolve_media_ref(api_key, reference, kind):
    """Resolve a URL or local ComfyUI/input path to a remote URL."""
    import pathlib

    if not reference or not str(reference).strip() or reference == _NONE_CHOICE:
        return None
    reference = str(reference).strip().strip('"').strip("'")
    if reference.lower().startswith(("http://", "https://")):
        return reference

    path = pathlib.Path(os.path.expanduser(reference))
    if not path.is_file():
        input_dir = _input_directory()
        if input_dir:
            candidate = pathlib.Path(input_dir) / reference
            if candidate.is_file():
                path = candidate
    if not path.is_file():
        raise RuntimeError(
            f"{kind.title()} reference not found: {reference!r}. Use an http(s) URL, "
            "an absolute path, or a file in ComfyUI/input."
        )

    mime = mimetypes.guess_type(path.name)[0]
    if not mime:
        mime = "video/mp4" if kind == "video" else "audio/mpeg"
    try:
        with path.open("rb") as handle:
            response = requests.post(
                _api_url("upload_file"),
                headers={"x-api-key": api_key},
                files={"file": (path.name, handle, mime)},
                timeout=600,
            )
    except requests.RequestException as exc:
        raise RuntimeError(f"Could not upload {kind} reference: {exc}") from exc
    _check_response(response)
    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError(f"MuAPI returned a non-JSON {kind} upload response.") from exc
    url = _output_value(data)
    if not url:
        raise RuntimeError(f"MuAPI {kind} upload did not return a URL: {data}")
    return url


_ENDPOINTS = {
    "t2v": os.getenv("SEEDANCE26_T2V_ENDPOINT", "seedance-2.6-intl-text-to-video"),
    "i2v": os.getenv("SEEDANCE26_I2V_ENDPOINT", "seedance-2.6-intl-image-to-video"),
    "flf": os.getenv("SEEDANCE26_FLF_ENDPOINT", "seedance-2.6-intl-first-last-frame"),
    "ref": os.getenv("SEEDANCE26_REF_ENDPOINT", "seedance-2.6-intl-reference-to-video"),
    "edit": os.getenv("SEEDANCE26_EDIT_ENDPOINT", "seedance-2.6-intl-video-edit"),
    "extend": os.getenv("SEEDANCE26_EXTEND_ENDPOINT", "seedance-2.6-intl-video-extend"),
}


def _options(resolution, generate_audio, seed, duration=None, aspect_ratio=None):
    """Shared Seedance 2.6 options (resolution 720p/1080p/4k, duration 4-30)."""
    payload = {"resolution": resolution, "generate_audio": bool(generate_audio)}
    if duration is not None:
        payload["duration"] = int(duration)
    if aspect_ratio:
        payload["aspect_ratio"] = aspect_ratio
    if seed is not None and int(seed) >= 0:
        payload["seed"] = int(seed)
    return payload


def _common_inputs(duration=True, aspect_ratio=True):
    inputs = {"resolution": (_RESOLUTIONS, {"default": "720p"})}
    if aspect_ratio:
        inputs["aspect_ratio"] = (_ASPECT_RATIOS, {"default": "16:9"})
    if duration:
        inputs["duration"] = ("INT", {"default": 5, "min": 4, "max": 30, "step": 1})
    inputs["generate_audio"] = ("BOOLEAN", {"default": True})
    inputs["seed"] = ("INT", {"default": -1, "min": -1, "max": 2147483647})
    return inputs


def _prompt_input(default):
    return {"prompt": ("STRING", {"multiline": True, "default": default})}


_API_KEY_OPTIONAL = {"api_key": ("STRING", {"multiline": False, "default": ""})}
_RETURNS = ("STRING", "IMAGE", "STRING")
_RETURN_NAMES = ("video_url", "first_frame", "request_id")
_CATEGORY = "🌱 Seedance 2.6"


def _media_inputs(optional, kind, choices, count):
    for index in range(1, count + 1):
        optional[f"{kind}_file_{index}"] = (
            choices,
            {"default": _NONE_CHOICE, "tooltip": "Select a file in ComfyUI/input, or use the URL/path field."},
        )
        optional[f"{kind}_url_{index}"] = (
            "STRING",
            {"multiline": False, "default": "", "tooltip": "URL or local path override."},
        )


def _collect_media(key, kwargs, kind, count):
    urls = []
    for index in range(1, count + 1):
        selected = kwargs.get(f"{kind}_file_{index}", _NONE_CHOICE)
        override = kwargs.get(f"{kind}_url_{index}", "")
        reference = selected if selected and selected != _NONE_CHOICE else override
        resolved = _resolve_media_ref(key, reference, kind)
        if resolved:
            urls.append(resolved)
    return urls


class _Seedance26GenerationNode:
    RETURN_TYPES = _RETURNS
    RETURN_NAMES = _RETURN_NAMES
    FUNCTION = "run"
    CATEGORY = _CATEGORY

    def _complete(self, api_key, endpoint, payload, label):
        print(f"[{label}] Submitting to {endpoint}...")
        request_id = _submit(api_key, endpoint, payload)
        result = _poll(api_key, request_id)
        video_url = _output_url(result)
        print(f"[{label}] Done — request_id={request_id}")
        return video_url, _first_frame(video_url), request_id


class Seedance26ApiKey:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "api_key": (
                    "STRING",
                    {
                        "multiline": False,
                        "default": "",
                        "tooltip": "MuAPI key. Get one at muapi.ai → Dashboard → API Keys.",
                    },
                )
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("api_key",)
    FUNCTION = "run"
    CATEGORY = _CATEGORY

    def run(self, api_key):
        return (_load_api_key(api_key),)


class Seedance26TextToVideo(_Seedance26GenerationNode):
    @classmethod
    def INPUT_TYPES(cls):
        required = _prompt_input("A cinematic aerial shot of a futuristic city at dusk, volumetric lighting")
        required.update(_common_inputs())
        return {"required": required, "optional": dict(_API_KEY_OPTIONAL)}

    def run(self, prompt, resolution, aspect_ratio, duration, generate_audio, seed, api_key=""):
        payload = {
            "prompt": (prompt or "").strip(),
            **_options(resolution, generate_audio, seed, duration, aspect_ratio),
        }
        return self._complete(_load_api_key(api_key), _ENDPOINTS["t2v"], payload, "Seedance 2.6 T2V")


class Seedance26ImageToVideo(_Seedance26GenerationNode):
    @classmethod
    def INPUT_TYPES(cls):
        required = _prompt_input("Animate the scene with gentle cinematic camera movement")
        required.update(_common_inputs(aspect_ratio=False))
        optional = dict(_API_KEY_OPTIONAL)
        optional["image"] = ("IMAGE",)
        return {"required": required, "optional": optional}

    def run(self, prompt, resolution, duration, generate_audio, seed, api_key="", image=None):
        if image is None:
            raise ValueError("Connect one IMAGE to the Seedance 2.6 Image-to-Video node.")
        key = _load_api_key(api_key)
        payload = {
            "prompt": (prompt or "").strip(),
            "image_url": _upload_image(key, image),
            **_options(resolution, generate_audio, seed, duration),
        }
        return self._complete(key, _ENDPOINTS["i2v"], payload, "Seedance 2.6 I2V")


class Seedance26FirstLastFrame(_Seedance26GenerationNode):
    @classmethod
    def INPUT_TYPES(cls):
        required = _prompt_input("A smooth cinematic transition from the first frame to the last frame")
        required.update(_common_inputs(aspect_ratio=False))
        optional = dict(_API_KEY_OPTIONAL)
        optional["first_frame"] = ("IMAGE",)
        optional["last_frame"] = ("IMAGE",)
        return {"required": required, "optional": optional}

    def run(self, prompt, resolution, duration, generate_audio, seed, api_key="", first_frame=None, last_frame=None):
        if first_frame is None or last_frame is None:
            raise ValueError("Connect both a first_frame and a last_frame IMAGE.")
        key = _load_api_key(api_key)
        payload = {
            "prompt": (prompt or "").strip(),
            "images_list": [_upload_image(key, first_frame), _upload_image(key, last_frame)],
            **_options(resolution, generate_audio, seed, duration),
        }
        return self._complete(key, _ENDPOINTS["flf"], payload, "Seedance 2.6 First-Last")


class Seedance26ReferenceToVideo(_Seedance26GenerationNode):
    @classmethod
    def INPUT_TYPES(cls):
        required = _prompt_input("A dramatic cinematic scene matching the reference media. Use @Image1, @Video1, @Audio1 to refer to references in order.")
        required.update(_common_inputs())
        optional = dict(_API_KEY_OPTIONAL)
        for index in range(1, 11):
            optional[f"image_{index}"] = ("IMAGE",)
        _media_inputs(optional, "video", _list_input_files(VIDEO_EXTS), 5)
        _media_inputs(optional, "audio", _list_input_files(AUDIO_EXTS), 5)
        return {"required": required, "optional": optional}

    def run(self, prompt, resolution, aspect_ratio, duration, generate_audio, seed, api_key="", **kwargs):
        key = _load_api_key(api_key)
        images_list = []
        for index in range(1, 11):
            image = kwargs.get(f"image_{index}")
            if image is not None:
                print(f"[Seedance 2.6 Reference] Uploading image {index}...")
                images_list.append(_upload_image(key, image))
        videos_list = _collect_media(key, kwargs, "video", 5)
        audios_list = _collect_media(key, kwargs, "audio", 5)
        if not (images_list or videos_list or audios_list):
            raise ValueError("Provide at least one image, video or audio reference.")

        payload = {
            "prompt": (prompt or "").strip(),
            **_options(resolution, generate_audio, seed, duration, aspect_ratio),
        }
        if images_list:
            payload["images_list"] = images_list
        if videos_list:
            payload["videos_list"] = videos_list
        if audios_list:
            payload["audios_list"] = audios_list
        print(
            "[Seedance 2.6 Reference] Submitting "
            f"({len(images_list)} image(s), {len(videos_list)} video(s), {len(audios_list)} audio(s))..."
        )
        return self._complete(key, _ENDPOINTS["ref"], payload, "Seedance 2.6 Reference")


class Seedance26VideoEdit(_Seedance26GenerationNode):
    @classmethod
    def INPUT_TYPES(cls):
        required = _prompt_input("Change the scene to golden hour with warm light and light fog")
        required.update(_common_inputs(duration=False, aspect_ratio=False))
        optional = dict(_API_KEY_OPTIONAL)
        _media_inputs(optional, "video", _list_input_files(VIDEO_EXTS), 1)
        for index in range(1, 11):
            optional[f"image_{index}"] = ("IMAGE",)
        _media_inputs(optional, "audio", _list_input_files(AUDIO_EXTS), 5)
        return {"required": required, "optional": optional}

    def run(self, prompt, resolution, generate_audio, seed, api_key="", **kwargs):
        key = _load_api_key(api_key)
        videos = _collect_media(key, kwargs, "video", 1)
        if not videos:
            raise ValueError("Select or enter the video to edit (video_file_1 or video_url_1).")
        images_list = [
            _upload_image(key, kwargs[f"image_{i}"]) for i in range(1, 11) if kwargs.get(f"image_{i}") is not None
        ]
        audios_list = _collect_media(key, kwargs, "audio", 5)
        # The output keeps the source clip's length, so no duration is sent.
        payload = {"prompt": (prompt or "").strip(), "video_url": videos[0], **_options(resolution, generate_audio, seed)}
        if images_list:
            payload["images_list"] = images_list
        if audios_list:
            payload["audios_list"] = audios_list
        return self._complete(key, _ENDPOINTS["edit"], payload, "Seedance 2.6 Edit")


class Seedance26VideoExtend(_Seedance26GenerationNode):
    @classmethod
    def INPUT_TYPES(cls):
        required = _prompt_input("Continue the shot forward with the same camera movement and mood")
        required.update(_common_inputs(aspect_ratio=False))
        optional = dict(_API_KEY_OPTIONAL)
        _media_inputs(optional, "video", _list_input_files(VIDEO_EXTS), 1)
        return {"required": required, "optional": optional}

    def run(self, prompt, resolution, duration, generate_audio, seed, api_key="", **kwargs):
        key = _load_api_key(api_key)
        videos = _collect_media(key, kwargs, "video", 1)
        if not videos:
            raise ValueError("Select or enter the video to extend (video_file_1 or video_url_1).")
        # duration is the length of the NEW footage appended after the source clip.
        payload = {
            "prompt": (prompt or "").strip(),
            "video_url": videos[0],
            **_options(resolution, generate_audio, seed, duration),
        }
        return self._complete(key, _ENDPOINTS["extend"], payload, "Seedance 2.6 Extend")


NODE_CLASS_MAPPINGS = {
    "Seedance26ApiKey": Seedance26ApiKey,
    "Seedance26TextToVideo": Seedance26TextToVideo,
    "Seedance26ImageToVideo": Seedance26ImageToVideo,
    "Seedance26FirstLastFrame": Seedance26FirstLastFrame,
    "Seedance26ReferenceToVideo": Seedance26ReferenceToVideo,
    "Seedance26VideoEdit": Seedance26VideoEdit,
    "Seedance26VideoExtend": Seedance26VideoExtend,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Seedance26ApiKey": "🔑 Seedance 2.6 API Key",
    "Seedance26TextToVideo": "🌱 Seedance 2.6 Text-to-Video",
    "Seedance26ImageToVideo": "🌱 Seedance 2.6 Image-to-Video",
    "Seedance26FirstLastFrame": "🌱 Seedance 2.6 First & Last Frame",
    "Seedance26ReferenceToVideo": "🌱 Seedance 2.6 Reference-to-Video",
    "Seedance26VideoEdit": "🌱 Seedance 2.6 Video Edit",
    "Seedance26VideoExtend": "🌱 Seedance 2.6 Video Extend",
}
