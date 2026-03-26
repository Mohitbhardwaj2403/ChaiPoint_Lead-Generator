"""Tests for shared schema helpers and LeadRequest defaults."""

from models.cities import all_city_values
from models.schemas import City, LeadRequest


def test_all_city_values_matches_enum():
    assert all_city_values() == [c.value for c in City]
    assert len(all_city_values()) == len(City)
    assert "Noida" in all_city_values()
    assert "Indore" in all_city_values()


def test_lead_request_cities_not_shared_between_instances():
    a = LeadRequest()
    b = LeadRequest()
    assert a.cities is not b.cities
    a.cities.append(City.MUMBAI)
    assert City.MUMBAI not in b.cities
