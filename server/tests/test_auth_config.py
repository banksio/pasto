def test_auth_config_endpoint(client):
    response = client.get("/api/v1/auth/config")
    assert response.status_code == 200
    data = response.json()
    assert "authority" in data
    assert "client_id" in data
    assert "oidc_issuer" in data
    assert "oidc_client_id" in data
    assert data["authority"] == "https://identity.localhost"
    assert data["client_id"] == "pasto-app"
