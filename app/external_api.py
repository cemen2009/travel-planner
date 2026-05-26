from datetime import datetime, timezone, timedelta
import httpx
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models import ArtworkCache
from app.config import CACHE_TTL_SECONDS, ART_INSTITUTE_API_URL

def fetch_and_validate_artwork(db: Session, external_id: str):
    # 1. Query the database cache table
    cached = db.query(ArtworkCache).filter(ArtworkCache.external_id == external_id).first()
    if cached:
        now = datetime.now(timezone.utc)
        # Ensure timezone compatibility (SQLite stores as naive datetime)
        cached_time = cached.cached_at.replace(tzinfo=timezone.utc) if cached.cached_at.tzinfo is None else cached.cached_at
        if now - cached_time < timedelta(seconds=CACHE_TTL_SECONDS):
            return {
                "title": cached.title,
                "artist_display": cached.artist_display
            }

    # 2. Cache miss or expired, call Art Institute of Chicago API
    url = f"{ART_INSTITUTE_API_URL}/{external_id}"
    params = {"fields": "id,title,artist_display"}
    
    try:
        response = httpx.get(url, params=params, timeout=5.0)
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to communicate with Art Institute of Chicago API: {str(exc)}"
        )

    if response.status_code == 404:
        raise HTTPException(
            status_code=400,
            detail=f"Place with external ID '{external_id}' does not exist in the Art Institute of Chicago API."
        )
    elif response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Art Institute of Chicago API returned status code {response.status_code}."
        )

    try:
        res_json = response.json()
        data = res_json.get("data")
        if not data or "title" not in data:
            raise ValueError("Missing 'data' or 'title' key in response")
        title = data.get("title") or "Unknown Title"
        artist_display = data.get("artist_display")
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Received invalid response structure from Art Institute of Chicago API."
        )

    # 3. Save to local SQLite cache table
    if cached:
        cached.title = title
        cached.artist_display = artist_display
        cached.cached_at = datetime.now(timezone.utc)
    else:
        new_cache = ArtworkCache(
            external_id=external_id,
            title=title,
            artist_display=artist_display,
            cached_at=datetime.now(timezone.utc)
        )
        db.add(new_cache)
    
    db.commit()
    
    return {
        "title": title,
        "artist_display": artist_display
    }
