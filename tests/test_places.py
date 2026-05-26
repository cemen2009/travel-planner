from unittest.mock import patch

@patch("app.crud.fetch_and_validate_artwork")
def test_add_place_to_project(mock_fetch, client, auth_headers):
    mock_fetch.return_value = {"title": "Rome Artwork", "artist_display": "Italian Artist"}
    
    # Create project
    proj_res = client.post("/api/v1/projects/", json={"name": "Vacation"}, headers=auth_headers)
    project_id = proj_res.json()["id"]
    
    # Add place
    payload = {"external_id": "8888", "notes": "Must see monument"}
    place_res = client.post(
        f"/api/v1/projects/{project_id}/places/",
        json=payload,
        headers=auth_headers
    )
    assert place_res.status_code == 201
    data = place_res.json()
    assert data["external_id"] == "8888"
    assert data["title"] == "Rome Artwork"
    assert data["visited"] is False


@patch("app.crud.fetch_and_validate_artwork")
def test_prevent_duplicate_places(mock_fetch, client, auth_headers):
    mock_fetch.return_value = {"title": "Artwork A", "artist_display": "Artist A"}
    
    proj_res = client.post("/api/v1/projects/", json={"name": "Paris Trip"}, headers=auth_headers)
    project_id = proj_res.json()["id"]
    
    # Add once
    res1 = client.post(
        f"/api/v1/projects/{project_id}/places/",
        json={"external_id": "111"},
        headers=auth_headers
    )
    assert res1.status_code == 201
    
    # Add twice
    res2 = client.post(
        f"/api/v1/projects/{project_id}/places/",
        json={"external_id": "111"},
        headers=auth_headers
    )
    assert res2.status_code == 400
    assert "already in the project" in res2.json()["detail"]


@patch("app.crud.fetch_and_validate_artwork")
def test_enforce_places_limit(mock_fetch, client, auth_headers):
    mock_fetch.return_value = {"title": "Art", "artist_display": "Artist"}
    
    proj_res = client.post("/api/v1/projects/", json={"name": "Limit Test"}, headers=auth_headers)
    project_id = proj_res.json()["id"]
    
    # Add 10 places
    for i in range(10):
        res = client.post(
            f"/api/v1/projects/{project_id}/places/",
            json={"external_id": f"id_{i}"},
            headers=auth_headers
        )
        assert res.status_code == 201
        
    # Attempt 11th place
    res_11 = client.post(
        f"/api/v1/projects/{project_id}/places/",
        json={"external_id": "id_11"},
        headers=auth_headers
    )
    assert res_11.status_code == 400
    assert "Limit of 10 places per project exceeded" in res_11.json()["detail"]


@patch("app.crud.fetch_and_validate_artwork")
def test_project_completion_logic(mock_fetch, client, auth_headers):
    mock_fetch.return_value = {"title": "Art", "artist_display": "Artist"}
    
    proj_res = client.post("/api/v1/projects/", json={"name": "Tracking status"}, headers=auth_headers)
    project_id = proj_res.json()["id"]
    
    # Add 2 places
    p1 = client.post(f"/api/v1/projects/{project_id}/places/", json={"external_id": "1"}, headers=auth_headers).json()
    p2 = client.post(f"/api/v1/projects/{project_id}/places/", json={"external_id": "2"}, headers=auth_headers).json()
    
    # Verify project is NOT completed
    proj = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers).json()
    assert proj["completed"] is False
    
    # Mark first place visited
    client.patch(
        f"/api/v1/projects/{project_id}/places/{p1['id']}",
        json={"visited": True},
        headers=auth_headers
    )
    proj = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers).json()
    assert proj["completed"] is False
    
    # Mark second place visited -> project should automatically complete
    client.patch(
        f"/api/v1/projects/{project_id}/places/{p2['id']}",
        json={"visited": True},
        headers=auth_headers
    )
    proj = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers).json()
    assert proj["completed"] is True
    
    # Add third place (unvisited) -> project completed should revert to False
    client.post(f"/api/v1/projects/{project_id}/places/", json={"external_id": "3"}, headers=auth_headers)
    proj = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers).json()
    assert proj["completed"] is False


@patch("app.crud.fetch_and_validate_artwork")
def test_block_deletion_when_place_visited(mock_fetch, client, auth_headers):
    mock_fetch.return_value = {"title": "Art", "artist_display": "Artist"}
    
    proj_res = client.post("/api/v1/projects/", json={"name": "Delete Test"}, headers=auth_headers)
    project_id = proj_res.json()["id"]
    
    # Add place and mark as visited
    p = client.post(f"/api/v1/projects/{project_id}/places/", json={"external_id": "1"}, headers=auth_headers).json()
    client.patch(f"/api/v1/projects/{project_id}/places/{p['id']}", json={"visited": True}, headers=auth_headers)
    
    # Try deleting project
    del_res = client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert del_res.status_code == 400
    assert "Cannot delete a travel project if any of its places are already marked as visited" in del_res.json()["detail"]
    
    # Mark place unvisited
    client.patch(f"/api/v1/projects/{project_id}/places/{p['id']}", json={"visited": False}, headers=auth_headers)
    
    # Try deleting again -> should succeed
    del_res = client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert del_res.status_code == 200
