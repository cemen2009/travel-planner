from unittest.mock import patch

def test_auth_required(client):
    # Request without auth headers should return 401
    response = client.get("/api/v1/projects/")
    assert response.status_code == 401


def test_create_project_without_places(client, auth_headers):
    payload = {
        "name": "Trip to Rome",
        "description": "Historical landmarks tour",
        "start_date": "2026-09-01"
    }
    response = client.post("/api/v1/projects/", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Trip to Rome"
    assert data["description"] == "Historical landmarks tour"
    assert data["completed"] is False
    assert "id" in data


@patch("app.crud.fetch_and_validate_artwork")
def test_create_project_with_places(mock_fetch, client, auth_headers):
    # Mock external API response
    mock_fetch.return_value = {
        "title": "Colosseum Artwork",
        "artist_display": "Roman Master"
    }
    
    payload = {
        "name": "Chicago Museums",
        "description": "Art tour",
        "start_date": "2026-06-15",
        "places": [
            {"external_id": "129884", "notes": "Must see!"},
            {"external_id": "12345", "notes": "Beautiful painting."}
        ]
    }
    
    response = client.post("/api/v1/projects/", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert len(data["places"]) == 2
    assert data["places"][0]["title"] == "Colosseum Artwork"
    assert data["places"][0]["external_id"] == "129884"
    assert data["places"][0]["visited"] is False
    assert data["completed"] is False
    
    # Check that external API client was called twice
    assert mock_fetch.call_count == 2


def test_create_project_duplicate_places(client, auth_headers):
    # Pydantic schema level check for duplicate external_ids
    payload = {
        "name": "Invalid Duplicate Project",
        "places": [
            {"external_id": "129884", "notes": "One"},
            {"external_id": "129884", "notes": "Two"}
        ]
    }
    response = client.post("/api/v1/projects/", json=payload, headers=auth_headers)
    assert response.status_code == 422
    assert "Duplicate external place IDs are not allowed" in response.text


def test_create_project_too_many_places(client, auth_headers):
    # Pydantic schema validation for max 10 places
    payload = {
        "name": "Too Many Places",
        "places": [{"external_id": str(i), "notes": ""} for i in range(11)]
    }
    response = client.post("/api/v1/projects/", json=payload, headers=auth_headers)
    assert response.status_code == 422
    assert "at most 10 items" in response.text


def test_read_projects_pagination_and_filtering(client, auth_headers):
    # Setup multiple projects
    client.post("/api/v1/projects/", json={"name": "A_Paris"}, headers=auth_headers)
    client.post("/api/v1/projects/", json={"name": "B_Tokyo"}, headers=auth_headers)
    client.post("/api/v1/projects/", json={"name": "C_Cairo"}, headers=auth_headers)

    # Test filtering by name
    response = client.get("/api/v1/projects/?name=Tokyo", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "B_Tokyo"

    # Test pagination
    response = client.get("/api/v1/projects/?limit=2&skip=1", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_update_project(client, auth_headers):
    create_res = client.post("/api/v1/projects/", json={"name": "Old Name"}, headers=auth_headers)
    project_id = create_res.json()["id"]

    update_res = client.put(
        f"/api/v1/projects/{project_id}",
        json={"name": "New Name", "description": "Updated Desc"},
        headers=auth_headers
    )
    assert update_res.status_code == 200
    data = update_res.json()
    assert data["name"] == "New Name"
    assert data["description"] == "Updated Desc"


def test_delete_project_without_visited_places(client, auth_headers):
    create_res = client.post("/api/v1/projects/", json={"name": "To Delete"}, headers=auth_headers)
    project_id = create_res.json()["id"]

    delete_res = client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert delete_res.status_code == 200
    
    # Confirm it's gone
    get_res = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert get_res.status_code == 404
