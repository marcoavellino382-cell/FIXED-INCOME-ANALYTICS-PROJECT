import sys
from pathlib import Path
from datetime import date, timedelta
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
sys.path.append(str(ROOT_DIR / "src"))

from fi_engine import (
    BusinessDayConvention,
    DayCountConvention,
    FixedRateBond,
    BondPricer,
    RiskEngine,
    bootstrap_par_curve,
)


def main() -> None:
    st.set_page_config(
        page_title="Fixed Income Analytics Engine",
        layout="wide",
    )

    st.title("Fixed Income Analytics Engine")
    st.caption("Yield Curve Bootstrapping, Bond Valuation, Z-Spread & Key Rate Risk")

    st.sidebar.header("1. Valuation & Curve Inputs")

    val_date = st.sidebar.date_input("Valuation Date", value=date(2026, 12, 16))

    st.sidebar.subheader("Market Par Swap Rates (%)")
    par_1y = st.sidebar.number_input("1Y Rate (%)", value=2.40, step=0.05) / 100.0
    par_2y = st.sidebar.number_input("2Y Rate (%)", value=2.55, step=0.05) / 100.0
    par_5y = st.sidebar.number_input("5Y Rate (%)", value=2.85, step=0.05) / 100.0
    par_10y = st.sidebar.number_input("10Y Rate (%)", value=3.20, step=0.05) / 100.0
    par_30y = st.sidebar.number_input("30Y Rate (%)", value=3.55, step=0.05) / 100.0

    maturities = [1.0, 2.0, 5.0, 10.0, 30.0]
    par_rates = [par_1y, par_2y, par_5y, par_10y, par_30y]

    st.sidebar.markdown("---")
    st.sidebar.header("2. Fixed Rate Bond Specs")

    isin = st.sidebar.text_input("ISIN / Ticker", value="IT0005500001")
    issue_date = st.sidebar.date_input("Issue Date", value=date(2023, 6, 15))
    maturity_date = st.sidebar.date_input(
        "Maturity Date", value=val_date + timedelta(days=365 * 7)
    )
    coupon_pct = st.sidebar.number_input("Coupon Rate (%)", value=3.75, step=0.125)
    freq = st.sidebar.selectbox(
        "Coupon Frequency",
        options=[1, 2, 4],
        index=1,
        format_func=lambda x: {1: "Annual (1)", 2: "Semi-Annual (2)", 4: "Quarterly (4)"}[x],
    )
    day_count_str = st.sidebar.selectbox(
        "Day Count Convention",
        options=[dc.value for dc in DayCountConvention],
        index=1,
    )
    market_clean_price = st.sidebar.number_input(
        "Market Clean Price", value=101.25, step=0.05
    )

    if maturity_date <= val_date:
        st.error("Maturity Date must be strictly after Valuation Date.")
        return

    day_count = DayCountConvention(day_count_str)

    curve = bootstrap_par_curve(
        valuation_date=val_date,
        maturities=maturities,
        par_rates=par_rates,
        frequency=1,
        day_count=day_count,
    )

    bond = FixedRateBond(
        isin=isin,
        issue_date=issue_date,
        maturity_date=maturity_date,
        coupon_rate=coupon_pct / 100.0,
        frequency=freq,
        face_value=100.0,
        day_count=day_count,
        bdc=BusinessDayConvention.MODIFIED_FOLLOWING,
    )

    theo_price = BondPricer.price_from_curve(bond, curve)
    ytm = BondPricer.yield_to_maturity(bond, val_date, market_clean_price)
    z_spread = BondPricer.z_spread(bond, curve, market_clean_price)
    risk = RiskEngine.full_risk_report(bond, curve, market_clean_price)

    st.subheader("Valuation & Spread Metrics")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Theoretical Clean Price", f"{theo_price.clean_price:.4f}")
    col2.metric("Dirty Price (Market)", f"{market_clean_price + theo_price.accrued_interest:.4f}")
    col3.metric("Yield to Maturity (YTM)", f"{ytm * 100:.3f}%")
    col4.metric("Z-Spread", f"{z_spread * 10000:.1f} bps")

    st.subheader("Interest Rate Sensitivity Metrics")
    rcol1, rcol2, rcol3, rcol4 = st.columns(4)
    rcol1.metric("Accrued Interest", f"{theo_price.accrued_interest:.4f}")
    rcol2.metric("Modified Duration", f"{risk.modified_duration:.3f} yrs")
    rcol3.metric("Convexity", f"{risk.convexity:.3f}")
    rcol4.metric("DV01 (per 100 face)", f"{risk.dv01:.4f}")

    st.markdown("---")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.subheader("Bootstrapped Zero-Coupon vs. Forward Curve")
        grid_t = np.linspace(0.5, 30.0, 120)
        zero_vals = [curve.get_zero_rate(float(t)) * 100.0 for t in grid_t]
        fwd_vals = [curve.forward_rate(float(t), float(t) + 0.25) * 100.0 for t in grid_t]

        fig_curve = go.Figure()
        fig_curve.add_trace(
            go.Scatter(
                x=grid_t,
                y=zero_vals,
                mode="lines",
                name="Zero-Coupon Curve (%)",
                line=dict(color="#1f77b4", width=2.5),
            )
        )
        fig_curve.add_trace(
            go.Scatter(
                x=grid_t,
                y=fwd_vals,
                mode="lines",
                name="3M Instantaneous Forward (%)",
                line=dict(color="#ff7f0e", width=2, dash="dash"),
            )
        )
        fig_curve.add_trace(
            go.Scatter(
                x=maturities,
                y=[r * 100.0 for r in par_rates],
                mode="markers",
                name="Market Par Rates (%)",
                marker=dict(color="#2ca02c", size=8),
            )
        )
        fig_curve.update_layout(
            xaxis_title="Tenor (Years)",
            yaxis_title="Rate (%)",
            template="plotly_white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=20, r=20, t=30, b=20),
        )
        st.plotly_chart(fig_curve, use_container_width=True)

    with chart_col2:
        st.subheader("Key Rate Durations (KRD) Profile")
        krd_tenors = [f"{int(k)}Y" for k in risk.key_rate_durations.keys()]
        krd_values = list(risk.key_rate_durations.values())

        fig_krd = go.Figure(
            data=[
                go.Bar(
                    x=krd_tenors,
                    y=krd_values,
                    marker_color="#1f77b4",
                    text=[f"{v:.3f}" for v in krd_values],
                    textposition="auto",
                )
            ]
        )
        fig_krd.update_layout(
            xaxis_title="Curve Key Node",
            yaxis_title="Key Rate Duration (Years)",
            template="plotly_white",
            margin=dict(l=20, r=20, t=30, b=20),
        )
        st.plotly_chart(fig_krd, use_container_width=True)

    st.subheader(f"Projected Cash Flow Schedule ({bond.isin})")
    schedule = bond.generate_schedule(val_date)
    cf_rows = []
    for cf in schedule:
        df = curve.discount_factor(cf.payment_date)
        cf_rows.append(
            {
                "Payment Date": cf.payment_date.isoformat(),
                "Type": "Principal" if cf.is_principal else "Coupon",
                "Accrual Start": cf.accrual_start.isoformat(),
                "Accrual End": cf.accrual_end.isoformat(),
                "Cash Flow": round(cf.amount, 4),
                "Discount Factor": round(df, 6),
                "Present Value": round(cf.amount * df, 4),
            }
        )

    df_cf = pd.DataFrame(cf_rows)
    st.dataframe(df_cf, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()

    

