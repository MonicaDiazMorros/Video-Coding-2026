
"""Shared fixtures for the JPEG API tests."""

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


@pytest.fixture
def client():
    """Create a TestClient for the real FastAPI application."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def png_bytes(): # create a small image in memory
    """Return a small, valid RGB PNG image for upload tests."""
    image = Image.new("RGB", (16, 12))
    pixels = image.load()

    for y in range(image.height):
        for x in range(image.width):
            pixels[x, y] = (x * 10, y * 15, (x + y) * 7)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    return buffer.getvalue()
