import pytest


@pytest.mark.asyncio
async def test_create_driver(client, admin_token):
    # First create a vehicle
    v = await client.post(
        "/api/v1/vehicles",
        json={"vehicle_number": "TN99ZZ0001", "vehicle_type": "van", "capacity": 300.0, "fuel_type": "diesel"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert v.status_code == 201
    vid = v.json()["id"]

    response = await client.post(
        "/api/v1/drivers",
        json={
            "driver_name": "Suresh Babu",
            "license_number": "TN2023DL9999",
            "phone_number": "+91-9000000001",
            "email": "suresh@fleet.com",
            "password": "driverpass",
            "vehicle_id": vid,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["driver_name"] == "Suresh Babu"
    assert data["availability_status"] == "offline"
    assert data["is_suspended"] == False


@pytest.mark.asyncio
async def test_list_drivers(client, admin_token):
    response = await client.get(
        "/api/v1/drivers",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_suspend_driver(client, admin_token):
    # Create a vehicle and driver
    v = await client.post(
        "/api/v1/vehicles",
        json={"vehicle_number": "TN88AA2222", "vehicle_type": "car", "capacity": 150.0, "fuel_type": "petrol"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    vid = v.json()["id"]

    d = await client.post(
        "/api/v1/drivers",
        json={
            "driver_name": "Arjun Singh",
            "license_number": "KA2023DL5555",
            "phone_number": "+91-9111111111",
            "email": "arjun@fleet.com",
            "password": "pass123",
            "vehicle_id": vid,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    did = d.json()["id"]

    response = await client.post(
        f"/api/v1/drivers/{did}/suspend",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.json()["is_suspended"] == True
    assert response.json()["availability_status"] == "suspended"


@pytest.mark.asyncio
async def test_driver_role_blocked_from_driver_mgmt(client):
    # Register a dispatcher (not admin)
    await client.post("/api/v1/auth/register", json={
        "email": "disp99@fleet.com", "full_name": "Disp", "password": "pass", "role": "dispatcher"
    })
    login = await client.post("/api/v1/auth/login", json={"email": "disp99@fleet.com", "password": "pass"})
    disp_token = login.json()["access_token"]

    # Dispatcher cannot create drivers
    response = await client.post(
        "/api/v1/drivers",
        json={
            "driver_name": "X", "license_number": "XX1", "phone_number": "0",
            "email": "x@x.com", "password": "p"
        },
        headers={"Authorization": f"Bearer {disp_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_analytics_dashboard(client, admin_token):
    response = await client.get(
        "/api/v1/analytics/dashboard",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "total_deliveries" in data
    assert "active_drivers" in data
    assert "delivery_success_rate" in data
    assert "vehicle_utilization" in data


@pytest.mark.asyncio
async def test_analytics_deliveries(client, admin_token):
    response = await client.get(
        "/api/v1/analytics/deliveries",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "by_status" in data
    assert "by_priority" in data
    assert "average_weight" in data
