"""Strategy deseni – normal / gece / hafta sonu ücret kuralları (Senaryo 3)."""
from datetime import datetime
from decimal import Decimal

from app.domain.entities import LineItem
from app.domain.enums import LineItemType
from app.domain.pricing import (
    DEFAULT_STRATEGIES,
    PayCalculator,
    PayRuleConfig,
    PayRuleStrategy,
    segment_minutes,
)


def by_type(items):
    return {i.type: i for i in items}


def test_pdf_example_8_hours_250_tl_gives_2160_business_total():
    # Çarşamba 09:00–18:00, 60 dk mola → 8 saat onay (PDF "Örnek Ücret Hesabı")
    items = PayCalculator().calculate(datetime(2026, 11, 11, 9), datetime(2026, 11, 11, 18), 480, Decimal("250"))
    t = by_type(items)
    assert t[LineItemType.BASE_PAY].amount == Decimal("2000.00")
    assert t[LineItemType.PLATFORM_FEE].amount == Decimal("160.00")
    assert LineItemType.NIGHT_PREMIUM not in t and LineItemType.WEEKEND_PREMIUM not in t
    worker = sum(i.amount for i in items if i.type != LineItemType.PLATFORM_FEE)
    assert worker == Decimal("2000.00")
    assert worker + t[LineItemType.PLATFORM_FEE].amount == Decimal("2160.00")


def test_scenario3_night_shift_items_are_separate():
    # Çarşamba 22:00 – Perşembe 06:00, 300 TL
    items = PayCalculator().calculate(datetime(2026, 11, 11, 22), datetime(2026, 11, 12, 6), 480, Decimal("300"))
    t = by_type(items)
    assert t[LineItemType.BASE_PAY].amount == Decimal("2400.00")
    assert t[LineItemType.NIGHT_PREMIUM].minutes == 480
    assert t[LineItemType.NIGHT_PREMIUM].amount == Decimal("600.00")      # %25 gece farkı
    assert t[LineItemType.PLATFORM_FEE].amount == Decimal("160.00")


def test_partial_night_overlap():
    # 18:00–02:00 → 4 saat gece
    items = PayCalculator().calculate(datetime(2026, 11, 11, 18), datetime(2026, 11, 12, 2), 480, Decimal("200"))
    assert by_type(items)[LineItemType.NIGHT_PREMIUM].minutes == 240


def test_weekend_evening_gets_only_higher_premium_when_not_stacking():
    # Cumartesi 17:00–23:00 – 22:00–23:00 hem hafta sonu hem gece → yalnızca hafta sonu primi (%50 > %25)
    items = PayCalculator().calculate(datetime(2026, 11, 14, 17), datetime(2026, 11, 14, 23), 360, Decimal("260"))
    t = by_type(items)
    assert t[LineItemType.WEEKEND_PREMIUM].minutes == 360
    assert t[LineItemType.WEEKEND_PREMIUM].amount == Decimal("780.00")
    assert LineItemType.NIGHT_PREMIUM not in t


def test_premiums_stack_when_configured():
    calc = PayCalculator(PayRuleConfig(stack_premiums=True))
    t = by_type(calc.calculate(datetime(2026, 11, 14, 17), datetime(2026, 11, 14, 23), 360, Decimal("260")))
    assert t[LineItemType.WEEKEND_PREMIUM].minutes == 360
    assert t[LineItemType.NIGHT_PREMIUM].minutes == 60


def test_friday_night_into_saturday_is_split_per_minute():
    seg = segment_minutes(datetime(2026, 11, 13, 22), datetime(2026, 11, 14, 6), PayRuleConfig())
    assert (seg.night_weekday, seg.weekend_night, seg.weekend_day) == (120, 360, 0)


def test_break_is_deducted_proportionally():
    # 20:00–24:00 (2 saat gece), 60 dk mola → 180 ödenen dk, gece 90 dk
    items = PayCalculator().calculate(datetime(2026, 11, 11, 20), datetime(2026, 11, 12, 0), 180, Decimal("100"))
    t = by_type(items)
    assert t[LineItemType.BASE_PAY].minutes == 180
    assert t[LineItemType.NIGHT_PREMIUM].minutes == 90


def test_zero_approved_minutes_creates_no_items():
    assert PayCalculator().calculate(datetime(2026, 11, 11, 9), datetime(2026, 11, 11, 17), 0, Decimal("250")) == []


def test_new_rule_can_be_added_without_changing_calculator():
    """Open/Closed: resmi tatil primi yeni bir Strategy sınıfı olarak eklenir."""

    class HolidayPremium(PayRuleStrategy):
        def line_items(self, seg, hourly_rate, cfg):
            amount = (Decimal(seg.total) / 60 * hourly_rate).quantize(Decimal("0.01"))
            return [LineItem(LineItemType.WEEKEND_PREMIUM, seg.total, hourly_rate, amount, "Resmi tatil %100")]

    calc = PayCalculator(strategies=DEFAULT_STRATEGIES + (HolidayPremium(),))
    items = calc.calculate(datetime(2026, 10, 29, 9), datetime(2026, 10, 29, 17), 480, Decimal("250"))
    assert any(i.description == "Resmi tatil %100" and i.amount == Decimal("2000.00") for i in items)
