def test_user_profile(client):
    # 1. Get profile (first time -> assigns random avatar color)
    resp = client.get("/api/v1/users/profile")
    assert resp.status_code == 200
    data = resp.json()
    assert data["user_id"] == "user-test-1"
    assert "avatar_color" in data
    original_color = data["avatar_color"]

    # 2. Update avatar color
    new_color = "#2F5496"
    update_resp = client.put(f"/api/v1/users/profile?avatar_color={new_color.replace('#', '%23')}")
    assert update_resp.status_code == 200
    assert update_resp.json()["avatar_color"] == new_color

    # 3. Get profile again -> returns updated color
    get_again = client.get("/api/v1/users/profile")
    assert get_again.status_code == 200
    assert get_again.json()["avatar_color"] == new_color
