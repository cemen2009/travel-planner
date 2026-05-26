from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app import crud, schemas
from app.database import get_db
from app.auth import get_current_user

router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
    dependencies=[Depends(get_current_user)]
)

@router.post("/", response_model=schemas.ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(project: schemas.ProjectCreate, db: Session = Depends(get_db)):
    return crud.create_project(db=db, project_schema=project)


@router.get("/", response_model=List[schemas.ProjectResponse])
def read_projects(
    skip: int = Query(0, ge=0, description="Number of items to skip for pagination"),
    limit: int = Query(10, ge=1, le=100, description="Max number of items to return"),
    name: Optional[str] = Query(None, description="Filter projects by name (case-insensitive partial match)"),
    completed: Optional[bool] = Query(None, description="Filter projects by completion status"),
    db: Session = Depends(get_db)
):
    return crud.get_projects(db=db, skip=skip, limit=limit, name=name, completed=completed)


@router.get("/{project_id}", response_model=schemas.ProjectResponse)
def read_project(project_id: int, db: Session = Depends(get_db)):
    db_project = crud.get_project(db=db, project_id=project_id)
    if db_project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Travel project not found."
        )
    return db_project


@router.put("/{project_id}", response_model=schemas.ProjectResponse)
def update_project(project_id: int, project: schemas.ProjectUpdate, db: Session = Depends(get_db)):
    db_project = crud.update_project(db=db, project_id=project_id, project_update=project)
    if db_project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Travel project not found."
        )
    return db_project


@router.delete("/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    db_project = crud.delete_project(db=db, project_id=project_id)
    if db_project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Travel project not found."
        )
    return {"message": "Travel project deleted successfully"}
