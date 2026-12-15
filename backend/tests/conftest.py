"""
Test setup: a temp SQLite DB, a tiny 4-product catalog, and a fake CLIP
model with hand-picked vectors, so tests run in seconds with no downloads.
"""

import os
import tempfile

_tmp = tempfile.mkdtemp()
# Must be set before `app` is imported: settings are read at import time.
os.environ.update(
    DATABASE_URL=f"sqlite:///{_tmp}/test.db",
    UPLOAD_DIR=os.path.join(_tmp, "uploads"),
    FAISS_INDEX_PATH=os.path.join(_tmp, "missing.index"),
    ADMIN_API_KEY="test-key",
    KMP_DUPLICATE_LIB_OK="TRUE",  # torch + faiss each ship an OpenMP runtime on Windows
)

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Product  # noqa: E402
from app.services.clip_service import CLIPService  # noqa: E402
from app.services.search_service import invalidate_keyword_index  # noqa: E402

DIM = 512


def unit(*pairs):
    """Vector with the given (axis, weight) entries, L2-normalised."""
    v = np.zeros(DIM, dtype=np.float32)
    for axis, w in pairs:
        v[axis] = w
    return v / np.linalg.norm(v)


# id -> (name, category, vector)
CATALOG = {
    1: ("Leather Strap Watch", "Watches", unit((0, 1))),
    2: ("Wireless Game Controller", "Video Games", unit((1, 1))),
    3: ("Slim Card Holder", "Wallets", unit((2, 1))),
    4: ("Remote Control Toy Car", "Toys", unit((3, 1))),
}

# Text queries the fake model knows. "watch" deliberately lands nearer the
# controller than the watch, like the real CLIP false positive in the README.
TEXT_VECTORS = {
    "watch": unit((1, 0.6), (0, 0.5)),  # controller 0.77 vs watch 0.64
    "car": unit((3, 0.5), (2, 0.5)),
}


@pytest.fixture(scope="session")
def client():
    clip = CLIPService

    def fake_load(self):
        self._model, self._processor = object(), object()

    clip.load_model = fake_load
    clip.encode_image = lambda self, image: CATALOG[1][2]
    clip.encode_text = lambda self, text: TEXT_VECTORS[text]

    with TestClient(app) as c:
        db = SessionLocal()
        for pid, (name, category, _) in CATALOG.items():
            db.merge(Product(id=pid, name=name, category=category, image_url=f"/uploads/{pid}.jpg"))
        db.commit()
        db.close()
        invalidate_keyword_index()  # seeded straight into the DB, not through the admin API
        app.state.faiss_service.build_index(
            np.stack([v for _, _, v in CATALOG.values()]), np.array(list(CATALOG), dtype=np.int64)
        )
        yield c
