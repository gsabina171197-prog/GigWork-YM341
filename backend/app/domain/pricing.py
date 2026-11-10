"""Strategy pattern – pay rules for normal, night and weekend work (Modül H).

The approved working interval is split minute-by-minute into *time categories*
(normal / night / weekend). Each ``PayRuleStrategy`` decides which minutes it
applies to and how much it pays. New rules (e.g. public holidays) are added by
writing a new strategy class – the calculator does not change (Open/Closed).

Every component is returned as a separate ``LineItem`` (PDF §3-H: "ücret
kalemlerinin ayrı ayrı hesaplanması").
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .entities import LineItem
from .enums import LineItemType

TWO = Decimal("0.01")
SIXTY = Decimal(60)


def money(x: Decimal) -> Decimal:
    return x.quantize(TWO, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class PayRuleConfig:
    """Platform-wide, admin-editable configuration (Modül N – ücret kuralları)."""

    version: str = "2026.1"
    platform_fee_per_hour: Decimal = Decimal("20")
    night_premium_rate: Decimal = Decimal("0.25")     # gece farkı = saatlik ücretin %25'i
    weekend_premium_rate: Decimal = Decimal("0.50")   # hafta sonu farkı = %50
    night_start: time = time(22, 0)
    night_end: time = time(6, 0)
    weekend_days: frozenset[int] = field(default_factory=lambda: frozenset({5, 6}))  # Cmt, Paz
    stack_premiums: bool = False   # False: hafta sonu gecesinde yalnızca yüksek prim uygulanır


@dataclass(frozen=True)
class WorkSegment:
    """Minute counts of the approved interval per time category."""

    total: int
    night_weekday: int
    weekend_day: int
    weekend_night: int

    @property
    def night_total(self) -> int:
        return self.night_weekday + self.weekend_night

    @property
    def weekend_total(self) -> int:
        return self.weekend_day + self.weekend_night


def _is_night(t: time, cfg: PayRuleConfig) -> bool:
    if cfg.night_start <= cfg.night_end:
        return cfg.night_start <= t < cfg.night_end
    return t >= cfg.night_start or t < cfg.night_end


def segment_minutes(start: datetime, end: datetime, cfg: PayRuleConfig) -> WorkSegment:
    total = night_wd = weekend_day = weekend_night = 0
    cur = start
    one = timedelta(minutes=1)
    while cur < end:
        night = _is_night(cur.time(), cfg)
        # A night that starts on Friday 22:00 belongs to Friday; the Saturday
        # 00:00–06:00 part is weekend night. Category is decided per minute.
        weekend = cur.weekday() in cfg.weekend_days
        total += 1
        if weekend and night:
            weekend_night += 1
        elif weekend:
            weekend_day += 1
        elif night:
            night_wd += 1
        cur += one
    return WorkSegment(total, night_wd, weekend_day, weekend_night)


def scale_to_payable(seg: WorkSegment, payable_minutes: int) -> WorkSegment:
    """Deduct unpaid breaks proportionally from every category."""
    if seg.total == 0 or payable_minutes >= seg.total:
        return seg
    f = Decimal(payable_minutes) / Decimal(seg.total)

    def sc(m: int) -> int:
        return int((Decimal(m) * f).to_integral_value(rounding=ROUND_HALF_UP))

    return WorkSegment(payable_minutes, sc(seg.night_weekday), sc(seg.weekend_day), sc(seg.weekend_night))


class PayRuleStrategy(ABC):
    @abstractmethod
    def line_items(self, seg: WorkSegment, hourly_rate: Decimal, cfg: PayRuleConfig) -> list[LineItem]:
        ...


class NormalRateStrategy(PayRuleStrategy):
    """Base pay for every approved minute."""

    def line_items(self, seg, hourly_rate, cfg):
        if seg.total == 0:
            return []
        amount = money(Decimal(seg.total) / SIXTY * hourly_rate)
        return [LineItem(LineItemType.BASE_PAY, seg.total, hourly_rate, amount,
                         f"Temel ücret {seg.total / 60:.2f} saat × {hourly_rate} TL")]


class NightPremiumStrategy(PayRuleStrategy):
    def line_items(self, seg, hourly_rate, cfg):
        # Hafta sonu gecesi: prim birikmiyorsa (stack=False) yalnızca yüksek olan prim uygulanır.
        takes_weekend_night = cfg.stack_premiums or cfg.night_premium_rate > cfg.weekend_premium_rate
        minutes = seg.night_weekday + (seg.weekend_night if takes_weekend_night else 0)
        if minutes == 0:
            return []
        rate = money(hourly_rate * cfg.night_premium_rate)
        amount = money(Decimal(minutes) / SIXTY * hourly_rate * cfg.night_premium_rate)
        return [LineItem(LineItemType.NIGHT_PREMIUM, minutes, rate, amount,
                         f"Gece farkı %{cfg.night_premium_rate * 100:.0f} – {minutes / 60:.2f} saat")]


class WeekendPremiumStrategy(PayRuleStrategy):
    def line_items(self, seg, hourly_rate, cfg):
        takes_weekend_night = cfg.stack_premiums or cfg.weekend_premium_rate >= cfg.night_premium_rate
        minutes = seg.weekend_day + (seg.weekend_night if takes_weekend_night else 0)
        if minutes == 0:
            return []
        rate = money(hourly_rate * cfg.weekend_premium_rate)
        amount = money(Decimal(minutes) / SIXTY * hourly_rate * cfg.weekend_premium_rate)
        return [LineItem(LineItemType.WEEKEND_PREMIUM, minutes, rate, amount,
                         f"Hafta sonu farkı %{cfg.weekend_premium_rate * 100:.0f} – {minutes / 60:.2f} saat")]


class PlatformFeeStrategy(PayRuleStrategy):
    """Service fee charged to the business per approved hour (not paid to the worker)."""

    def line_items(self, seg, hourly_rate, cfg):
        if seg.total == 0:
            return []
        amount = money(Decimal(seg.total) / SIXTY * cfg.platform_fee_per_hour)
        return [LineItem(LineItemType.PLATFORM_FEE, seg.total, cfg.platform_fee_per_hour, amount,
                         f"Platform hizmet bedeli {seg.total / 60:.2f} saat × {cfg.platform_fee_per_hour} TL")]


DEFAULT_STRATEGIES: tuple[PayRuleStrategy, ...] = (
    NormalRateStrategy(), NightPremiumStrategy(), WeekendPremiumStrategy(), PlatformFeeStrategy(),
)


class PayCalculator:
    """Context object of the Strategy pattern."""

    def __init__(self, cfg: PayRuleConfig | None = None,
                 strategies: tuple[PayRuleStrategy, ...] = DEFAULT_STRATEGIES):
        self.cfg = cfg or PayRuleConfig()
        self.strategies = strategies

    def calculate(self, start: datetime, end: datetime, approved_minutes: int,
                  hourly_rate: Decimal) -> list[LineItem]:
        """``start``/``end`` = scheduled (or verified) interval used for time categories;
        ``approved_minutes`` = minutes the business approved after breaks."""
        if approved_minutes <= 0:
            return []
        seg = segment_minutes(start, end, self.cfg)
        if approved_minutes > seg.total:
            # approved more than the interval (overtime) – extend at the end
            seg = segment_minutes(start, start + timedelta(minutes=approved_minutes), self.cfg)
        seg = scale_to_payable(seg, approved_minutes)
        items: list[LineItem] = []
        for strategy in self.strategies:
            items.extend(strategy.line_items(seg, hourly_rate, self.cfg))
        return items
