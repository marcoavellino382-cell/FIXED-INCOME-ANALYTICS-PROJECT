# Fixed Income Analytics Engine

A modular, object-oriented quantitative library and interactive dashboard built in Python for fixed income valuation, yield curve bootstrapping, spread analysis, and granular interest rate risk management.

---

## Overview & Key Features

This engine is designed from scratch using `NumPy` and `SciPy` without black-box pricing dependencies, demonstrating transparent mathematical implementations of institutional fixed income workflows:

* **Date & Day Count Conventions (`conventions.py`):** Exact year-fraction calculations supporting `ACT/360`, `ACT/365`, and `30/360` alongside business day adjustments (`Following`, `Modified Following`, `Unadjusted`).
* **Instrument Modeling & Cash Flow Generation (`instruments.py`):** Backward schedule generation from maturity to issue date handling end-of-month rules, coupon frequencies, and exact accrued interest computation.
* **Yield Curve Bootstrapping (`curves.py`):** Iterative zero-coupon curve construction from market par swap rates via Brent's root-finding method (`scipy.optimize.brentq`), paired with natural cubic spline interpolation and instantaneous forward rate extraction.
* **Bond Valuation & Spread Analytics (`pricing.py`):** Discounted Cash Flow (DCF) pricing separating Clean and Dirty prices, numerical Yield to Maturity (YTM) solver, and constant Z-Spread calculation over the zero-coupon curve.
* **Interest Rate Risk & Sensitivities (`risk.py`):** Analytical Macaulay Duration, Modified Duration, Convexity, DV01, and numerical **Key Rate Durations (KRD)** computed via central finite differences across curve tenors.
* **Interactive Analytics Dashboard (`app.py`):** Real-time web interface built with Streamlit and Plotly to stress-test curve shapes, inspect projected cash flow schedules, and visualize KRD exposure.

---

## Mathematical Framework

### 1. Continuous Discounting & Zero-Coupon Bootstrapping
Discount factors P(0, T) are modeled under continuous compounding from the zero-coupon rate r(T):
\[P(0, T) = e^{-r(T) \cdot T}\]

Given market par swap rates \(c_n\) at maturity \(T_n\), the engine iteratively solves for \(r(T_n)\) such that the present value of fixed leg cash flows equals par:
\[\sum_{i=1}^{n-1} c_n \Delta t_i P(0, t_i) + (1 + c_n \Delta t_n) e^{-r(T_n) T_n} = 1\]

### 2. Z-Spread (Zero-Volatility Spread)
The Z-Spread z is the constant parallel shift added to the zero-coupon curve required to equate the theoretical dirty price to the observed market dirty price (\(P_{\text{dirty}} = P_{\text{clean}} + \text{Accrued}\)):
\[P_{\text{dirty}} = \sum_{i=1}^{N} CF_i \cdot e^{-(r(t_i) + z) \cdot t_i}\]

### 3. Key Rate Duration (KRD)
To capture non-parallel yield curve risk (steepening/flattening), each key tenor node k is shocked by ± Δ y (default 1 bp = 0.0001) using central finite differences:
\[\text{KRD}_k = -\frac{P(y_k + \Delta y) - P(y_k - \Delta y)}{2 \cdot P_0 \cdot \Delta y}\]

---

## Repository Architecture

```text
fixed-income-analytics-project/
├── src/
│   └── fi_engine/
│       ├── __init__.py       # Public package exports
│       ├── conventions.py    # Day count and business day rules
│       ├── curves.py         # YieldCurve, CubicSpline, and Par Bootstrapping
│       ├── instruments.py    # FixedRateBond and CashFlow schedule builder
│       ├── pricing.py        # DCF pricer, YTM, and Z-Spread solvers
│       └── risk.py           # Duration, Convexity, DV01, and Key Rate Durations
├── app.py                    # Streamlit & Plotly interactive dashboard
├── requirements.txt          # Python dependencies
├── .gitignore                # Git exclusion rules
└── README.md                 # Project documentation
```


