from dataclasses import dataclass 
from datetime import date 
import calendar 
from .conventions import ( 
    DayCountConvention,
    BusinessDayConvention,
    adjust_business_day,
    year_fraction,
)


@dataclass(frozen=True) 
class CashFlow: 
    payment_date: date 
    amount: float 
    accrual_start: date 
    accrual_end: date
    is_principal: bool = False 

def _add_months( d: date, months: int) -> date: 
    """Aggiunge o sottrae mesi gestendo corretamente la fine del mese.""" 
    month = d.month - 1 + months
    year = d.year + month // 12
    month = month % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)

@dataclass(frozen=True)
class FixedRateBond: 
    isin: str
    issue_date: date 
    maturity_date: date
    coupon_rate: float 
    frequency: int = 2 
    face_value: float = 100.0 
    day_count: DayCountConvention = DayCountConvention.ACT_365
    bdc: BusinessDayConvention = BusinessDayConvention.MODIFIED_FOLLOWING

    def generate_schedule(self, valuation_date: date) -> list[CashFlow]: 
        """Genera i flussi di cassa futuri a partire dalla valuation_date""" 
        if valuation_date >= self.maturity_date: 
            return []

        months_step = 12 // self.frequency 
        unadjusted_dates: list[date] = []
        current = self.maturity_date

        while current > self.issue_date: 
            unadjusted_dates.append(current) 
            current = _add_months(current, -months_step) 
        unadjusted_dates.append(self.issue_date)
        unadjusted_dates.reverse()

        cash_flows: list[CashFlow] = []
        for i in range(1, len(unadjusted_dates)):
            acc_start = unadjusted_dates[i - 1]
            acc_end = unadjusted_dates[i]
            payment_date = adjust_business_day(acc_end, self.bdc)

            if payment_date > valuation_date: 
                yf = year_fraction(acc_start, acc_end, self.day_count)
                coupon_amount = self.face_value * self.coupon_rate * yf
                cash_flows.append(
                    CashFlow(
                        payment_date=payment_date,
                        amount=coupon_amount,
                        accrual_start=acc_start,
                        accrual_end=acc_end,
                        is_principal=False,
                    )
                )
                if acc_end == self.maturity_date:
                    cash_flows.append(
                        CashFlow(
                            payment_date=payment_date,
                            amount=self.face_value,
                            accrual_start=acc_start,
                            accrual_end=acc_end,
                            is_principal=True,
                        )
                    )

        return cash_flows

    def accrued_interest( self, valuation_date: date) -> float: 
        """Calcola il rateo di interessi maturato alla valuation_date.""" 
        schedule = self.generate_schedule(valuation_date) 
        if not schedule: 
            return 0.0 

        current_cf = schedule[0] 
        if valuation_date <= current_cf.accrual_start: 
            return 0.0

        accrued_yf = year_fraction(current_cf.accrual_start, valuation_date, self.day_count)
        return self.face_value * self.coupon_rate * accrued_yf

    