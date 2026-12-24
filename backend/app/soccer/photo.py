"""Fetches a stored Wikimedia photo server-side, so the browser never sees its URL in a round."""

import httpx

MAX_BYTES = 5_000_000
TYPES = ("image/jpeg", "image/png", "image/webp")
# originals come from upload, resized copies from thumb
HOSTS = ("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")


def _jpeg(data: bytes) -> bytes:
    """Without EXIF, XMP, IPTC and comment segments."""
    out, i = bytearray(data[:2]), 2
    while i + 4 <= len(data) and data[i] == 0xFF and data[i + 1] != 0xDA:
        end = i + 2 + int.from_bytes(data[i + 2 : i + 4], "big")
        if data[i + 1] not in (0xE1, 0xED, 0xFE):
            out += data[i:end]
        i = end
    return bytes(out + data[i:])


def _png(data: bytes) -> bytes:
    """Without text and EXIF chunks, and without anything after the end chunk."""
    out, i = bytearray(data[:8]), 8
    while i + 8 <= len(data):
        kind = data[i + 4 : i + 8]
        end = i + 12 + int.from_bytes(data[i : i + 4], "big")
        if kind not in (b"tEXt", b"zTXt", b"iTXt", b"eXIf"):
            out += data[i:end]
        if kind == b"IEND":
            break
        i = end
    return bytes(out)


def _webp(data: bytes) -> bytes:
    """Without EXIF and XMP chunks, and without their flags in the header chunk."""
    out, i = bytearray(b"WEBP"), 12
    stop = min(len(data), 8 + int.from_bytes(data[4:8], "little"))
    while i + 8 <= stop:
        kind, size = data[i : i + 4], int.from_bytes(data[i + 4 : i + 8], "little")
        chunk = bytearray(data[i : i + 8 + size + size % 2])
        if kind == b"VP8X" and size:
            chunk[8] &= ~0x0C & 0xFF
        if kind not in (b"EXIF", b"XMP "):
            out += chunk
        i += 8 + size + size % 2
    return b"RIFF" + len(out).to_bytes(4, "little") + bytes(out)


def strip_metadata(data: bytes, kind: str) -> bytes | None:
    """A caption in the file may name the player. None: not the image type it claims to be."""
    if kind == "image/jpeg" and data.startswith(b"\xff\xd8"):
        return _jpeg(data)
    if kind == "image/png" and data.startswith(b"\x89PNG\r\n\x1a\n"):
        return _png(data)
    if kind == "image/webp" and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return _webp(data)
    return None


def fetch(url: str, contact: str) -> tuple[bytes, str] | None:
    """(bytes, content type), or None. No redirects, a size cap, images only, nothing stored."""
    if not contact or not url.startswith(HOSTS):
        return None
    agent = f"SoccerTriviaData/1.0 ({contact})"
    try:
        with httpx.stream(
            "GET", url, headers={"User-Agent": agent}, timeout=10, follow_redirects=False
        ) as r:
            kind = r.headers.get("content-type", "").split(";")[0].strip().lower()
            if r.status_code != 200 or kind not in TYPES:
                return None
            body = bytearray()
            for chunk in r.iter_bytes():
                body += chunk
                if len(body) > MAX_BYTES:
                    return None
    except httpx.HTTPError:
        return None
    clean = strip_metadata(bytes(body), kind)
    return None if clean is None else (clean, kind)
