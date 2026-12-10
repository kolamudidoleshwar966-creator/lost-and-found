from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.agents import image_agent, nlp_agent, orchestrator, time_agent
from app.database.db import get_db
from app.models.models import CampusLocation, FoundItem, LostItem, User
from app.schemas.schemas import FoundItemPublicOut, LostItemPublicOut
from app.services.auth import get_current_user, get_optional_user
from app.services.file_storage import save_validated_image
from app.services.item_serializer import serialize_found_item, serialize_lost_item

router = APIRouter(prefix="/api", tags=["Items"])


@router.post("/lost-items", status_code=status.HTTP_201_CREATED)
async def create_lost_item(
    item_name: str = Form(..., min_length=2, max_length=140),
    category: str = Form(..., min_length=2, max_length=80),
    description: str = Form(..., min_length=5),
    date_lost: str = Form(...),
    time_lost: str = Form(...),
    location_name: str = Form(..., min_length=2, max_length=120),
    identifying_details: Optional[str] = Form(default=None),
    contact_info: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    image_path = await save_validated_image(image)
    img_emb, img_meta = image_agent.extract(image_path) if image_path else (None, None)
    text_emb, keywords = nlp_agent.encode_text(item_name, category, description)
    lost_dt = time_agent.parse_datetime(date_lost, time_lost)
    loc = db.query(CampusLocation).filter(CampusLocation.name.ilike(location_name.strip())).first()

    item = LostItem(
        user_id=current_user.id,
        item_name=item_name.strip(),
        category=category.strip(),
        description=description.strip(),
        image_path=image_path,
        date_lost=date_lost.strip(),
        time_lost=time_lost.strip(),
        lost_datetime=lost_dt,
        location_name=loc.name if loc else location_name.strip(),
        location_id=loc.id if loc else None,
        identifying_details=identifying_details.strip() if identifying_details else None,
        contact_info=contact_info.strip() if contact_info else None,
        status="open",
        image_embedding=img_emb,
        image_features=img_meta,
        text_embedding=text_emb,
        extracted_keywords=keywords,
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    matches = orchestrator.run_for_lost_item(db, item, notify_on_new=True)
    db.refresh(item)
    return {
        "item": serialize_lost_item(item, current_user),
        "matches_found": len(matches),
    }


@router.get("/lost-items", response_model=List[LostItemPublicOut])
def list_lost_items(
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    location_name: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    mine_only: bool = Query(default=False),
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(LostItem)
    if mine_only:
        if not viewer:
            raise HTTPException(status_code=401, detail="Authentication required for My Reports.")
        q = q.filter(LostItem.user_id == viewer.id)
    if category and category.lower() != "all":
        q = q.filter(LostItem.category.ilike(category))
    if status_filter and status_filter.lower() != "all":
        q = q.filter(LostItem.status == status_filter)
    if location_name and location_name.lower() != "all":
        q = q.filter(LostItem.location_name.ilike(f"%{location_name}%"))
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (LostItem.item_name.ilike(term))
            | (LostItem.description.ilike(term))
            | (LostItem.location_name.ilike(term))
        )
    items = q.order_by(LostItem.created_at.desc()).all()
    return [serialize_lost_item(item, viewer) for item in items]


@router.get("/lost-items/{item_id}", response_model=LostItemPublicOut)
def get_lost_item(
    item_id: int,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    item = db.query(LostItem).filter(LostItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Lost item report not found.")
    return serialize_lost_item(item, viewer)


@router.delete("/lost-items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lost_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(LostItem).filter(LostItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Lost item report not found.")
    if current_user.role != "admin" and item.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this report.")
    db.delete(item)
    db.commit()
    return None


@router.post("/found-items", status_code=status.HTTP_201_CREATED)
async def create_found_item(
    item_name: str = Form(..., min_length=2, max_length=140),
    category: str = Form(..., min_length=2, max_length=80),
    description: str = Form(..., min_length=5),
    date_found: str = Form(...),
    time_found: str = Form(...),
    location_name: str = Form(..., min_length=2, max_length=120),
    private_details: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    image_path = await save_validated_image(image)
    img_emb, img_meta = image_agent.extract(image_path) if image_path else (None, None)
    text_emb, keywords = nlp_agent.encode_text(item_name, category, description)
    found_dt = time_agent.parse_datetime(date_found, time_found)
    loc = db.query(CampusLocation).filter(CampusLocation.name.ilike(location_name.strip())).first()

    item = FoundItem(
        user_id=current_user.id,
        item_name=item_name.strip(),
        category=category.strip(),
        description=description.strip(),
        image_path=image_path,
        date_found=date_found.strip(),
        time_found=time_found.strip(),
        found_datetime=found_dt,
        location_name=loc.name if loc else location_name.strip(),
        location_id=loc.id if loc else None,
        private_details=private_details.strip() if private_details else None,
        status="available",
        image_embedding=img_emb,
        image_features=img_meta,
        text_embedding=text_emb,
        extracted_keywords=keywords,
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    matches = orchestrator.run_for_found_item(db, item, notify_on_new=True)
    db.refresh(item)
    return {
        "item": serialize_found_item(item, current_user),
        "matches_found": len(matches),
    }


@router.get("/found-items", response_model=List[FoundItemPublicOut])
def list_found_items(
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    location_name: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    mine_only: bool = Query(default=False),
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(FoundItem)
    if mine_only:
        if not viewer:
            raise HTTPException(status_code=401, detail="Authentication required for My Reports.")
        q = q.filter(FoundItem.user_id == viewer.id)
    if category and category.lower() != "all":
        q = q.filter(FoundItem.category.ilike(category))
    if status_filter and status_filter.lower() != "all":
        q = q.filter(FoundItem.status == status_filter)
    if location_name and location_name.lower() != "all":
        q = q.filter(FoundItem.location_name.ilike(f"%{location_name}%"))
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (FoundItem.item_name.ilike(term))
            | (FoundItem.description.ilike(term))
            | (FoundItem.location_name.ilike(term))
        )
    items = q.order_by(FoundItem.created_at.desc()).all()
    return [serialize_found_item(item, viewer) for item in items]


@router.get("/found-items/{item_id}", response_model=FoundItemPublicOut)
def get_found_item(
    item_id: int,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    item = db.query(FoundItem).filter(FoundItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Found item report not found.")
    return serialize_found_item(item, viewer)


@router.delete("/found-items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_found_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(FoundItem).filter(FoundItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Found item report not found.")
    if current_user.role != "admin" and item.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this report.")
    db.delete(item)
    db.commit()
    return None
