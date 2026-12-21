"""Tests for the pure care logic."""

from datetime import datetime, timedelta, timezone

from custom_components.pflanzenpflege.care import (
    apply_rain_postponement,
    ClimateReading,
    fertilizing_interval,
    next_fertilizing,
    watering_interval,
)
from custom_components.pflanzenpflege.model import Plant


def _plant(**kwargs) -> Plant:
    defaults = dict(
        plant_id="p1", name="Test", pot_diameter_cm=15, pot_material="plastic",
        substrate="soil", light="medium", drainage=True, water_need="moderate",
    )
    defaults.update(kwargs)
    return Plant(**defaults)


def test_reference_conditions_give_base_interval() -> None:
    res = watering_interval(_plant(), ClimateReading(20, 50), month=7)
    assert res.interval_days == 9.0


def test_water_need_base() -> None:
    assert watering_interval(_plant(water_need="dry"), None, 7).interval_days == 18.0
    assert watering_interval(_plant(water_need="wet"), None, 7).interval_days == 5.0


def test_warm_room_shortens_interval() -> None:
    res = watering_interval(_plant(), ClimateReading(24, 50), month=7)
    assert res.interval_days == round(9 * 0.84, 2)


def test_temperature_factor_is_clamped() -> None:
    hot = watering_interval(_plant(), ClimateReading(40, 50), month=7)
    assert hot.factors["temperature"] == 0.7


def test_dry_air_shortens_interval() -> None:
    res = watering_interval(_plant(), ClimateReading(20, 30), month=7)
    assert res.factors["humidity"] == 0.92


def test_missing_climate_is_neutral() -> None:
    res = watering_interval(_plant(), None, month=7)
    assert res.factors["temperature"] == 1.0
    assert res.factors["humidity"] == 1.0


def test_winter_lengthens_interval() -> None:
    assert watering_interval(_plant(), None, month=1).interval_days == round(9 * 1.3, 2)
    assert watering_interval(_plant(), None, month=4).interval_days == round(9 * 1.1, 2)


def test_clay_pot_and_missing_drainage() -> None:
    clay = watering_interval(_plant(pot_material="clay"), None, 7)
    assert clay.interval_days == round(9 * 0.85, 2)
    nodrain = watering_interval(_plant(drainage=False), None, 7)
    assert nodrain.interval_days == round(9 * 1.15, 2)


def test_interval_is_clamped_relative_to_base() -> None:
    res = watering_interval(
        _plant(pot_diameter_cm=120, light="low", drainage=False), ClimateReading(5, 90), month=1
    )
    assert res.interval_days == 27.0  # 3 x base


def test_fertilizing_in_season() -> None:
    last = datetime(2026, 5, 1, tzinfo=timezone.utc)
    assert next_fertilizing(_plant(), last) == datetime(2026, 5, 29, tzinfo=timezone.utc)


def test_fertilizing_waits_for_march() -> None:
    last = datetime(2026, 9, 20, tzinfo=timezone.utc)
    nxt = next_fertilizing(_plant(), last)
    assert (nxt.year, nxt.month, nxt.day) == (2027, 3, 1)
    assert fertilizing_interval(_plant(light="low")) == 36.4


NOW = datetime(2026, 6, 1, 12, tzinfo=timezone.utc)


def test_rain_postpones_due_watering_by_one_day() -> None:
    due = NOW + timedelta(hours=2)
    new, postponed = apply_rain_postponement(due, NOW, True)
    assert postponed and new == due + timedelta(days=1)


def test_no_postponement_without_rain_or_when_not_due_soon() -> None:
    due = NOW + timedelta(hours=2)
    assert apply_rain_postponement(due, NOW, False) == (due, False)
    far = NOW + timedelta(days=3)
    assert apply_rain_postponement(far, NOW, True) == (far, False)


def test_postponement_is_capped_at_two_days() -> None:
    due = NOW - timedelta(days=1, hours=12)
    new, postponed = apply_rain_postponement(due, NOW, True)
    assert postponed and new == due + timedelta(days=2)
    stale = NOW - timedelta(days=3)
    assert apply_rain_postponement(stale, NOW, True) == (stale, False)


def test_hydro_uses_refill_interval_without_soil_factors() -> None:
    plant = _plant(substrate="hydro", pot_diameter_cm=60, drainage=False, light="low")
    res = watering_interval(plant, ClimateReading(20, 50), month=7)
    assert res.interval_days == 7.0
    assert set(res.factors) == {"temperature", "humidity", "season"}
    assert watering_interval(plant, ClimateReading(30, 50), month=7).interval_days < 7.0


def test_hydro_solution_change_has_no_season() -> None:
    plant = _plant(substrate="hydro")
    last = datetime(2026, 11, 1, 8, tzinfo=timezone.utc)
    assert fertilizing_interval(plant) == 28.0
    assert next_fertilizing(plant, last) == last + timedelta(days=28)


def test_fertilizing_learned_factor_scales_interval() -> None:
    plant = _plant()
    last = datetime(2026, 5, 1, 8, tzinfo=timezone.utc)
    assert next_fertilizing(plant, last, 1.0) == last + timedelta(days=28)
    assert next_fertilizing(plant, last, 1.1) == last + timedelta(days=28 * 1.1)


def test_next_repotting_two_years_in_season() -> None:
    from custom_components.pflanzenpflege.care import next_repotting

    last = datetime(2026, 5, 1, 8, tzinfo=timezone.utc)
    assert next_repotting(last) == last + timedelta(days=730)
    winter = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)  # +730 days lands in December
    assert next_repotting(winter).month == 3
