import io

import numpy as np
from PIL import Image

from app.database import SessionLocal
from app.services.search_service import SearchService, _words
from tests.conftest import TEXT_VECTORS

ADMIN = {"X-Admin-Key": "test-key"}


def png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(buf, format="PNG")
    return buf.getvalue()


# --- ranking ---------------------------------------------------------------

def test_words_stems_plurals_and_splits_punctuation():
    assert _words("Smart Watches & Accessories, cards") == {"smart", "watch", "accessory", "card"}


def test_keyword_boost_beats_clip_false_positive(client):
    r = client.post("/api/search/text", data={"text": "watch", "top_k": 4})
    assert r.status_code == 200
    names = [x["product"]["name"] for x in r.json()["results"]]
    assert names[0] == "Leather Strap Watch"  # pure CLIP would rank the controller first


def test_whole_word_match_and_real_clip_score_for_keyword_only_hits(client):
    app_state = client.app.state
    db = SessionLocal()
    try:
        svc = SearchService(app_state.clip_service, app_state.faiss_service, db)
        # No FAISS hits passed in: every result comes from the keyword path.
        results = svc._enrich_and_rerank([], 10, query_text="car", query_embedding=TEXT_VECTORS["car"])
    finally:
        db.close()
    by_name = {r.product.name: r.similarity_score for r in results}
    assert "Slim Card Holder" not in by_name  # "car" is not the word "card"
    clip_score = float(TEXT_VECTORS["car"] @ np.eye(512, dtype=np.float32)[3])
    # real CLIP similarity (~0.71) + full name boost (0.15), not the old flat 0.20 baseline
    assert abs(by_name["Remote Control Toy Car"] - round((clip_score + 0.15) * 100, 2)) < 0.01


def test_faiss_score_ids_skips_unknown_ids(client):
    scores = client.app.state.faiss_service.score_ids(TEXT_VECTORS["car"], [3, 4, 999])
    assert set(scores) == {3, 4}


# --- uploads ---------------------------------------------------------------

def test_real_image_upload_is_saved_with_its_true_extension(client):
    r = client.post("/api/search/image", files={"file": ("photo.html", png_bytes(), "image/png")})
    assert r.status_code == 200


def test_non_image_upload_is_rejected_even_with_image_content_type(client):
    r = client.post("/api/search/image", files={"file": ("x.png", b"<script>alert(1)</script>", "image/png")})
    assert r.status_code == 400
    assert "not a valid image" in r.json()["detail"]


def test_oversized_upload_is_rejected(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 0)
    r = client.post("/api/search/image", files={"file": ("a.png", png_bytes(), "image/png")})
    assert r.status_code == 400


def test_products_added_or_deleted_by_admin_show_up_in_text_search(client, monkeypatch):
    monkeypatch.setitem(TEXT_VECTORS, "zebra", TEXT_VECTORS["car"])
    names = lambda: [r["product"]["name"] for r in client.post("/api/search/text", data={"text": "zebra", "top_k": 10}).json()["results"]]
    assert "Zebra Print Mug" not in names()

    r = client.post("/api/admin/products", headers=ADMIN, data={"name": "Zebra Print Mug", "category": "Kitchen", "image_url": "/uploads/z.jpg"})
    assert r.status_code == 201, r.text
    assert "Zebra Print Mug" in names()  # a stale keyword cache would skip the unknown id

    assert client.delete(f"/api/admin/products/{r.json()['id']}", headers=ADMIN).status_code == 200
    assert "Zebra Print Mug" not in names()


def test_similar_products_use_the_stored_vector_and_skip_the_product_itself(client):
    # Catalog image files don't exist, so this only works from the stored FAISS vector.
    r = client.get("/api/products/2/similar", params={"top_k": 3})
    assert r.status_code == 200, r.text
    ids = [x["product"]["id"] for x in r.json()]
    assert ids and 2 not in ids


def test_faiss_get_vector_returns_the_stored_embedding(client):
    from tests.conftest import CATALOG
    faiss_svc = client.app.state.faiss_service
    assert np.allclose(faiss_svc.get_vector(3), CATALOG[3][2])
    assert faiss_svc.get_vector(999) is None


# --- admin auth ------------------------------------------------------------

def test_admin_requires_key(client):
    assert client.get("/api/admin/analytics").status_code == 401
    assert client.get("/api/admin/analytics", headers={"X-Admin-Key": "wrong"}).status_code == 401
    assert client.delete("/api/admin/products/1").status_code == 401
    assert client.get("/api/admin/analytics", headers=ADMIN).status_code == 200


def test_admin_disabled_without_configured_key(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "")
    assert client.get("/api/admin/analytics", headers=ADMIN).status_code == 503
