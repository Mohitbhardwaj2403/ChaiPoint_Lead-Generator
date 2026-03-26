"""Tests for machine count business rules."""

import pytest

from agents.machine_predictor import MachinePredictorAgent


@pytest.fixture
def predictor():
    return MachinePredictorAgent()


def test_machines_minimum_one(predictor):
    company = {"name": "X", "employee_count": 0}
    out = predictor.predict(company.copy())
    assert out["machines_recommended"] == 1


@pytest.mark.parametrize(
    "employees,expected",
    [
        (80, 1),
        (81, 2),
        (160, 2),
        (400, 5),
        (850, 11),
    ],
)
def test_machines_ceil_ratio(predictor, employees, expected):
    company = {"name": "Co", "employee_count": employees}
    out = predictor.predict(company)
    assert out["machines_recommended"] == expected
