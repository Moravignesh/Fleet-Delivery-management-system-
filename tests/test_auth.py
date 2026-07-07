import pytest


@pytest.mark.asyncio
async def test_register_user(client):
    response = await client.post("/api/v1/auth/register", json={
        "email": "dispatcher@test.com",
        "full_name": "Test Dispatcher",
        "password": "securepass123",
        "role": "dispatcher",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "dispatcher@test.com"
    assert data["role"] == "dispatcher"
    assert "id" in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    payload = {
        "email": "dup@test.com",
        "full_name": "Dup User",
        "password": "pass",
        "role": "dispatcher",
    }
    await client.post("/api/v1/auth/register", json=payload)
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"]


@pytest.mark.asyncio
async def test_login_success(client):
    await client.post("/api/v1/auth/register", json={
        "email": "login@test.com",
        "full_name": "Login User",
        "password": "testpass",
        "role": "dispatcher",
    })
    response = await client.post("/api/v1/auth/login", json={
        "email": "login@test.com",
        "password": "testpass",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await client.post("/api/v1/auth/register", json={
        "email": "wrong@test.com",
        "full_name": "Wrong User",
        "password": "correctpass",
        "role": "dispatcher",
    })
    response = await client.post("/api/v1/auth/login", json={
        "email": "wrong@test.com",
        "password": "wrongpass",
    })
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user(client, admin_token):
    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "admin@test.com"


@pytest.mark.asyncio
async def test_refresh_token(client):
    await client.post("/api/v1/auth/register", json={
        "email": "refresh@test.com",
        "full_name": "Refresh User",
        "password": "pass",
        "role": "dispatcher",
    })
    login = await client.post("/api/v1/auth/login", json={
        "email": "refresh@test.com",
        "password": "pass",
    })
    refresh_token = login.json()["refresh_token"]

    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    assert "access_token" in response.json()
