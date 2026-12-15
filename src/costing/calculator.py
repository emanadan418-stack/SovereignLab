"""Local vs hosted cost calculator. All prices are estimates — clearly labelled."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class CostInputs:
    # Hosted API
    api_input_price_per_1m: float = 3.0        # $ per 1M input tokens
    api_output_price_per_1m: float = 15.0      # $ per 1M output tokens
    monthly_input_tokens: int = 1_000_000
    monthly_output_tokens: int = 500_000

    # Local hardware
    hardware_cost: float = 1200.0              # one-time $ purchase
    hardware_lifetime_years: float = 3.0
    electricity_kwh_price: float = 0.12        # $ per kWh
    power_consumption_w: float = 65.0          # Watts during inference
    inference_hours_per_month: float = 50.0
    maintenance_per_month: float = 10.0        # $ (internet, cooling, etc.)


@dataclass
class CostResult:
    monthly_api_cost: float
    monthly_local_operating: float
    monthly_hardware_amortization: float
    monthly_local_total: float
    break_even_months: Optional[float]
    savings_per_month: float
    is_estimate: bool = True

    def to_dict(self) -> dict:
        return {
            "monthly_api_cost": round(self.monthly_api_cost, 2),
            "monthly_local_operating": round(self.monthly_local_operating, 2),
            "monthly_hardware_amortization": round(self.monthly_hardware_amortization, 2),
            "monthly_local_total": round(self.monthly_local_total, 2),
            "break_even_months": round(self.break_even_months, 1) if self.break_even_months else None,
            "savings_per_month": round(self.savings_per_month, 2),
            "is_estimate": self.is_estimate,
        }


def calculate(inputs: CostInputs) -> CostResult:
    """
    All results are ESTIMATES. Formula assumptions:
    - Hardware amortized linearly over lifetime.
    - Electricity = power_w * inference_hours / 1000 * kwh_price.
    - No idle-power, wear-and-tear, or opportunity cost.
    """
    monthly_api = (
        inputs.monthly_input_tokens / 1_000_000 * inputs.api_input_price_per_1m
        + inputs.monthly_output_tokens / 1_000_000 * inputs.api_output_price_per_1m
    )

    electricity = (
        inputs.power_consumption_w
        * inputs.inference_hours_per_month
        / 1000.0
        * inputs.electricity_kwh_price
    )

    hw_amortization = inputs.hardware_cost / (inputs.hardware_lifetime_years * 12)

    monthly_local_operating = electricity + inputs.maintenance_per_month
    monthly_local_total = monthly_local_operating + hw_amortization

    savings = monthly_api - monthly_local_total

    if savings > 0 and monthly_local_operating > 0:
        break_even = inputs.hardware_cost / savings
    else:
        break_even = None

    return CostResult(
        monthly_api_cost=monthly_api,
        monthly_local_operating=monthly_local_operating,
        monthly_hardware_amortization=hw_amortization,
        monthly_local_total=monthly_local_total,
        break_even_months=break_even,
        savings_per_month=savings,
    )
