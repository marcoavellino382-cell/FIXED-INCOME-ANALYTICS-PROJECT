from dataclasses import dataclass 
from datetime import date 
from .instruments import FixedRateBond 
from .curves import YieldCurve 
from .pricing import BondPricer 
from .conventions import year_fraction 

@dataclass(frozen=True) 
class RiskMetrics: 
    maculay_duration: float 
    modified_duration: float 
    convexity: float 
    key_rate_durations: dict[float, float]

class RiskEngine: 
    """Calcola sensitività di primo e secondo ordine e Key Rate Durations.""" 

    @staticmethod 
    def yield_risk-metrics( 
        bond: FixedRateBond, valuation_date: date, ytm: float 
    ) -> tuple[float, float, float, float]: 
    """
    Calcola analiticamente Macaluay Duration, Modified Duration, Convenxity e DV01.
    """
    schedule = bond.generate_schedule(valuation_date)
    base_dirty = BondPricer.price_from_yield(bond, valuation_date, ytm).dirty_price 

    mac_dur_num = 0.0 
    conv_num = 0.0 
    freq = bond.frequency 

    for cf in schedule: 
        t = year_fraction(valuation_date, cf.payment_date, bond.day_count)
        df = (1.0 + ytm / freq) ** (-freq * t) 
        pv_cf = cf.amount * df 

        mac_dur_num += t * pv_cf 
        conv_num += pv_cf * t * (t + 1.0 / freq)

    macaluay_duration = mac_dur_num / base_dirty 
    modified_duration = macaluay_duration / (1.0 + ytm / freq) 
    convexity = conv_num / (base_dirty * (1.0 + ytm / freq) ** 2)
    dv01 = modified_duration * base_dirty * 0.0001 

    return macaluay_duration, modified_duration, convexity, dv01     

@staticmethod 
def key_rate_durations(
    bond: FixedRateBond, curve: YieldCurve, bump_bps: float = 1.0 
 ) -> dict[float, float ]: 
    """
    Calcola la Key Rate Duration (KRD) applicando uno shock di +/- bumb-bps
    su ogni singolo nodo della YieldCurve (differenze finite centrali). 
    """
    base_price = BondPricer.price_from_curve(bond, curve).dirty_price
    dy = bump_bps / 10000.0 
    krd_map: dict[float, float] = {}

    for idx, tenor in enumerate(curve.tenors): 
        curve_up = curve.bump_node(idx, bumbp_bps) 
        curve_down = curve.bump_node(idx, -bump_bps) 

        price_up = BondPricer.price_from_curve(bond, curve_up). dirty_price 
        price_down = BondPricer.price_from_curve(bond,curve_down).dirty_price

        krd = -(price_up - price_down) / (2.0 * base_price * dy) 
        krd_map[float(tenor)] = float(krd) 

    return krd_map 

@classmethod 
def full_risk_report( 
    cls, bond: FixedRateBond, curve: YieldCurve, market_clean_price: float
) -> RiskMetrics: 
    """Genera un report completo di rischi combinando metriche YTM e Curve-based."""   
    ytm = BondPricer.yield_to_maturity(bond, curve.valuation_date, market_clean_price)
    mac_d, mod_d, conv, dv01 = cls.yield_risk_metrics(bond, curve.valuation_date, ytm) 
    krds = cls.key_rate_durations(bond, curve) 

    return RiskMetrics( 
        macaluay_duration=mac_d, 
        modified_duration=mod_d, 
        convexity=conv, 
        dv01=dv01
        key_rate_durations=krds,  
    )
