import pytest


@pytest.mark.asyncio
async def test_full_delivery_workflow(client, admin_token):
    """
    Full end-to-end: create vehicle → create driver → create delivery
    → assign → update status through all states → delivered
    """
    headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Create vehicle
    v = await client.post("/api/v1/vehicles", headers=headers, json={
        "vehicle_number": "WF01TEST001",
        "vehicle_type": "van",
        "capacity": 800.0,
        "fuel_type": "diesel",
    })
    assert v.status_code == 201
    vehicle_id = v.json()["id"]

    # 2. Create driver
    d = await client.post("/api/v1/drivers", headers=headers, json={
        "driver_name": "Workflow Driver",
        "license_number": "WF2024DL001",
        "phone_number": "+91-9000000099",
        "email": "wf.driver@fleet.com",
        "password": "wfpass",
        "vehicle_id": vehicle_id,
    })
    assert d.status_code == 201
    driver_id = d.json()["id"]

    # 3. Create delivery
    delivery = await client.post("/api/v1/deliveries", headers=headers, json={
        "customer_name": "Workflow Customer",
        "customer_email": "wf@customer.com",
        "pickup_address": "Warehouse Alpha",
        "pickup_lat": 19.0760,
        "pickup_lng": 72.8777,
        "delivery_address": "Customer Beta",
        "delivery_lat": 18.5204,
        "delivery_lng": 73.8567,
        "package_weight": 10.0,
        "priority": "normal",
    })
    assert delivery.status_code == 201
    delivery_data = delivery.json()
    delivery_id = delivery_data["id"]
    assert delivery_data["status"] == "pending"
    assert delivery_data["order_number"].startswith("ORD-")

    # 4. Assign driver + vehicle
    assign = await client.post(
        f"/api/v1/deliveries/{delivery_id}/assign",
        headers=headers,
        json={"driver_id": driver_id, "vehicle_id": vehicle_id},
    )
    assert assign.status_code == 200
    assign_data = assign.json()
    assert assign_data["status"] == "assigned"
    assert assign_data["driver_id"] == driver_id
    assert assign_data["vehicle_id"] == vehicle_id
    assert assign_data["assigned_at"] is not None
    # Distance Mumbai→Pune should be ~150 km
    assert assign_data["estimated_distance"] is not None
    assert 100 < assign_data["estimated_distance"] < 150

    # 5. Driver picks up
    pickup = await client.put(
        f"/api/v1/deliveries/{delivery_id}",
        headers=headers,
        json={"status": "picked_up"},
    )
    assert pickup.status_code == 200
    assert pickup.json()["status"] == "picked_up"
    assert pickup.json()["picked_up_at"] is not None

    # 6. In transit
    transit = await client.put(
        f"/api/v1/deliveries/{delivery_id}",
        headers=headers,
        json={"status": "in_transit"},
    )
    assert transit.status_code == 200
    assert transit.json()["status"] == "in_transit"

    # 7. Delivered
    done = await client.put(
        f"/api/v1/deliveries/{delivery_id}",
        headers=headers,
        json={"status": "delivered"},
    )
    assert done.status_code == 200
    assert done.json()["status"] == "delivered"
    assert done.json()["delivered_at"] is not None

    # 8. Cannot update a delivered delivery
    bad = await client.put(
        f"/api/v1/deliveries/{delivery_id}",
        headers=headers,
        json={"status": "cancelled"},
    )
    assert bad.status_code == 400


@pytest.mark.asyncio
async def test_delivery_filter_by_order_number(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}

    d = await client.post("/api/v1/deliveries", headers=headers, json={
        "customer_name": "Filter Test",
        "pickup_address": "X", "delivery_address": "Y",
        "package_weight": 1.0,
    })
    order_num = d.json()["order_number"]

    response = await client.get(
        f"/api/v1/deliveries?order_number={order_num}",
        headers=headers,
    )
    assert response.status_code == 200
    results = response.json()
    assert any(r["order_number"] == order_num for r in results)


@pytest.mark.asyncio
async def test_cannot_assign_suspended_driver(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}

    v = await client.post("/api/v1/vehicles", headers=headers, json={
        "vehicle_number": "SUS01VV999",
        "vehicle_type": "car", "capacity": 100.0, "fuel_type": "petrol",
    })
    vehicle_id = v.json()["id"]

    d = await client.post("/api/v1/drivers", headers=headers, json={
        "driver_name": "Suspended Driver",
        "license_number": "SUS2024DL999",
        "phone_number": "+91-9999999999",
        "email": "suspended@fleet.com",
        "password": "pass",
        "vehicle_id": vehicle_id,
    })
    driver_id = d.json()["id"]

    # Suspend driver
    await client.post(f"/api/v1/drivers/{driver_id}/suspend", headers=headers)

    # Create delivery
    delivery = await client.post("/api/v1/deliveries", headers=headers, json={
        "customer_name": "Test", "pickup_address": "A",
        "delivery_address": "B", "package_weight": 1.0,
    })
    delivery_id = delivery.json()["id"]

    # Try to assign suspended driver
    resp = await client.post(
        f"/api/v1/deliveries/{delivery_id}/assign",
        headers=headers,
        json={"driver_id": driver_id, "vehicle_id": vehicle_id},
    )
    assert resp.status_code == 400
    assert "suspended" in resp.json()["detail"].lower()
