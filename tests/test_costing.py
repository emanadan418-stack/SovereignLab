"""Tests for cost calculator."""
import pytest
from src.costing.calculator import CostInputs, calculate


def test_basic_calculation():
    inputs = CostInputs(
        api_input_price_per_1m=3.0,
        api_output_price_per_1m=15.0,
        monthly_input_tokens=1_000_000,
        monthly_output_tokens=500_000,
        hardware_cost=1200.0,
        hardware_lifetime_years=3.0,
        electricity_kwh_price=0.12,
        power_consumption_w=65.0,
        inference_hours_per_month=50.0,
        maintenance_per_month=10.0,
    )
    result = calculate(inputs)
    # API: 3.0 + 7.5 = 10.5
    assert abs(result.monthly_api_cost - 10.5) < 0.01
    # Electricity: 65 * 50 / 1000 * 0.12 = 0.39
    assert abs(result.monthly_local_operating - (0.39 + 10.0)) < 0.1
    assert result.is_estimate is True


def test_break_even_exists_when_api_more_expensive():
    inputs = CostInputs(
        api_input_price_per_1m=10.0,
        api_output_price_per_1m=30.0,
        monthly_input_tokens=10_000_000,
        monthly_output_tokens=5_000_000,
        hardware_cost=1200.0,
        hardware_lifetime_years=3.0,
        electricity_kwh_price=0.10,
        power_consumption_w=65.0,
        inference_hours_per_month=200.0,
        maintenance_per_month=5.0,
    )
    result = calculate(inputs)
    assert result.break_even_months is not None
    assert result.break_even_months > 0


def test_no_break_even_when_local_more_expensive():
    inputs = CostInputs(
        api_input_price_per_1m=0.001,
        api_output_price_per_1m=0.001,
        monthly_input_tokens=100,
        monthly_output_tokens=100,
        hardware_cost=5000.0,
        hardware_lifetime_years=3.0,
        electricity_kwh_price=0.30,
        power_consumption_w=200.0,
        inference_hours_per_month=720.0,
        maintenance_per_month=100.0,
    )
    result = calculate(inputs)
    assert result.break_even_months is None or result.savings_per_month <= 0


def test_result_has_all_fields():
    inputs = CostInputs()
    result = calculate(inputs)
    d = result.to_dict()
    assert "monthly_api_cost" in d
    assert "monthly_local_total" in d
    assert "monthly_hardware_amortization" in d
    assert "savings_per_month" in d
    assert d["is_estimate"] is True


def test_zero_tokens():
    inputs = CostInputs(monthly_input_tokens=0, monthly_output_tokens=0)
    result = calculate(inputs)
    assert result.monthly_api_cost == 0.0
