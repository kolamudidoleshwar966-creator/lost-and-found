from typing import Optional
from app.models.models import FoundItem, LostItem, User
from app.schemas.schemas import FoundItemPublicOut, LostItemPublicOut


def _mask_reporter_name(user: Optional[User]) -> str:
    if not user:
        return "Campus Member"
    parts = user.full_name.strip().split()
    if len(parts) >= 2:
        return f"{parts[0]} {parts[1][0]}."
    return parts[0]


def serialize_lost_item(item: LostItem, viewer: Optional[User]) -> LostItemPublicOut:
    is_privileged = bool(
        viewer and (viewer.role == "admin" or viewer.id == item.user_id)
    )
    return LostItemPublicOut(
        id=item.id,
        user_id=item.user_id,
        reporter_name=item.owner.full_name if is_privileged and item.owner else _mask_reporter_name(item.owner),
        item_name=item.item_name,
        category=item.category,
        description=item.description,
        image_path=item.image_path,
        date_lost=item.date_lost,
        time_lost=item.time_lost,
        location_name=item.location_name,
        status=item.status,
        extracted_keywords=item.extracted_keywords,
        image_features=item.image_features,
        created_at=item.created_at,
        identifying_details=item.identifying_details if is_privileged else None,
        contact_info=item.contact_info if is_privileged else None,
    )


def serialize_found_item(item: FoundItem, viewer: Optional[User]) -> FoundItemPublicOut:
    is_privileged = bool(
        viewer and (viewer.role == "admin" or viewer.id == item.user_id)
    )
    return FoundItemPublicOut(
        id=item.id,
        user_id=item.user_id,
        reporter_name=item.finder.full_name if is_privileged and item.finder else _mask_reporter_name(item.finder),
        item_name=item.item_name,
        category=item.category,
        description=item.description,
        image_path=item.image_path,
        date_found=item.date_found,
        time_found=item.time_found,
        location_name=item.location_name,
        status=item.status,
        extracted_keywords=item.extracted_keywords,
        image_features=item.image_features,
        created_at=item.created_at,
        private_details=item.private_details if is_privileged else None,
    )
