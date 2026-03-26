"""FastAPI request models — no shared mutable defaults."""

from api.main import PipelineRequest
from models.cities import all_city_values


def test_pipeline_request_default_cities_factory():
    a = PipelineRequest()
    b = PipelineRequest()
    assert a.cities == all_city_values()
    assert a.cities is not b.cities
    a.cities.append("should-not-leak")
    assert len(b.cities) == len(all_city_values())
