import enum
from decimal import Decimal

from app.models.enums import KpiDirection

AT_RISK_RATIO = Decimal("0.8")


class KpiProgressState(str, enum.Enum):
    on_track = "on_track"
    at_risk = "at_risk"
    off_track = "off_track"


def compute_progress_state(
    direction: KpiDirection, current_value: Decimal, target_value: Decimal
) -> KpiProgressState:
    if direction == KpiDirection.higher_is_better:
        met = current_value >= target_value
        ratio = current_value / target_value if target_value else Decimal(1)
    else:
        met = current_value <= target_value
        ratio = target_value / current_value if current_value else Decimal(1)

    if met:
        return KpiProgressState.on_track
    if ratio >= AT_RISK_RATIO:
        return KpiProgressState.at_risk
    return KpiProgressState.off_track
