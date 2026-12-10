import io
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Use an isolated test database so seeded dev DB stays clean
TEST_DB = BACKEND_DIR / "test_lost_and_found.db"
if TEST_DB.exists():
    TEST_DB.unlink()

import app.database.db as db_mod
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

test_engine = create_engine(
    f"sqlite:///{TEST_DB}",
    connect_args={"check_same_thread": False},
)
db_mod.engine = test_engine
db_mod.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

from app.main import app  # noqa: E402
from app.services.seed_data import seed_initial_data  # noqa: E402
from app.agents.image_agent import ImageIntelligenceAgent  # noqa: E402
from app.agents.nlp_agent import DescriptionMatchingAgent  # noqa: E402


@pytest.fixture(scope="module")
def client():
    db_mod.Base.metadata.create_all(bind=test_engine)
    db = db_mod.SessionLocal()
    seed_initial_data(db)
    db.close()
    with TestClient(app) as c:
        yield c
    if TEST_DB.exists():
        TEST_DB.unlink()


def _make_png_bytes(color=(30, 90, 200)) -> bytes:
    img = Image.new("RGB", (200, 200), color=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health_and_seeded_dashboard(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    body = dash.json()
    assert body["stats"]["total_lost_items"] >= 4
    assert body["stats"]["total_found_items"] >= 5
    assert body["stats"]["potential_matches"] >= 3
    assert body["stats"]["recovered_items"] >= 1


def test_registration_and_login(client: TestClient):
    # Register new student
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Patel",
            "email": "priya@campus.edu",
            "password": "Password123!",
            "role": "student",
            "student_id": "CS2026-900",
            "department": "Data Science",
            "phone": "+1-555-9999",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "student"

    # Duplicate email blocked
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Dup",
            "email": "priya@campus.edu",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409

    # Login works
    login = client.post(
        "/api/auth/login",
        json={"email": "priya@campus.edu", "password": "Password123!"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]

    # Me endpoint works
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "priya@campus.edu"


def test_image_upload_validation(client: TestClient):
    login = client.post(
        "/api/auth/login",
        json={"email": "student@campus.edu", "password": "Student@123"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Reject non-image extension
    bad_ext = client.post(
        "/api/lost-items",
        headers=headers,
        data={
            "item_name": "Bad File",
            "category": "Other",
            "description": "Testing bad file upload rejection",
            "date_lost": "2026-12-10",
            "time_lost": "09:00",
            "location_name": "Main University Library",
        },
        files={"image": ("script.txt", b"hello world", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # Reject fake PNG bytes
    bad_bytes = client.post(
        "/api/lost-items",
        headers=headers,
        data={
            "item_name": "Corrupt Image",
            "category": "Other",
            "description": "Testing corrupted image bytes rejection",
            "date_lost": "2026-12-10",
            "time_lost": "09:00",
            "location_name": "Main University Library",
        },
        files={"image": ("fake.png", b"not-a-real-png", "image/png")},
    )
    assert bad_bytes.status_code == 400


def test_end_to_end_multi_agent_matching_verification_and_admin(client: TestClient):
    student_tok = client.post(
        "/api/auth/login",
        json={"email": "student@campus.edu", "password": "Student@123"},
    ).json()["access_token"]
    staff_tok = client.post(
        "/api/auth/login",
        json={"email": "staff@campus.edu", "password": "Staff@123"},
    ).json()["access_token"]
    admin_tok = client.post(
        "/api/auth/login",
        json={"email": "admin@campus.edu", "password": "Admin@123"},
    ).json()["access_token"]

    img_bytes = _make_png_bytes((25, 65, 180))

    # 1. Student submits lost item with private details
    lost_res = client.post(
        "/api/lost-items",
        headers={"Authorization": f"Bearer {student_tok}"},
        data={
            "item_name": "Sony WH-1000XM5 Headphones",
            "category": "Electronics",
            "description": "Matte midnight blue Sony wireless over-ear headphones in hard zip case.",
            "date_lost": "2026-12-10",
            "time_lost": "09:00",
            "location_name": "Engineering Hall",
            "identifying_details": "Red guitar pick tucked in inner mesh pocket, serial ends 7721",
            "contact_info": "+1-555-0142",
        },
        files={"image": ("headphones_lost.png", img_bytes, "image/png")},
    )
    assert lost_res.status_code == 201
    lost_id = lost_res.json()["item"]["id"]

    # 2. Public browse must NOT expose private identifying details or contact_info
    public_lost = client.get(f"/api/lost-items/{lost_id}")
    assert public_lost.status_code == 200
    assert public_lost.json()["identifying_details"] is None
    assert public_lost.json()["contact_info"] is None

    # 3. Staff submits matching found item at nearby location & close time
    found_res = client.post(
        "/api/found-items",
        headers={"Authorization": f"Bearer {staff_tok}"},
        data={
            "item_name": "Blue Sony Wireless Headphones",
            "category": "Electronics",
            "description": "Midnight blue Sony over-ear wireless headphones inside black hard zip case.",
            "date_found": "2026-12-10",
            "time_found": "10:15",
            "location_name": "Main University Library",
            "private_details": "Inside mesh pouch there is a red guitar pick and serial ending 7721",
        },
        files={"image": ("headphones_found.png", img_bytes, "image/png")},
    )
    assert found_res.status_code == 201
    assert found_res.json()["matches_found"] >= 1
    found_id = found_res.json()["item"]["id"]

    # Public found endpoint must hide private_details
    public_found = client.get(f"/api/found-items/{found_id}")
    assert public_found.status_code == 200
    assert public_found.json()["private_details"] is None

    # 4. Student receives notification and sees AI match
    notifs = client.get(
        "/api/notifications",
        headers={"Authorization": f"Bearer {student_tok}"},
    ).json()
    assert len(notifs) >= 1
    assert any(n["notification_type"] == "match_found" for n in notifs)

    matches = client.get(
        "/api/matches",
        headers={"Authorization": f"Bearer {student_tok}"},
    ).json()
    target_match = next(
        m
        for m in matches
        if m["lost_item"]["id"] == lost_id and m["found_item"]["id"] == found_id
    )
    assert target_match["overall_score"] >= 0.70
    assert target_match["image_similarity"] >= 0.80
    assert target_match["description_similarity"] >= 0.55
    assert target_match["location_similarity"] >= 0.80
    assert target_match["time_similarity"] >= 0.90
    assert len(target_match["questions"]) >= 2

    # 5. Student submits ownership verification answers
    q_answers = [
        {
            "question_id": q["id"],
            "answer_text": "There is a red guitar pick in the inner mesh pocket and serial ends in 7721.",
        }
        for q in target_match["questions"]
    ]
    verify_res = client.post(
        f"/api/matches/{target_match['id']}/verify",
        headers={"Authorization": f"Bearer {student_tok}"},
        json={"answers": q_answers, "additional_details": "Bought last semester"},
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["verification_status"] == "pending_admin"
    assert verify_res.json()["responses"][0]["ai_confidence_score"] > 0.40

    # 6. Non-admin cannot access admin endpoints
    forbidden = client.get(
        "/api/admin/overview",
        headers={"Authorization": f"Bearer {student_tok}"},
    )
    assert forbidden.status_code == 403

    # 7. Admin approves verification, creates location, updates weights, marks recovered
    decide = client.post(
        f"/api/admin/matches/{target_match['id']}/decision",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={
            "decision": "approved",
            "admin_notes": "Confirmed red guitar pick & serial.",
            "handover_location": "Campus Security Desk",
            "handover_time": "Today 3:00 PM",
        },
    )
    assert decide.status_code == 200
    assert decide.json()["verification_status"] == "verified"

    recs = client.get(
        "/api/admin/recoveries",
        headers={"Authorization": f"Bearer {admin_tok}"},
    ).json()
    target_rec = next(r for r in recs if r["match_id"] == target_match["id"])
    mark_rec = client.patch(
        f"/api/admin/recoveries/{target_rec['id']}",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"status": "recovered", "notes": "Signed and handed over."},
    )
    assert mark_rec.status_code == 200
    assert mark_rec.json()["status"] == "recovered"

    # Admin campus location CRUD & orchestrator config update
    loc_res = client.post(
        "/api/locations",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={
            "name": "Innovation Hub",
            "building_code": "INH",
            "zone": "STEM Quad",
            "latitude": 37.4288,
            "longitude": -122.1715,
            "nearby_locations": ["Engineering Hall"],
            "description": "Maker space",
        },
    )
    assert loc_res.status_code == 201
    loc_id = loc_res.json()["id"]
    assert (
        client.delete(
            f"/api/locations/{loc_id}",
            headers={"Authorization": f"Bearer {admin_tok}"},
        ).status_code
        == 204
    )

    cfg_res = client.put(
        "/api/admin/config",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={
            "image_weight": 0.45,
            "description_weight": 0.30,
            "location_weight": 0.15,
            "time_weight": 0.10,
            "min_match_threshold": 0.38,
            "high_confidence_threshold": 0.70,
            "medium_confidence_threshold": 0.48,
        },
    )
    assert cfg_res.status_code == 200
    assert abs(cfg_res.json()["image_weight"] - 0.45) < 0.01


def test_fallback_ai_engines_explicitly_labelled(monkeypatch):
    """Verify clearly labelled fallback implementations work when CLIP/ST are disabled."""
    monkeypatch.setenv("LFD_DISABLE_CLIP", "true")
    monkeypatch.setenv("LFD_DISABLE_SENTENCE_TRANSFORMERS", "true")

    fallback_img = ImageIntelligenceAgent()
    fallback_nlp = DescriptionMatchingAgent()

    assert "Fallback:" in fallback_img.active_model_label
    assert "Fallback:" in fallback_nlp.active_model_label

    comp = fallback_nlp.compare(
        "Black Dell Laptop", "Electronics", "Black Dell XPS laptop with sticker", None, None,
        "Dell Laptop Black", "Electronics", "Black Dell XPS 13 with sticker", None, None,
    )
    assert "Fallback:" in comp["model_used"]
    assert comp["score"] > 0.55
