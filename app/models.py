from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    start_date = Column(Date, nullable=True)
    completed = Column(Boolean, default=False, nullable=False)

    # Relationship to project places
    places = relationship(
        "Place",
        back_populates="project",
        cascade="all, delete-orphan",
        passive_deletes=True
    )


class Place(Base):
    __tablename__ = "places"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    external_id = Column(String, nullable=False)
    title = Column(String, nullable=False)
    artist_display = Column(String, nullable=True)
    notes = Column(String, default="", nullable=True)
    visited = Column(Boolean, default=False, nullable=False)

    # Relationship back to project
    project = relationship("Project", back_populates="places")


class ArtworkCache(Base):
    __tablename__ = "artwork_cache"

    external_id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    artist_display = Column(String, nullable=True)
    cached_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
