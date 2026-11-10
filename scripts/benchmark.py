"""Basit performans ölçümü (tek süreç, bellek içi depo). Kullanım: python scripts/benchmark.py"""
import statistics
import sys
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.container import build_container  # noqa: E402
from app.domain.pricing import PayCalculator  # noqa: E402
from app.seed import SALON, seed  # noqa: E402
import app.security as sec  # noqa: E402


def timeit(fn, n):
    xs = []
    for _ in range(n):
        t = time.perf_counter(); fn(); xs.append((time.perf_counter() - t) * 1000)
    xs.sort()
    return statistics.median(xs), xs[int(len(xs) * 0.95) - 1]


sec._ITER = 1000   # kayıt maliyetini ölçümden çıkarmak için (yalnızca benchmark)
c = build_container(now=datetime(2026, 11, 9, 10)); d = seed(c); admin = d["admin"]
for i in range(1000):
    u = c.accounts.register_worker(email=f"w{i}@x.l", password="Sifre1234", full_name=f"W{i}", phone="",
                                   city="İstanbul", district="", home=SALON,
                                   skills={"karsilama"} if i % 2 else {"sayim"})
    doc = c.accounts.upload_document(u, doc_type="KIMLIK", file_ref="x", expires_at=None)
    c.accounts.review_document(admin, doc.id, True)
calc = PayCalculator()
s = next(x for x in d["shifts"] if x.title == "Etkinlik karşılama")
w = d["workers"][0]
print("Ücret hesabı (8 sa gece vardiyası)        medyan/p95 ms: %.3f / %.3f" % timeit(
    lambda: calc.calculate(datetime(2026, 11, 11, 22), datetime(2026, 11, 12, 6), 480, Decimal("300")), 300))
print("Uygunluk kontrolü (Specification, 1 aday)  medyan/p95 ms: %.3f / %.3f" % timeit(
    lambda: c.applications.check_eligibility(w, s.id), 300))
print("Yedek aday sıralama (1.008 çalışan)        medyan/p95 ms: %.1f / %.1f" % timeit(
    lambda: c.backups.rank_candidates(s.id), 20))
from app.application.shift_service import SearchFilters
print("İş arama (filtre + sıralama)               medyan/p95 ms: %.3f / %.3f" % timeit(
    lambda: c.shifts.search(SearchFilters(city="İstanbul", sort="rate")), 300))
