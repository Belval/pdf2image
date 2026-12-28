"""Split concatenated Poppler output into lazily decoded Pillow images."""

import re
from io import BytesIO
from struct import Struct
from typing import List

from PIL import Image


_WHITESPACE = b" \t\r\n\v\f"


def _skip_comment(data: bytes, pos: int) -> int:
    while pos < len(data) and data[pos] not in b"\r\n":
        pos += 1
    return pos


def _netpbm_number(data: bytes, pos: int, limit: int) -> tuple[int, int]:
    """Read a separated decimal field without buffering comments or padding."""
    start = pos
    while pos < len(data):
        if data[pos] in _WHITESPACE:
            pos += 1
        elif data[pos] == ord("#"):
            pos = _skip_comment(data, pos)
        else:
            break
    if pos == start:
        raise ValueError("Missing Netpbm separator")

    value = 0
    while pos < len(data) and ord("0") <= data[pos] <= ord("9"):
        value = value * 10 + data[pos] - ord("0")
        if value > limit:
            raise ValueError("Netpbm header field too large")
        pos += 1
    if not value:
        raise ValueError("Invalid Netpbm header field")
    return value, pos


def _parse_netpbm(data: bytes, magic: bytes, channels: int) -> List[Image.Image]:
    images = []
    view = memoryview(data)
    pos = 0
    while pos < len(data):
        if not data.startswith(magic, pos):
            raise ValueError("Invalid Netpbm magic number")
        # Neither dimension can exceed the number of bytes in the stream.
        width, pos = _netpbm_number(data, pos + len(magic), len(data))
        height, pos = _netpbm_number(data, pos, len(data))
        maxval, pos = _netpbm_number(data, pos, 65535)
        raster_size = width * height * channels * (2 if maxval > 255 else 1)
        if data.startswith(b"#", pos):
            pos = _skip_comment(data, pos)
            # A comment can end in CRLF. Keep LF as a sample if CR alone
            # already puts the next page (or EOF) at the expected position.
            if data.startswith(b"\r\n", pos):
                end = pos + 1 + raster_size
                if end < len(data) and not data.startswith(magic, end):
                    pos += 1
        if pos == len(data) or data[pos] not in _WHITESPACE:
            raise ValueError("Missing Netpbm raster separator")
        pos += 1  # Any further whitespace or '#' can be a pixel.
        end = pos + raster_size
        if end > len(data):
            raise ValueError("Truncated Netpbm raster")
        # Pillow consumes only one separator and limits individual token sizes.
        header = b"%s\n%d %d\n%d\n" % (magic, width, height, maxval)
        # Copy only this page so a lazy image never holds the entire stream.
        page = BytesIO(b"".join((header, view[pos:end])))
        images.append(Image.open(page, formats=["PPM"]))
        pos = end
    return images


def parse_buffer_to_ppm(data: bytes) -> List[Image.Image]:
    """Parse concatenated binary PPM images."""
    return _parse_netpbm(data, b"P6", 3)


def parse_buffer_to_pgm(data: bytes) -> List[Image.Image]:
    """Parse concatenated binary PGM images."""
    return _parse_netpbm(data, b"P5", 1)


# In entropy-coded data, skip stuffed FF bytes, restart markers and fill bytes.
_SCAN_END = re.compile(rb"\xff[^\x00\xd0-\xd7\xff]")


def parse_buffer_to_jpeg(data: bytes) -> List[Image.Image]:
    """Parse concatenated JPEG images, including progressive scans."""
    images = []
    pos = 0
    while pos < len(data):
        # Keep only the final FF of the fill run as the SOI prefix.
        while data.startswith(b"\xff\xff", pos):
            pos += 1
        start = pos
        if not data.startswith(b"\xff\xd8", pos):
            raise ValueError("Missing JPEG SOI")
        pos += 2
        while True:
            if not data.startswith(b"\xff", pos):
                raise ValueError("Expected JPEG marker")
            while pos < len(data) and data[pos] == 0xFF:
                pos += 1
            if pos == len(data) or data[pos] in (0, 0xD8):
                raise ValueError("Invalid JPEG marker")
            marker = data[pos]
            pos += 1
            if marker == 0xD9:
                break
            if marker == 0x01 or 0xD0 <= marker <= 0xD7:
                continue
            # The length includes its own two bytes. APPn and COM payloads
            # may contain entire JPEG thumbnails, including their own EOI.
            length = int.from_bytes(data[pos : pos + 2], "big")
            if length < 2 or pos + length > len(data):
                raise ValueError("Invalid JPEG segment length")
            pos += length
            if marker == 0xDA:
                match = _SCAN_END.search(data, pos)
                if not match:
                    raise ValueError("Unterminated JPEG scan")
                pos = match.start()
        images.append(Image.open(BytesIO(data[start:pos]), formats=["JPEG"]))
    return images


_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_unpack_chunk = Struct(">I4s").unpack_from


def parse_buffer_to_png(data: bytes) -> List[Image.Image]:
    """Parse concatenated PNG images by walking chunk boundaries."""
    images = []
    pos = 0
    size = len(data)
    while pos < size:
        start = pos
        if not data.startswith(_PNG_SIGNATURE, pos):
            raise ValueError("Invalid PNG signature")
        pos += len(_PNG_SIGNATURE)
        while True:
            if pos + 12 > size:
                raise ValueError("Truncated PNG chunk")
            length, kind = _unpack_chunk(data, pos)
            pos += length + 12  # length, type, payload and CRC
            if length > 0x7FFFFFFF or pos > size:
                raise ValueError("Invalid PNG chunk length")
            if kind == b"IEND":
                if length:
                    raise ValueError("Nonempty PNG IEND")
                break
        images.append(Image.open(BytesIO(data[start:pos]), formats=["PNG"]))
    return images
