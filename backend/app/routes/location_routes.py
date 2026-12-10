from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import CampusLocation, User
from app.schemas.schemas import CampusLocationCreate, CampusLocationOut
from app.services.auth import require_admin

router = APIRouter(prefix="/api/locations", tags=["Campus Locations"])


@router.get("", response_model=List[CampusLocationOut])
def list_locations(db: Session = Depends(get_db)):
    return db.query(CampusLocation).order_by(CampusLocation.name.asc()).all()


@router.post("", response_model=CampusLocationOut, status_code=status.HTTP_201_CREATED)
def create_location(
    payload: CampusLocationCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(CampusLocation).filter(CampusLocation.name == payload.name.strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A campus location with that name already exists.",
        )
    loc = CampusLocation(
        name=payload.name.strip(),
        building_code=payload.building_code,
        zone=payload.zone,
        latitude=payload.latitude,
        longitude=payload.longitude,
        nearby_locations=payload.nearby_locations,
        description=payload.description,
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)
    return loc


@router.put("/{location_id}", response_model=CampusLocationOut)
def update_location(
    location_id: int,
    payload: CampusLocationCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    loc = db.query(CampusLocation).filter(CampusLocation.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Campus location not found.")

    loc.name = payload.name.strip()
    loc.building_code = payload.building_code
    loc.zone = payload.zone
    loc.latitude = payload.latitude
    loc.longitude = payload.longitude
    loc.nearby_locations = payload.nearby_locations
    loc.description = payload.description
    db.commit()
    db.refresh(loc)
    return loc


@router.delete("/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_location(
    location_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    loc = db.query(CampusLocation).filter(CampusLocation.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Campus location not found.")
    db.delete(loc)
    db.commit()
    return None
