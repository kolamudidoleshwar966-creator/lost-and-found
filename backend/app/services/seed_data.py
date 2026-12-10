from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Tuple
from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from app.agents import image_agent, nlp_agent, orchestrator, time_agent
from app.models.models import (
    AIMatch,
    CampusLocation,
    FoundItem,
    LostItem,
    Notification,
    OrchestratorConfig,
    RecoveryRecord,
    User,
)
from app.services.auth import hash_password
from app.services.file_storage import UPLOAD_DIR


def _draw_sample_item_image(filename: str, kind: str, variant: str = "lost") -> str:
    """Create crisp, realistic product-style PNG photos in uploads/ for demo items."""
    dest: Path = UPLOAD_DIR / filename
    if dest.exists():
        return f"/uploads/{filename}"

    w, h = 440, 340
    bg_color = (240, 244, 250) if variant == "lost" else (228, 232, 238)
    img = Image.new("RGB", (w, h), bg_color)
    draw = ImageDraw.Draw(img)

    # Subtle surface shadow
    offset = 0 if variant == "lost" else 14
    if kind == "earbuds":
        # White AirPods Pro charging case
        draw.ellipse([110 + offset, 235, 330 + offset, 275], fill=(205, 212, 224))
        draw.rounded_rectangle([125 + offset, 95, 315 + offset, 250], radius=38, fill=(252, 252, 255), outline=(190, 198, 212), width=3)
        draw.line([128 + offset, 150, 312 + offset, 150], fill=(175, 185, 200), width=3)
        draw.ellipse([215 + offset, 168, 225 + offset, 178], fill=(34, 197, 94))
        # Blue carabiner accent
        draw.rounded_rectangle([305 + offset, 145, 335 + offset, 195], radius=10, outline=(37, 99, 235), width=6)
    elif kind == "bottle":
        # Navy Hydro Flask water bottle with yellow star sticker
        draw.ellipse([155 + offset, 275, 285 + offset, 305], fill=(198, 206, 220))
        draw.rounded_rectangle([170 + offset, 85, 270 + offset, 285], radius=22, fill=(24, 58, 122), outline=(15, 38, 82), width=3)
        draw.rounded_rectangle([188 + offset, 52, 252 + offset, 88], radius=8, fill=(30, 34, 42))
        # Yellow circular sticker
        draw.ellipse([198 + offset, 158, 242 + offset, 202], fill=(250, 204, 21), outline=(234, 179, 8), width=2)
    elif kind == "backpack":
        # Dark slate/navy campus backpack with red zipper tag
        draw.ellipse([105 + offset, 270, 335 + offset, 305], fill=(195, 202, 214))
        draw.rounded_rectangle([125 + offset, 65, 315 + offset, 280], radius=42, fill=(35, 52, 92), outline=(20, 30, 58), width=4)
        draw.rounded_rectangle([148 + offset, 165, 292 + offset, 258], radius=20, fill=(48, 69, 118), outline=(25, 38, 70), width=3)
        draw.line([152 + offset, 182, 288 + offset, 182], fill=(203, 213, 225), width=3)
        # Red zipper pull
        draw.rectangle([280 + offset, 178, 294 + offset, 198], fill=(220, 38, 38))
    elif kind == "wallet":
        # Brown leather bifold wallet
        draw.ellipse([95 + offset, 235, 345 + offset, 270], fill=(198, 205, 216))
        draw.rounded_rectangle([105 + offset, 105, 335 + offset, 248], radius=16, fill=(120, 66, 36), outline=(82, 42, 20), width=4)
        draw.line([118 + offset, 120, 322 + offset, 120], fill=(168, 102, 62), width=2)
        draw.line([118 + offset, 232, 322 + offset, 232], fill=(168, 102, 62), width=2)
        # Gold corner emblem
        draw.rectangle([292 + offset, 205, 314 + offset, 225], fill=(234, 179, 8))
    elif kind == "watch":
        # Silver/black smartwatch
        draw.rounded_rectangle([192 + offset, 45, 248 + offset, 295], radius=12, fill=(30, 35, 44))
        draw.rounded_rectangle([168 + offset, 112, 272 + offset, 226], radius=26, fill=(185, 195, 210), outline=(90, 100, 118), width=4)
        draw.rounded_rectangle([178 + offset, 122, 262 + offset, 216], radius=18, fill=(15, 23, 42))
        draw.arc([195 + offset, 142, 245 + offset, 192], 0, 270, fill=(56, 189, 248), width=5)
    elif kind == "keys":
        # Keychain with silver keys and purple university fob
        draw.ellipse([180 + offset, 85, 260 + offset, 165], outline=(148, 163, 184), width=8)
        draw.rounded_rectangle([130 + offset, 155, 185 + offset, 250], radius=16, fill=(109, 40, 217), outline=(76, 29, 149), width=3)
        draw.rectangle([215 + offset, 160, 232 + offset, 268], fill=(148, 163, 184))
        draw.rectangle([245 + offset, 155, 260 + offset, 250], fill=(100, 116, 139))

    img.save(dest, format="PNG")
    return f"/uploads/{filename}"


