from tests.conftest import TEST_USER_1, TEST_USER_2


def test_create_and_get_recipe(client, set_user):
    # 1. Create recipe as User 1
    set_user(TEST_USER_1)
    payload = {
        "title": "Classic Pesto Pasta",
        "description": "Delicious basil pesto pasta",
        "prep_time_minutes": 15,
        "cook_time_minutes": 10,
        "servings": 4,
        "calories_per_serving": 420,
        "ingredients": [
            {"quantity": 300, "unit": "g", "name": "pasta"},
            {"quantity": 100, "unit": "g", "name": "pesto sauce"},
        ],
        "instructions": ["Boil pasta", "Mix with pesto", "Serve warm"],
    }
    response = client.post("/api/v1/recipes/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Classic Pesto Pasta"
    assert data["author_id"] == "user-test-1"
    recipe_id = data["id"]

    # 2. List recipes as User 1
    list_resp = client.get("/api/v1/recipes/")
    assert list_resp.status_code == 200
    recipes = list_resp.json()
    assert len(recipes) == 1
    assert recipes[0]["id"] == recipe_id

    # 3. Retrieve single recipe as User 1
    get_resp = client.get(f"/api/v1/recipes/{recipe_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["title"] == "Classic Pesto Pasta"

    # 4. Switch to User 2: attempts to retrieve User 1's recipe -> 403 Forbidden
    set_user(TEST_USER_2)
    u2_get = client.get(f"/api/v1/recipes/{recipe_id}")
    assert u2_get.status_code == 403

    # 5. User 2 lists recipes -> should be empty
    u2_list = client.get("/api/v1/recipes/")
    assert u2_list.status_code == 200
    assert len(u2_list.json()) == 0


def test_update_and_delete_recipe(client, set_user):
    # Create a recipe as User 1
    set_user(TEST_USER_1)
    payload = {"title": "Tomato Soup", "description": "Hot soup"}
    created = client.post("/api/v1/recipes/", json=payload).json()
    recipe_id = created["id"]

    # Switch to User 2: attempts to update -> 403
    set_user(TEST_USER_2)
    u2_update = client.put(
        f"/api/v1/recipes/{recipe_id}", json={"title": "Hacked Soup"}
    )
    assert u2_update.status_code == 403

    # Switch to User 1: updates title -> 200
    set_user(TEST_USER_1)
    update_resp = client.put(
        f"/api/v1/recipes/{recipe_id}", json={"title": "Creamy Tomato Soup"}
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["title"] == "Creamy Tomato Soup"

    # Switch to User 2: attempts to delete -> 403
    set_user(TEST_USER_2)
    u2_delete = client.delete(f"/api/v1/recipes/{recipe_id}")
    assert u2_delete.status_code == 403

    # Switch to User 1: deletes recipe -> 204
    set_user(TEST_USER_1)
    delete_resp = client.delete(f"/api/v1/recipes/{recipe_id}")
    assert delete_resp.status_code == 204

    # Verify recipe is gone
    get_resp = client.get(f"/api/v1/recipes/{recipe_id}")
    assert get_resp.status_code == 404


def test_public_recipe_sharing(client, set_user):
    # 1. Create recipe as User 1 with is_public=True
    set_user(TEST_USER_1)
    payload = {"title": "Shared Garlic Bread", "is_public": True}
    created = client.post("/api/v1/recipes/", json=payload).json()
    recipe_id = created["id"]
    assert created["is_public"] is True

    # 2. Retrieve as User 2 -> 200 OK because it is public
    set_user(TEST_USER_2)
    u2_get = client.get(f"/api/v1/recipes/{recipe_id}")
    assert u2_get.status_code == 200
    assert u2_get.json()["title"] == "Shared Garlic Bread"

    # 2b. Retrieve as unauthenticated guest -> 200 OK because it is public
    set_user(None)
    guest_get = client.get(f"/api/v1/recipes/{recipe_id}")
    assert guest_get.status_code == 200
    assert guest_get.json()["title"] == "Shared Garlic Bread"

    # 3. User 2 attempts to edit User 1's public recipe -> 403 Forbidden
    set_user(TEST_USER_2)
    u2_edit = client.put(
        f"/api/v1/recipes/{recipe_id}", json={"title": "Hacked Garlic Bread"}
    )
    assert u2_edit.status_code == 403

    # 4. User 1 updates recipe to is_public=False
    set_user(TEST_USER_1)
    update_resp = client.put(
        f"/api/v1/recipes/{recipe_id}", json={"is_public": False}
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["is_public"] is False

    # 5. User 2 attempts to retrieve newly private recipe -> 403 Forbidden
    set_user(TEST_USER_2)
    u2_get_private = client.get(f"/api/v1/recipes/{recipe_id}")
    assert u2_get_private.status_code == 403

