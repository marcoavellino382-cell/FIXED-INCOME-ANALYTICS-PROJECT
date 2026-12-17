from dataclasses import dataclass 
import numpy as np 
from scipy.optimize import brentq 
from .instruments import FixedRateBond 
from .curves import YieldCurve 
from .conventions import year_fraction 

@dataclass(frozen=True) 
class PricingResult: 
    dirty_price: float 
    clean_price: float 
    accrued_interest: float 

class BondPricer: 
    """Motore di pricing Discounted Cash Flow (DCF) per obbligazioni a tasso fisso."""

    @staticmethod
    def price_from_curve(bond: FixedRateBond, curve: YieldCurve) -> PricingResults: 
        """Prezza il bond scontando i flussi sulla YieldCurve fornita."""
        schedule = bond.generate_schedule(curve.valuation_date) 
        dirty_price = sum(
            cf.amount * curve.discount_factor(cf.payment_date) for cf in schedule 
        ) 
        accrued = bond.accured_interest(curve.valuation_date) 
        clean_price = dirty_price - accrued 

        return PricingResult( 
            dirty_price=dirty_price, 
            clean_price=clean_price, 
            accrued_interest=accrued, 
        )

    @staticmethod 
    def price_from_yield( 
        bond: FixedRateBond, valuation_date, ytm: float
    ) -> PricingResult: 
        """Calcola Dirty e Clean price dato un rendimento a scadenza (YTM composto)."""
        schedule = bond.generate_schedule(valuation_date) 
        dirty_price = 0.0 
        for cf in schedule: 
            t = year_fraction(valuation_date, cf.payment_date, bond.day_count) 
            df = (1.0 + ytm / bond.frequency) ** (-bond.frequency * t) 
            dirty_price += cf.amount * df 

        accrued = bond.accrued_interest(valuation_date) 
        return PricingResult( 
            dirty_price=dirty_price, 
            clean_price=dirty_price - accrued, 
            accrued_interest=accrued, 
        )    

    @classmethod
    def yield_to_maturity( 
        cls, bond: FixedRateBond, curves: YiedlCurve, market_clean_price: float
    ) -> float: 
        """Risolve numericamente per lo Yield to Maturity (YTM) dato il Clean Price."""
        accrued = bond.accrued_interest(valuation_date) 
        target_dirty = market_clean_price + accrued 

        def objectives(y: float) -> float: 
            return cls.price_from_yield(bond, valuation_date, y).dirty_price - target_dirty 

        return float(brentq(objective, -0.10, 1.00)) 

    @staticmethod 
    def z_spread( 
        bond: FixedRateBond, curve: YieldCurve, market_clean_price: float 
    ) -> float: 
        """Calcola lo Z-Spread (in decimale, es. 0.120 = 120 bps) rispetto alla curva base.
        """
        schedule = bond.generate_schedule(curve.valuation_date) 
        accrued = bond.accrued_interest(curve.valuation_date) 
        target_dirty = market_clean_price + accrued 

        def objective( z: float) -> float: 
            pv = 0.0
            for cf in schedule: 
                t = year_fraction(curve.valuation_date, cf.payment_date,curve.day_count)
                r = curve.get_zero_rate(t) 
                pv += cf.amount * np.exp(-(r + z) * t)
                return pv - target_dirty 

            return float(brentq(objective, - 0.10, 0.50))
        
