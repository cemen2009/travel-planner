from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app import crud, schemas
from app.database import get_db
from app.auth import get_current_user

router = APIRouter(
    prefix="/projects/{project_id}/places",
    tags=["Places"],
    dependencies=[Depends(get_current_user)]
)

@router.post("/", response_model=schemas.PlaceResponse, status_code=status.HTTP_201_CREATED)
def add_place_to_project(project_id: int, place: schemas.PlaceCreate, db: Session = Depends(get_db)):
    return crud.add_place_to_project(db=db, project_id=project_id, place_schema=place)


@router.get("/", response_model=List[schemas.PlaceResponse])
def read_places(
    project_id: int,
    skip: int = Query(0, ge=0, description="Skip parameter for pagination"),
    limit: int = Query(10, ge=1, le=100, description="Limit parameter for pagination"),
    visited: Optional[bool] = Query(None, description="Filter places by visited status"),
    db: Session = Depends(get_db)
):
    # Verify project exists first
    db_project = crud.get_project(db=db, project_id=project_id)
    if not db_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Travel project not found."
        )
    return crud.get_places(db=db, project_id=project_id, skip=skip, limit=limit, visited=visited)


@router.get("/{place_id}", response_model=schemas.PlaceResponse)
def read_place(project_id: int, place_id: int, db: Session = Depends(get_db)):
    db_place = crud.get_place(db=db, project_id=project_id, place_id=place_id)
    if db_place is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Place not found in this travel project."
        )
    return db_place


@router.patch("/{place_id}", response_model=schemas.PlaceResponse)
def update_place(project_id: int, place_id: int, place: schemas.PlaceUpdate, db: Session = Depends(get_db)):
    db_place = crud.update_place_in_project(
        db=db,
        project_id=project_id,
        place_id=place_id,
        place_update=place
    )
    if db_place is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Place not found in this travel project."
        )
    return db_place
