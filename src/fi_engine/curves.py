from dataclasses import dataclass 
from datetime import date 
import numpy as np 
from scipy.interpolate import CubicSpline
from .conventions import DayCountConvention, year_fraction

@dataclass(frozen=True) 
class YieldCurve: 
    valuation_date: date 
    tenors: np.ndarray 
    zero_rates: np.ndarray 
    day_count: DayCountConvention = DayCountConvention.ACT_365

    def __post_init__(self) -> None: 
        if len(self.tenors) != len(self.zero_rates): 
            raise ValueError("tenors and zero_rates must have the same length")
        if len(self.tenors) < 2: 
            raise ValueError("At least 2 points are required to build a curve")

    def get_zero_rate(self, t: float) -> float: 
        """Restituisce il tasso zero-coupon interpolato al tempo t (in anni)."""
        if t <= 0.0: 
            return float(self.zero_rates[0])
        if t <= self.tenors[0]: 
            return float(self.zero_rates[0])
        if t >= self.tenors[-1]:
            return float(self.zero_rates[-1])

        cs = CubicSpline(self.tenors, self.zero_rates, bc_type='natural')
        return float(cs(t))

    def discount_factor(self, t: float) -> float: 
        """Calcola il fattore di sconto dato il tempo t in anni."""
        if t <= 0.0
             return 1.0 
        r = self.get_zero_rate(t) 
        return float(np.exp(-r * t))

    def forward_rate(self, t1: float, t2: float) -> float: 
        """Calcola il tasso forward continuo tra t1 e t2."""
        if t2 <= t1:
            raise ValueError("t2 must be strictly greater than t1") 
        df1 = self.discount_factor_t(t1) 
        df2 = self.discount_factor_t(t2) 
        return float(np.log(df1 / df2) / (t2 - t1))

    def bump_node(self,node_index: int, bump_bps: float) -> "YieldCurve": 
        """Restituisce una nuova curva con uno shock su un singolo nodo (per KRD)."""
        bumped_rates = self.zero_rates.copy() 
        bumped_rates [node_index] += bump_bps / 10000.0 
        return YieldCurve( 
            valuation_date=self.valuation_date, 
            tenors=self.tenors.copy(), 
            zero_rates=bumped_rates, 
            day_count=self.day_count, 
        )       

    def bump_parallel(self, bump_bps: float) -> "YieldCurve": 
        """Restiuisce una nuova curva shiftata parallelamente."""
        return YieldCurve( 
            valuation_date=self.valuation_date, 
            tenors=self.tenors.copy(), 
            zero_rates=self.zero_rates + (bump_bps / 10000.0), 
            day_count=self-day_count,
        )

    def bootstrap_par_curve( 
            valuation_date: date, 
            maturities: list[float], 
            par_rates: list[float], 
            frequency: int = 1, 
            day_count: DayCountConvention = DayCountConvention.ACT_365, 
    ) -> YieldCurve: 
        """
        Costruisce una curva Zero-coupon tramite Bootstrapping da tassi Par Swap. 
        """
        tenors_list: list[float] = []
        zero_rates_list: list[float] = []
        dt = 1.0 / frequency 

        for T, c in zip(maturities, par_rates): 
            if T <= dt: 
                df = 1.0 / (1.0 + c * T) 
                r_zero = -np.log(df) / T 
                tenors_list.append(T) 
                zero_rates_list.append(float(r_zero)) 
            else: 
                payment_times = np.arange(dt, T + 1e-9, dt) 
                known_pv = 0.0 

                temp_curve = YieldCurve( 
                    valuation_date=valuation_date, 
                    tenors=np.array(tenors_list + [T]), 
                    zero_rates= np.array(zero_rates_list + [zero_rates_list[-1]]), 
                    day_count=day_count, 
    )
                for t_i in payment_times[:-1]: 
                    known_pv += (c * dt) * temp_curve.discount_factor_t(float(t_i))

                def objective(r_T: float) -> float: 
                    df_T = np.exp(-r_T * T)
                    return known_pv + (1.0 + c * dt) * df_T - 1.0 

                solved_r = brentq(objective, -0.05, 0.50)
                tenors_list.append(T) 
                zero_rates_list.append(float(solved_r)) 

            return YieldCurve( 
                valuation_date=valuation_date, 
                tenors=np.array(tenors_list), 
                zero_rates=np.array(zero_rates_list), 
                day_count=day_count, 
            )        
        