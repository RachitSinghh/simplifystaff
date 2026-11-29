from decimal import Decimal

from app.models.enums import KpiDirection
from app.services.kpi_service import KpiProgressState, compute_progress_state


def test_higher_is_better_meeting_target_is_on_track():
    state = compute_progress_state(KpiDirection.higher_is_better, Decimal(95), Decimal(90))
    assert state == KpiProgressState.on_track


def test_higher_is_better_close_to_target_is_at_risk():
    state = compute_progress_state(KpiDirection.higher_is_better, Decimal(80), Decimal(100))
    assert state == KpiProgressState.at_risk


def test_higher_is_better_far_from_target_is_off_track():
    state = compute_progress_state(KpiDirection.higher_is_better, Decimal(40), Decimal(100))
    assert state == KpiProgressState.off_track


def test_lower_is_better_meeting_target_is_on_track():
    state = compute_progress_state(KpiDirection.lower_is_better, Decimal(2), Decimal(5))
    assert state == KpiProgressState.on_track


def test_lower_is_better_close_to_target_is_at_risk():
    state = compute_progress_state(KpiDirection.lower_is_better, Decimal(6), Decimal(5))
    assert state == KpiProgressState.at_risk


def test_lower_is_better_far_from_target_is_off_track():
    state = compute_progress_state(KpiDirection.lower_is_better, Decimal(20), Decimal(5))
    assert state == KpiProgressState.off_track