def seed_initial_data(db: Session) -> None:
    """Populate demo users, campus locations, orchestrator config, and sample cases if DB is empty."""
    if db.query(User).count() > 0:
        return

    # 1. Users (Demo Student, Staff, and Admin)
    admin = User(
        full_name="Dr. Elena Vance",
        email="admin@campus.edu",
        password_hash=hash_password("Admin@123"),
        role="admin",
        student_id="STAFF-001",
        department="Campus Security & Operations",
        phone="+1-555-0100",
    )
    student1 = User(
        full_name="Alex Rivera",
        email="student@campus.edu",
        password_hash=hash_password("Student@123"),
        role="student",
        student_id="CS2026-412",
        department="Computer Science",
        phone="+1-555-0142",
    )
    student2 = User(
        full_name="Maya Lin",
        email="maya@campus.edu",
        password_hash=hash_password("Student@123"),
        role="student",
        student_id="EE2026-188",
        department="Electrical Engineering",
        phone="+1-555-0189",
    )
    staff1 = User(
        full_name="Marcus Brooks",
        email="staff@campus.edu",
        password_hash=hash_password("Staff@123"),
        role="staff",
        student_id="LIB-044",
        department="University Library",
        phone="+1-555-0123",
    )
    db.add_all([admin, student1, student2, staff1])
    db.flush()

    # 2. Campus Locations
    locations_data = [
        ("Main University Library", "LIB", "Academic Core", 37.4275, -122.1697, ["Student Union", "Engineering Hall"], "4-story central library and 24h study commons"),
        ("Student Union Building", "SUB", "Central Plaza", 37.4265, -122.1705, ["Main University Library", "Campus Cafeteria"], "Student lounge, food court, and club offices"),
        ("Engineering Hall", "ENG", "STEM Quad", 37.4284, -122.1721, ["Main University Library", "Science Auditorium"], "CS & EE labs, lecture rooms 101-410"),
        ("Science Auditorium", "SCI", "STEM Quad", 37.4292, -122.1732, ["Engineering Hall", "Athletics Center"], "Large lecture hall and chemistry wing"),
        ("Campus Cafeteria", "CAF", "Central Plaza", 37.4258, -122.1712, ["Student Union Building", "North Dormitory"], "Main dining commons and coffee kiosk"),
        ("Athletics Center", "ATH", "West Campus", 37.4305, -122.1755, ["Science Auditorium", "Parking Lot B"], "Gymnasium, lockers, and indoor track"),
        ("North Dormitory", "NRM", "Residential", 37.4242, -122.1682, ["Campus Cafeteria"], "North student residence hall lobby"),
        ("Parking Lot B", "PLB", "West Campus", 37.4312, -122.1768, ["Athletics Center"], "West commuter student parking lot"),
    ]
    loc_map = {}
    for name, code, zone, lat, lon, nearby, desc in locations_data:
        loc = CampusLocation(
            name=name,
            building_code=code,
            zone=zone,
            latitude=lat,
            longitude=lon,
            nearby_locations=nearby,
            description=desc,
        )
        db.add(loc)
        loc_map[name] = loc
    db.flush()

    # 3. Orchestrator Config
    db.add(
        OrchestratorConfig(
            image_weight=0.40,
            description_weight=0.30,
            location_weight=0.15,
            time_weight=0.15,
            min_match_threshold=0.46,
            high_confidence_threshold=0.70,
            medium_confidence_threshold=0.48,
        )
    )
    db.flush()

    now = datetime.now(timezone.utc)

    # Helper to create lost/found items with real extracted embeddings
    def add_lost(
        owner: User,
        name: str,
        category: str,
        desc: str,
        loc_name: str,
        hours_ago: float,
        secret: str,
        img_kind: str,
        idx: int,
    ) -> LostItem:
        dt = now - timedelta(hours=hours_ago)
        img_path = _draw_sample_item_image(f"seed_lost_{idx}.png", img_kind, "lost")
        img_emb, img_meta = image_agent.extract(img_path)
        txt_emb, kw = nlp_agent.encode_text(name, category, desc)
        loc = loc_map.get(loc_name)
        item = LostItem(
            user_id=owner.id,
            item_name=name,
            category=category,
            description=desc,
            image_path=img_path,
            date_lost=dt.strftime("%Y-%m-%d"),
            time_lost=dt.strftime("%H:%M"),
            lost_datetime=dt,
            location_name=loc_name,
            location_id=loc.id if loc else None,
            identifying_details=secret,
            contact_info=owner.phone,
            status="open",
            image_embedding=img_emb,
            image_features=img_meta,
            text_embedding=txt_emb,
            extracted_keywords=kw,
        )
        db.add(item)
        return item

    def add_found(
        finder: User,
        name: str,
        category: str,
        desc: str,
        loc_name: str,
        hours_ago: float,
        secret: str,
        img_kind: str,
        idx: int,
    ) -> FoundItem:
        dt = now - timedelta(hours=hours_ago)
        img_path = _draw_sample_item_image(f"seed_found_{idx}.png", img_kind, "found")
        img_emb, img_meta = image_agent.extract(img_path)
        txt_emb, kw = nlp_agent.encode_text(name, category, desc)
        loc = loc_map.get(loc_name)
        item = FoundItem(
            user_id=finder.id,
            item_name=name,
            category=category,
            description=desc,
            image_path=img_path,
            date_found=dt.strftime("%Y-%m-%d"),
            time_found=dt.strftime("%H:%M"),
            found_datetime=dt,
            location_name=loc_name,
            location_id=loc.id if loc else None,
            private_details=secret,
            status="available",
            image_embedding=img_emb,
            image_features=img_meta,
            text_embedding=txt_emb,
            extracted_keywords=kw,
        )
        db.add(item)
        return item

    # Seed sample Lost Items
    l1 = add_lost(
        student1,
        "Apple AirPods Pro (2nd Gen)",
        "Electronics",
        "White wireless earbuds in charging case with a small blue carabiner clip attached. Left near study booths.",
        "Main University Library",
        10.0,
        "Engraved initials A.R. inside lid, paired under name Alex AirPods, small scratch on back hinge.",
        "earbuds",
        1,
    )
    l2 = add_lost(
        student1,
        "Navy Blue Hydro Flask 32oz",
        "Water Bottles & Accessories",
        "Navy blue insulated stainless steel bottle with a yellow star sticker on the front and black wide-mouth cap.",
        "Engineering Hall",
        26.0,
        "Tiny dent on bottom rim and yellow star sticker reads 'NASA JPL'.",
        "bottle",
        2,
    )
    l3 = add_lost(
        student2,
        "Brown Leather Fossil Wallet",
        "Wallets & ID Cards",
        "Dark brown leather bifold wallet with gold corner emblem. Dropped after lunch.",
        "Campus Cafeteria",
        52.0,
        "Contains Maya Lin student ID EE2026-188 and a purple transit card.",
        "wallet",
        3,
    )
    l4 = add_lost(
        student1,
        "Navy JanSport Campus Backpack",
        "Bags & Backpacks",
        "Navy blue fabric backpack with front zipper pocket and red zipper pull tag.",
        "Student Union Building",
        75.0,
        "Inside front pocket is a black TI-84 calculator and blue spiral notebook.",
        "backpack",
        4,
    )

    # Seed sample Found Items
    f1 = add_found(
        staff1,
        "White Wireless Earbuds Case",
        "Electronics",
        "Found white Apple AirPods Pro case with a blue metal carabiner clip near 2nd floor library desks.",
        "Main University Library",
        8.5,
        "Lid has faint initials A.R. engraved inside and small scratch near metal hinge.",
        "earbuds",
        1,
    )
    f2 = add_found(
        student2,
        "Blue Insulated Water Bottle",
        "Water Bottles & Accessories",
        "Navy blue Hydro Flask bottle with black lid and yellow star sticker found outside Room 204.",
        "Engineering Hall",
        24.0,
        "Yellow star sticker says NASA JPL, small dent at base.",
        "bottle",
        2,
    )
    f3 = add_found(
        staff1,
        "Leather Bifold Wallet",
        "Wallets & ID Cards",
        "Brown leather wallet with gold metal corner tab turned in at Student Union desk.",
        "Student Union Building",
        49.0,
        "Student ID for Maya Lin EE2026-188 and purple transit card inside.",
        "wallet",
        3,
    )
    f4 = add_found(
        staff1,
        "Silver Smartwatch",
        "Electronics",
        "Silver bezel smartwatch with black silicone band found by gym lockers.",
        "Athletics Center",
        18.0,
        "Blue ring watch face, serial ending 8842.",
        "watch",
        4,
    )
    f5 = add_found(
        student2,
        "Purple Key Fob & Two Keys",
        "Keys & Access Cards",
        "Silver keyring with two brass/steel keys and a purple campus residence fob.",
        "North Dormitory",
        12.0,
        "Fob number 409B stamped on back.",
        "keys",
        5,
    )

    db.flush()

    # Run real Multi-Agent Orchestrator to compute genuine AI scores
    orchestrator.run_full_scan(db, notify_on_new=True)

    # Mark the wallet case (#3) as already verified & recovered so dashboard shows recovered count & workflow!
    wallet_match = (
        db.query(AIMatch)
        .filter(AIMatch.lost_item_id == l3.id, AIMatch.found_item_id == f3.id)
        .first()
    )
    if wallet_match:
        wallet_match.status = "recovered"
        wallet_match.verification_status = "verified"
        l3.status = "recovered"
        f3.status = "recovered"
        db.add(
            RecoveryRecord(
                match_id=wallet_match.id,
                lost_item_id=l3.id,
                found_item_id=f3.id,
                claimant_id=student2.id,
                approved_by=admin.id,
                status="recovered",
                handover_location="Campus Security & Lost Property Desk",
                handover_time="Completed",
                notes="Verified student ID inside wallet during handover.",
                recovered_at=now - timedelta(hours=10),
            )
        )
        db.add(
            Notification(
                user_id=student2.id,
                title="Item Marked as Recovered",
                message="Your Brown Leather Fossil Wallet has been verified and recovered.",
                notification_type="status_changed",
                related_match_id=wallet_match.id,
                is_read=False,
            )
        )

    db.commit()
