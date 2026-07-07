import pytest


DELIVERY_PAYLOAD = {
    "customer_name": "John Doe",
    "customer_email": "john@example.com",
    "customer_phone": "+91-9876543210",
    "pickup_address": "123 Warehouse Road, Mumbai",
    "pickup_lat": 19.0760,
    "pickup_lng": 72.8777,
    "delivery_address": "456 Customer Lane, Pune",
    "delivery_lat": 18.5204,
    "delivery_lng": 73.8567,
    "package_weight": 5.5,
    "package_description": "Electronics",
    "priority": "high",
}


@pytest.mark.asyncio
async def test_create_delivery(client, admin_token):
    response = await client.post(
        "/api/v1/deliveries",
        json=DELIVERY_PAYLOAD,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["customer_name"] == "John Doe"
    assert data["status"] == "pending"
    assert data["order_number"].startswith("ORD-")


@pytest.mark.asyncio
async def test_list_deliveries(client, admin_token):
    await client.post(
        "/api/v1/deliveries",
        json=DELIVERY_PAYLOAD,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    response = await client.get(
        "/api/v1/deliveries",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_get_delivery_by_id(client, admin_token):
    create = await client.post(
        "/api/v1/deliveries",
        json=DELIVERY_PAYLOAD,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    did = create.json()["id"]

    response = await client.get(
        f"/api/v1/deliveries/{did}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.json()["id"] == did


@pytest.mark.asyncio
async def test_cancel_delivery(client, admin_token):
    create = await client.post(
        "/api/v1/deliveries",
        json=DELIVERY_PAYLOAD,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    did = create.json()["id"]

    response = await client.post(
        f"/api/v1/deliveries/{did}/cancel",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_filter_deliveries_by_status(client, admin_token):
    await client.post(
        "/api/v1/deliveries",
        json=DELIVERY_PAYLOAD,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    response = await client.get(
        "/api/v1/deliveries?status=pending",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    for d in response.json():
        assert d["status"] == "pending"


@pytest.mark.asyncio
async def test_geo_utility():
    from app.utils.geo import calculate_distance, is_within_radius

    # Mumbai to Pune: ~150 km
    dist = calculate_distance(19.0760, 72.8777, 18.5204, 73.8567)
    assert 110 < dist < 135

    # Same point
    assert is_within_radius(19.0760, 72.8777, 19.0760, 72.8777, radius_meters=10)
    # Far point
    assert not is_within_radius(19.0760, 72.8777, 18.5204, 73.8567, radius_meters=100)
