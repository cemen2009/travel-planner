# Travel Planner CRUD Application

A robust RESTful API built with **FastAPI**, **SQLAlchemy**, and **SQLite** that enables travellers to plan trips, import and validate places from the public **Art Institute of Chicago API**, add travel notes, and track project completion.

---

## Features

- **Travel Projects CRUD**: Create, update, delete, get, and list travel projects (Name, Description, Start Date).
- **Project Places CRUD**:
  - Create a project with places in a single request.
  - Add places to an existing project (by external artwork ID).
  - Update travel notes and visited status for each place.
- **Third-Party API Validation**: Validates that artwork/places exist in the [Art Institute of Chicago API](https://api.artic.edu/docs/) before saving them.
- **API Caching**: Uses a database-backed cache (`artwork_cache` table) with customizable Time-To-Live (TTL) to avoid redundant requests to the external API and optimize performance.
- **Business Logic Validations**:
  - Limit projects to a maximum of **10 places**.
  - Prevent adding duplicate external places to the same project.
  - Automatic project completion: A project is marked as `completed` only when all of its places are marked as `visited` (requires at least 1 place).
  - Prevent deleting projects if any associated places have been marked as `visited`.
- **Basic Authentication**: Secures all API endpoints with HTTP Basic Authentication.
- **Filtering & Pagination**:
  - Filter projects by `name` (case-insensitive search) and `completed` status.
  - Filter places by `visited` status.
  - Paginate results using `limit` and `skip`.
- **Containerization**: Full Docker and docker-compose configurations.
- **Testing Suite**: Automated testing with `pytest` and mocked API boundaries.

---

## Directory Structure

```
travel-planner/
├── app/
│   ├── routes/
│   │   ├── places.py        # Place endpoints (nested under projects)
│   │   └── projects.py      # Project endpoints
│   ├── auth.py              # HTTP Basic Auth security layer
│   ├── config.py            # Environment configurations
│   ├── crud.py              # SQL database transactions & validations
│   ├── database.py          # SQLAlchemy connection & session utility
│   ├── external_api.py      # Art Institute API verification and local cache
│   ├── main.py              # App bootstrapper
│   └── models.py            # SQLAlchemy models (Project, Place, ArtworkCache)
├── tests/
│   ├── conftest.py          # Database & client fixtures
│   ├── test_places.py       # Places integration & logic tests
│   └── test_projects.py     # Projects integration & logic tests
├── Dockerfile               # Slim Dockerfile configuration
├── docker-compose.yml       # Docker compose orchestration
├── postman_collection.json  # Complete API request collections
├── requirements.txt         # Package dependencies
└── README.md                # Documentation (this file)
```

---

## Getting Started

### Environment Variables

The application can be configured using environment variables (or by placing a `.env` file in the root directory):

| Variable | Description | Default |
| :--- | :--- | :--- |
| `DATABASE_URL` | SQLAlchemy database connection URI | `sqlite:///./travel_planner.db` |
| `BASIC_AUTH_USERNAME` | Username for HTTP Basic Authentication | `admin` |
| `BASIC_AUTH_PASSWORD` | Password for HTTP Basic Authentication | `travelplanner2026` |
| `CACHE_TTL_SECONDS` | Time to live for artwork cache in seconds | `86400` (24 hours) |

---

### Option 1: Running Locally (Python)

#### 1. Prerequisites
Ensure you have Python 3.10+ installed.

#### 2. Install Dependencies
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

#### 3. Run the App
```bash
uvicorn app.main:app --reload --port 8000
```
The server will start at **`http://localhost:8000`**.

---

### Option 2: Running with Docker Compose

To spin up the service in a container with a persistent data volume:

```bash
docker compose up --build -d
```
The server will start at **`http://localhost:8000`**. The SQLite database is safely persisted inside a Docker volume named `travel_data`.

---

## API Documentation & Exploration

### Interactive Swagger UI (OpenAPI)
When the application is running, visit:
👉 **[http://localhost:8000/docs](http://localhost:8000/docs)**

This provides an interactive UI to test all endpoints. Click the **Authorize** button in the top right corner and log in with your Basic Auth credentials:
- **Username**: `admin`
- **Password**: `travelplanner2026`

### Postman Collection
A pre-configured Postman Collection is provided in [postman_collection.json](./postman_collection.json).
1. Open Postman.
2. Click **Import** and select the `postman_collection.json` file.
3. The collection is configured with collection-wide Basic Authentication variables (`username`, `password`) and `baseUrl`. You can adjust these variables in the collection settings.

---

## Running the Tests

To run the automated tests using the test suite (configured to use an in-memory/isolated SQLite test database):

```bash
python -m pytest -v
```
All unit tests mock external requests to the Art Institute API to ensure they are fast, isolated, and reliable.
