"""Cost Analysis — local vs hosted API calculator. All prices are estimates."""
from __future__ import annotations

import streamlit as st

from src.costing.calculator import CostInputs, calculate
from views._ui import page_header, section_label


def render():
    page_header(
        "Cost Analysis",
        "Local vs hosted API · ⚠️ estimates only — not live provider quotations",
    )

    # ── Inputs ────────────────────────────────────────────────────────────────
    left, right = st.columns([5, 5], gap="large")

    with left:
        section_label("Hosted API Pricing")
        ci1, ci2 = st.columns(2)
        api_in = ci1.number_input("Input $/1M tokens", 0.0, 1000.0, 3.0, 0.5)
        api_out = ci2.number_input("Output $/1M tokens", 0.0, 1000.0, 15.0, 0.5)

        section_label("Monthly Usage")
        cu1, cu2 = st.columns(2)
        in_tokens = cu1.number_input("Input tokens/mo", 0, 1_000_000_000, 1_000_000, 100_000,
                                      format="%d")
        out_tokens = cu2.number_input("Output tokens/mo", 0, 1_000_000_000, 500_000, 50_000,
                                       format="%d")

    with right:
        section_label("Local Hardware")
        ch1, ch2 = st.columns(2)
        hw_cost = ch1.number_input("Hardware ($)", 0.0, 100_000.0, 1200.0, 100.0)
        hw_life = ch2.number_input("Lifetime (years)", 0.5, 10.0, 3.0, 0.5)

        section_label("Operating Costs")
        co1, co2, co3, co4 = st.columns(4)
        kwh_price = co1.number_input("$/kWh", 0.0, 2.0, 0.12, 0.01)
        power_w = co2.number_input("Watts", 0.0, 500.0, 65.0, 5.0)
        hours = co3.number_input("Hours/mo", 0.0, 720.0, 50.0, 5.0)
        maintenance = co4.number_input("Maint $/mo", 0.0, 500.0, 10.0, 5.0)

    if st.button("Calculate", type="primary"):
        inputs = CostInputs(
            api_input_price_per_1m=api_in,
            api_output_price_per_1m=api_out,
            monthly_input_tokens=int(in_tokens),
            monthly_output_tokens=int(out_tokens),
            hardware_cost=hw_cost,
            hardware_lifetime_years=hw_life,
            electricity_kwh_price=kwh_price,
            power_consumption_w=power_w,
            inference_hours_per_month=hours,
            maintenance_per_month=maintenance,
        )
        result = calculate(inputs)

        st.markdown("---")
        section_label("Estimates ⚠️")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Monthly API cost", f"${result.monthly_api_cost:,.2f}")
        m2.metric("Monthly local total", f"${result.monthly_local_total:,.2f}")
        savings = result.savings_per_month
        sign = "saving" if savings > 0 else "extra cost"
        m3.metric("Monthly savings (local)", f"${abs(savings):,.2f}", f"{sign}")
        if result.break_even_months and result.break_even_months < 1200:
            m4.metric("Break-even", f"{result.break_even_months:.1f} mo",
                      f"{result.break_even_months/12:.1f} years")
        else:
            m4.metric("Break-even", "N/A", "local costs exceed API")

        section_label("Cost Breakdown")
        electricity_cost = result.monthly_local_operating - maintenance
        rows = [
            ("Electricity", f"${electricity_cost:.2f}", f"{power_w:.0f}W × {hours:.0f}h/mo × ${kwh_price}/kWh"),
            ("Maintenance", f"${maintenance:.2f}", "per month"),
            ("HW amortization", f"${result.monthly_hardware_amortization:.2f}", f"${hw_cost:.0f} over {hw_life:.0f}y"),
            ("Total local", f"${result.monthly_local_total:.2f}", ""),
            ("Total API", f"${result.monthly_api_cost:.2f}", ""),
        ]
        import pandas as pd
        df = pd.DataFrame(rows, columns=["Item", "Amount", "Formula"])
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.info(
            "Estimates only. Does not account for: idle power, thermal degradation, "
            "opportunity cost, downtime, provider pricing changes, or taxes.",
            icon="⚠️",
        )
