"""Serve this checkout's Flutter release and FastAPI API on one local origin."""

import mimetypes
from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles

from backend.main import app


class FlutterRelease(StaticFiles):
    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            if (
                exc.status_code == 404
                and scope["method"] in {"GET", "HEAD"}
                and not Path(path).suffix
                and path.split("/", 1)[0] != "api"
            ):
                return await super().get_response("index.html", scope)
            raise


# Windows may register JavaScript as text/plain. Keep nosniff and serve the correct types.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("application/wasm", ".wasm")

web_root = Path(__file__).resolve().parents[1] / "frontend/build/web"
app.mount("/", FlutterRelease(directory=web_root, html=True), name="flutter")
