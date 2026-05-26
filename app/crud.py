from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status
from app import models, schemas
from app.external_api import fetch_and_validate_artwork

# Helper to recalculate and save project completion status
def recalculate_project_status(db: Session, project_id: int):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        return
    
    # Reload places relationship
    places = db.query(models.Place).filter(models.Place.project_id == project_id).all()
    if not places:
        project.completed = False
    else:
        project.completed = all(p.visited for p in places)
    
    db.add(project)
    db.commit()
    db.refresh(project)


# --- Project CRUD ---

def get_project(db: Session, project_id: int):
    return db.query(models.Project).filter(models.Project.id == project_id).first()


def get_projects(db: Session, skip: int = 0, limit: int = 100, name: str = None, completed: bool = None):
    query = db.query(models.Project)
    
    if name:
        query = query.filter(models.Project.name.icontains(name))
    
    if completed is not None:
        query = query.filter(models.Project.completed == completed)
        
    return query.offset(skip).limit(limit).all()


def create_project(db: Session, project_schema: schemas.ProjectCreate):
    # 1. Create project instance
    db_project = models.Project(
        name=project_schema.name,
        description=project_schema.description,
        start_date=project_schema.start_date,
        completed=False
    )
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    
    # 2. Add places if provided
    if project_schema.places:
        # Pydantic schema validates max_length=10 and duplicates, but let's check
        if len(project_schema.places) > 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A project cannot contain more than 10 places."
            )
            
        for place_in in project_schema.places:
            # Validate with external API
            artwork = fetch_and_validate_artwork(db, place_in.external_id)
            
            db_place = models.Place(
                project_id=db_project.id,
                external_id=place_in.external_id,
                title=artwork["title"],
                artist_display=artwork["artist_display"],
                notes=place_in.notes,
                visited=False
            )
            db.add(db_place)
            
        db.commit()
        db.refresh(db_project)
        recalculate_project_status(db, db_project.id)
        
    return db_project


def update_project(db: Session, project_id: int, project_update: schemas.ProjectUpdate):
    db_project = get_project(db, project_id)
    if not db_project:
        return None
        
    update_data = project_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_project, key, value)
        
    db.commit()
    db.refresh(db_project)
    return db_project


def delete_project(db: Session, project_id: int):
    db_project = get_project(db, project_id)
    if not db_project:
        return None
        
    # Check if any places are marked as visited
    visited_count = db.query(models.Place).filter(
        models.Place.project_id == project_id,
        models.Place.visited == True
    ).count()
    
    if visited_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete a travel project if any of its places are already marked as visited."
        )
        
    db.delete(db_project)
    db.commit()
    return db_project


# --- Place CRUD ---

def get_place(db: Session, project_id: int, place_id: int):
    return db.query(models.Place).filter(
        models.Place.project_id == project_id,
        models.Place.id == place_id
    ).first()


def get_places(db: Session, project_id: int, skip: int = 0, limit: int = 100, visited: bool = None):
    query = db.query(models.Place).filter(models.Place.project_id == project_id)
    
    if visited is not None:
        query = query.filter(models.Place.visited == visited)
        
    return query.offset(skip).limit(limit).all()


def add_place_to_project(db: Session, project_id: int, place_schema: schemas.PlaceCreate):
    # 1. Verify project exists
    db_project = get_project(db, project_id)
    if not db_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found."
        )
        
    # 2. Check maximum places limit (max 10)
    current_count = db.query(models.Place).filter(models.Place.project_id == project_id).count()
    if current_count >= 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot add place. Limit of 10 places per project exceeded."
        )
        
    # 3. Check for duplicates (prevent adding same external place twice to same project)
    existing_place = db.query(models.Place).filter(
        models.Place.project_id == project_id,
        models.Place.external_id == place_schema.external_id
    ).first()
    if existing_place:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This place is already in the project."
        )
        
    # 4. Validate with Art Institute of Chicago API
    artwork = fetch_and_validate_artwork(db, place_schema.external_id)
    
    # 5. Create Place
    db_place = models.Place(
        project_id=project_id,
        external_id=place_schema.external_id,
        title=artwork["title"],
        artist_display=artwork["artist_display"],
        notes=place_schema.notes,
        visited=False
    )
    db.add(db_place)
    db.commit()
    db.refresh(db_place)
    
    # 6. Recalculate project status (will be False since a new unvisited place is added)
    recalculate_project_status(db, project_id)
    
    return db_place


def update_place_in_project(db: Session, project_id: int, place_id: int, place_update: schemas.PlaceUpdate):
    db_place = get_place(db, project_id, place_id)
    if not db_place:
        return None
        
    update_data = place_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_place, key, value)
        
    db.commit()
    db.refresh(db_place)
    
    # Recalculate project status after updating place (visited status changes)
    recalculate_project_status(db, project_id)
    
    return db_place
