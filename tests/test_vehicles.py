import pytest


@pytest.mark.asyncio
async def test_create_vehicle(client, admin_token):
    response = await client.post(
        "/api/v1/vehicles",
        json={
            "vehicle_number": "TN01AB1234",
            "vehicle_type": "van",
            "capacity": 500.0,
            "fuel_type": "diesel",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["vehicle_number"] == "TN01AB1234"
    assert data["status"] == "available"


@pytest.mark.asyncio
async def test_list_vehicles(client, admin_token):
    await client.post(
        "/api/v1/vehicles",
        json={"vehicle_number": "MH01CD5678", "vehicle_type": "truck", "capacity": 2000.0, "fuel_type": "diesel"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    response = await client.get(
        "/api/v1/vehicles",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert len(response.json()) >= 1


@pytest.mark.asyncio
async def test_update_vehicle(client, admin_token):
    create = await client.post(
        "/api/v1/vehicles",
        json={"vehicle_number": "DL01EF9999", "vehicle_type": "car", "capacity": 200.0, "fuel_type": "petrol"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    vid = create.json()["id"]

    response = await client.put(
        f"/api/v1/vehicles/{vid}",
        json={"status": "maintenance"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "maintenance"


@pytest.mark.asyncio
async def test_delete_vehicle(client, admin_token):
    create = await client.post(
        "/api/v1/vehicles",
        json={"vehicle_number": "KA01GH1111", "vehicle_type": "motorcycle", "capacity": 50.0, "fuel_type": "petrol"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    vid = create.json()["id"]

    response = await client.delete(
        f"/api/v1/vehicles/{vid}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 204
