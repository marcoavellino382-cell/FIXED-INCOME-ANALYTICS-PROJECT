from datetime import date, timedelta 
from enum import Enum 


class DayCountConvention(Enum): 
    ACT_360 ="ACT/360"
    ACT_365 = "ACT/365"
    THIRTY_360 = "30/360"

class BusinessDayConvention(Enum):
    FOLLOWING = "Following"
    MODIFIED_FOLLOWING = "Modified Following" 
    UNADJUSTED = "Unadjusted" 

def adjust_business_day(d: date, convention: BusinessDayConvention) -> date: 
    """Sposta una data che cade nel weekend secondo la convenzione scelta."""
    if convention == BusinessDayConvention.UNADJUSTED:
        return d 

    adjusted = d 
    while adjusted.weekday() >= 5: # 5 = Sabato, 6 = Domenica 
        adjusted += timedelta(days=1) 

    if convention == BusinessDayConvention.MODIFIED_FOLLOWING: 
        if adjusted.month != d.month:
            adjusted = d 
            while adjusted.weekday() >= 5: 
                adjusted -= timedelta(days=1) 

    return adjusted 

def year_fraction(start_date: date, end_date: date, convention: DayCountConvention) -> float: 
    """Calcola la frazione d'anno tra due date."""
    if end_date < start_date:
        raise ValueError(f"end_date ({end_date}) deve essere maggiore o uguale a start_date ({start_date})")

    if convention == DayCountConvention.ACT_360:
        return (end_date - start_date).days / 360.0

    elif convention == DayCountConvention.ACT_365: 
        return (end_date - start_date).days / 365.0

    elif convention == DayCounyConvention.THIRTY_360: 
        d1= min(start_date.day, 30) 
        d2= 30 if (end_date.day == 31 and d1 == 30) else end_date.day
        days = (
            360 * (end_date.year - start_date.year) 
            + 30 * (end_date.month - start_date.month) 
            + (d2 - d1) 
        ) 
        return days / 360.0 

    raise NotImplementedError(f"Convention {convention} non implementata"

                            
        )