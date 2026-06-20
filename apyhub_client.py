"""
Thin async client for ApyHub's "Extract Audio from Video" API.

Docs: https://apyhub.com/utility/extract-video-audio

    curl --location --request POST \
      'https://api.apyhub.com/extract/video/audio/file?output=test-sample' \
      --header 'apy-token: {{token}}' \
      --form 'video=@"sample.mp4"' \
      --form 'output_format="mp3"'

A 200 response with a non-JSON content type IS the converted audio file
(raw bytes). Any other response is a JSON error payload describing what
went wrong.
"""

import asyncio
import logging

import aiohttp

logger = logging.getLogger(__name__)

APYHUB_BASE_URL = "https://api.apyhub.com"
EXTRACT_AUDIO_URL = f"{APYHUB_BASE_URL}/extract/video/audio/file"

SUPPORTED_FORMATS = ("mp3", "wav", "aac", "ogg", "flac")


class ApyHubError(Exception):
    """Raised whenever the ApyHub API can't produce an audio file for us."""

    def __init__(self, message: str, status_code: int = None):
        super().__init__(message)
        self.status_code = status_code


async def extract_audio_from_video(
    video_path: str,
    output_format: str,
    apy_token: str,
    output_name: str = "output",
    timeout: int = 120,
) -> bytes:
    """Upload the video at `video_path` to ApyHub and return the converted
    audio file as raw bytes.

    Raises:
        ValueError: if `output_format` isn't one of SUPPORTED_FORMATS.
        ApyHubError: if the API call fails for any reason (bad auth, bad
            file, timeout, network error, server error, etc).
    """
    output_format = output_format.lower().strip()
    if output_format not in SUPPORTED_FORMATS:
        raise ValueError(f"unsupported output format: {output_format!r}")

    if not apy_token:
        raise ApyHubError("apyhub api token is not configured")

    url = f"{EXTRACT_AUDIO_URL}?output={output_name}"
    headers = {"apy-token": apy_token}
    timeout_cfg = aiohttp.ClientTimeout(total=timeout)

    extension = video_path.rsplit(".", 1)[-1] if "." in video_path else "mp4"

    try:
        with open(video_path, "rb") as f:
            video_bytes = f.read()
    except OSError as e:
        raise ApyHubError(f"could not read downloaded video file: {e}")

    form = aiohttp.FormData()
    form.add_field(
        "video",
        video_bytes,
        filename=f"input.{extension}",
        content_type="application/octet-stream",
    )
    form.add_field("output_format", output_format)

    try:
        async with aiohttp.ClientSession(timeout=timeout_cfg) as session:
            async with session.post(url, headers=headers, data=form) as resp:
                content_type = resp.headers.get("Content-Type", "")

                if resp.status == 200 and "application/json" not in content_type:
                    audio_bytes = await resp.read()
                    if not audio_bytes:
                        raise ApyHubError("apyhub returned an empty audio file")
                    return audio_bytes

                message = await _extract_error_message(resp)
                raise ApyHubError(message, resp.status)

    except asyncio.TimeoutError:
        raise ApyHubError(
            f"apyhub request timed out after {timeout}s, try a shorter or smaller video"
        )
    except aiohttp.ClientError as e:
        raise ApyHubError(f"network error while contacting apyhub: {e}")


async def _extract_error_message(resp: aiohttp.ClientResponse) -> str:
    try:
        payload = await resp.json(content_type=None)
        if isinstance(payload, dict):
            return (
                payload.get("message")
                or payload.get("error")
                or payload.get("detail")
                or str(payload)
            )
        return str(payload)
    except Exception:
        try:
            text = await resp.text()
            return text[:300] if text else f"apyhub request failed with status {resp.status}"
        except Exception:
            return f"apyhub request failed with status {resp.status}"
