import pytest
from app.utils.geo import calculate_distance, is_within_radius


def test_distance_same_point():
    dist = calculate_distance(19.0760, 72.8777, 19.0760, 72.8777)
    assert dist == 0.0


def test_distance_mumbai_to_pune():
    dist = calculate_distance(19.0760, 72.8777, 18.5204, 73.8567)
    assert 110 < dist < 135


def test_distance_chennai_to_bangalore():
    dist = calculate_distance(13.0827, 80.2707, 12.9716, 77.5946)
    assert 280 < dist < 360


def test_geofence_inside():
    # Same point, 100m radius → inside
    assert is_within_radius(19.0760, 72.8777, 19.0760, 72.8777, radius_meters=100)


def test_geofence_very_close():
    # ~55m apart (tiny coordinate shift)
    assert is_within_radius(19.0760, 72.8777, 19.0765, 72.8777, radius_meters=100)


def test_geofence_outside():
    # Mumbai to Pune → definitely outside 100m
    assert not is_within_radius(19.0760, 72.8777, 18.5204, 73.8567, radius_meters=100)


def test_geofence_large_radius():
    # Mumbai to Pune with 200km radius → inside
    assert is_within_radius(19.0760, 72.8777, 18.5204, 73.8567, radius_meters=200_000)
