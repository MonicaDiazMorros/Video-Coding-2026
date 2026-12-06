
# AI-generated test that was wrong and its correction

## Incorrect draft

The initial endpoint-test draft contained tests for
GET / and /items (GET /items, GET /items/1,
and POST /items).

## Why it was wrong

Those routes do not exist in this repository's
app/main.py.

The actual JPEG API exposes:

- GET /health
- POST /color/rgb-to-yuv
- POST /image/resize
- POST /image/chroma
- POST /jpeg/encode
- POST /battle

The initial conftest.py also imported the module
with `from app import main` and passed that module
to TestClient.

FastAPI's TestClient must receive the FastAPI
application instance, which is `main.app`.

## Fix

- Replaced the placeholder route tests with tests
  for the six endpoints implemented in app/main.py.
- Changed the fixture to `from app.main import app`
  and `TestClient(app)`.
- Added image upload fixtures.
- Mocked remote FFmpeg calls for deterministic
  resize/chroma endpoint tests.

## How it was checked

The route names, request fields, response formats
and validation constraints were checked against
app/main.py.

The final test suite must be run with:

`docker compose run api pytest`

The actual pass count and coverage percentage
should be added after that run.
