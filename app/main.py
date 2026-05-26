from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from app.database import engine, Base
from app.routes import projects, places

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Travel Planner API",
    description="A CRUD API for managing travel projects, verified places from the Art Institute of Chicago, and notes.",
    version="1.0.0"
)

# Register routes under /api/v1
app.include_router(projects.router, prefix="/api/v1")
app.include_router(places.router, prefix="/api/v1")

@app.get("/", include_in_schema=False)
def root():
    # Redirect root requests to Swagger documentation
    return RedirectResponse(url="/docs")
