import io

import pytest
from PIL import Image

from app import images
from app.extractor import UnsupportedFileError, build_file_block
from tests.fakes import PNG


def photo(size=(400, 200), kind="PNG", **options) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", size, "white").save(output, kind, **options)
    return output.getvalue()


def test_small_photo_is_unchanged():
    content = photo()
    assert images.shrink_if_needed(content) is content


def test_large_photo_is_shrunk(monkeypatch):
    monkeypatch.setattr(images, "MAX_IMAGE_BYTES", 10)
    monkeypatch.setattr(images, "MAX_SIDE", 100)
    result = Image.open(io.BytesIO(images.shrink_if_needed(photo())))
    assert (result.format, result.size) == ("JPEG", (100, 50))


def test_shrunk_photo_keeps_its_rotation(monkeypatch):
    monkeypatch.setattr(images, "MAX_IMAGE_BYTES", 10)
    exif = Image.Exif()
    exif[274] = 6  # «γύρισέ με 90 μοίρες»
    result = Image.open(io.BytesIO(images.shrink_if_needed(photo(kind="JPEG", exif=exif))))
    assert result.size == (200, 400)


def test_shrunk_png_is_sent_as_jpeg(monkeypatch):
    monkeypatch.setattr(images, "MAX_IMAGE_BYTES", 10)
    assert build_file_block(photo())["source"]["media_type"] == "image/jpeg"


def test_damaged_large_photo_is_rejected(monkeypatch):
    monkeypatch.setattr(images, "MAX_IMAGE_BYTES", 10)
    with pytest.raises(UnsupportedFileError):
        build_file_block(PNG + b"broken data")
