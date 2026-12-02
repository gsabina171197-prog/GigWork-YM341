# v1.3 güncel ek

111 yerel test başarılı (33 API/adapter + 78 domain), 3 gerçek PostgreSQL testi atlandı. Yeni kapsam oranı ölçülmedi. Aşağıdaki 102 test ve %88 kapsam v1.2 geçmiş kanıtlarıdır. Güncel test komutu ve durum: [POSTGRESQL_v1_3.md](POSTGRESQL_v1_3.md).

# Test Raporu

Komut: `cd backend && pytest -v` · CI: GitHub Actions (Python 3.12, `pytest --cov=app`), her push ve Pull Request'te.

Test düzeyleri: **birim** (desen sınıfları tek başına), **senaryo/servis entegrasyonu** (gerçek composition root + olay yolu + depo), **HTTP entegrasyonu** (FastAPI TestClient ile router → servis → domain → olay zinciri), **tarayıcı uçtan uca** (Playwright).

| Test dosyası | Kapsam | Test sayısı |
|---|---|---|
| test_pricing_strategy.py | Strategy: PDF örneği (2.160 TL), gece vardiyası, hafta sonu, gece yarısını geçen vardiya, mola, prim birikimi, yeni kural ekleme (OCP) | 9 |
| test_state_pattern.py | State: mutlu yol, geçersiz geçişler, uyuşmazlık, gelmeme, vardiya yaşam döngüsü, değişmezler | 16 (parametrik dahil) |
| test_specification_pattern.py | Specification: beceri, belge, belge süresi, çakışma, son başvuru, müsaitlik (gece yarısı), bileşik kurallar, tüm nedenlerin toplanması | 9 |
| test_scenarios.py | PDF §4 Senaryo 1–5 uçtan uca; geofence ve manuel inceleme; eksik çıkış taraması; uyuşmazlık; yedek teklif dalgaları; **eşzamanlı kabul (thread)**; işletme veri izolasyonu; RBAC; kontenjan; puanlama; raporlar; denetim kaydı; ücret kuralı sürümü; arama/filtre; belge süresi; ödeme durum geçişleri, başlangıçtan sonra atanan yedeğin gelmeme süresi | 26 |
| test_security.py | Parola özeti, token imzası, rol yükseltme denemesi, süre dolumu, giriş | 5 |
| test_robustness.py | Kod incelemesinde bulunan hataların regresyon testleri: olayların kilit dışında yayımlanması (deadlock önlemi), orantılı mola, yedek çalışan için gelmeme süresi, süresi geçen teklifin listelenmemesi, kontenjan düşürülünce ilanın dolması, düzenlemede doğrulama/normalizasyon, taslak ilan gizliliği, tek seferlik belge ve vardiya hatırlatması, profil doğrulama | 13 |
| test_api.py | HTTP katmanı (FastAPI TestClient): 401, uçtan uca akış, hata→HTTP eşleme, OpenAPI | 4 |
| test_api_integration.py | HTTP entegrasyonu: rol yetkisi (403), sahte token (401), sınır dışı giriş + açıklamalı onay, girdi doğrulama (422), gece vardiyası ücret kalemleri, gelmeme → yedek teklif → tek atama (409), ücret kuralı sürümü, bildirim | 9 |

| test_release_hardening.py | API girdi doğrulama, işletme yalıtımı, zaman dilimi, demo koruması, token sınırı | 11 (10 HTTP + 1 birim) |

**Sonuç:** 102 test, 102 başarılı, 0 başarısız, 0 atlanan; satır kapsamı %88 (2403/2723). 79 birim/senaryo/sağlamlık testi her ortamda; 23 HTTP entegrasyon testi FastAPI ve httpx kurulu ortamda (CI ve `KURULUM_WINDOWS.bat` sonrası) koşar.

## Kritik senaryoların beklenen–gerçekleşen tablosu

| # | Senaryo | Beklenen | Gerçekleşen |
|---|---|---|---|
| T1 | 8 sa × 250 TL, 20 TL/sa hizmet bedeli | Çalışan 2.000 TL, işletme 2.160 TL | ✔ 2.000,00 / 2.160,00 |
| T2 | 22:00–06:00, 300 TL | Temel 2.400 + gece farkı 600 + bedel 160 ayrı kalem | ✔ |
| T3 | Check-out sonrası | ShiftCompleted var, EarningsCalculated yok | ✔ |
| T4 | Saat onayı | Olay sırası ShiftCompleted → HoursApproved → EarningsCalculated → PaymentRecordCreated | ✔ |
| T5 | HoursApproved iki kez teslim | Tek kazanç + tek ödeme kaydı | ✔ |
| T6 | Sınır dışı giriş | OUTSIDE_GEOFENCE bayrağı; açıklamasız onay reddedilir | ✔ |
| T7 | Gelmeme | Yalnızca uygun adaylara 3 süreli teklif; gelmeyen çalışana teklif yok | ✔ |
| T8 | 3 aday aynı anda kabul | 1 atama, 2 × 409 CONFLICT | ✔ |
| T9 | Başka işletmenin verisi | 403 ACCESS_DENIED | ✔ |
| T10 | Tamamlanmamış vardiyaya puan | Reddedilir | ✔ |

## Arayüz uçtan uca testi (tarayıcı)

Önceki sürümün raporu Playwright çalıştırması bildirmektedir; bu çalıştırmanın ham kayıtları ZIP içinde bulunmadığı için bağımsız olarak doğrulanmamıştır. Birleştirilmiş sürümde Uvicorn başladı, `/api/health` HTTP 200 döndürdü. Chromium canlı gezinmeyi `ERR_BLOCKED_BY_ADMINISTRATOR` ile engelledi; tarayıcı provası bekliyor. `docs/ui/app/` görselleri önceki sürüme aittir.

## Gereksinim → test izlenebilirliği

| Gereksinim | Doğrulayan testler |
|---|---|
| FR-01 Kayıt, giriş, işletme onayı | `test_login`, `test_cannot_create_shift_until_business_approved`, `test_unauthenticated_request_is_rejected`, `test_invalid_token_is_rejected` |
| FR-02 Çalışan profili, müsaitlik, belgeler | `test_worker_updates_own_profile_but_not_others` (HTTP), `test_profile_update_is_validated_and_normalised`, `test_overnight_availability_window`, `test_document_review_and_expiry_scan`; profil ekranının kendisi tarayıcıda doğrulandı |
| FR-03 İşletme konumu ve coğrafi sınır | `test_geofence_violation_requires_manual_review`, `test_check_in_outside_geofence_is_flagged_and_needs_note_to_approve` |
| FR-04 İlan oluşturma, düzenleme, yayımlama, iptal | `test_reducing_headcount_to_accepted_count_fills_shift`, `test_edit_normalises_values_and_rejects_past_start`, `test_moving_start_earlier_pulls_application_deadline`, `test_draft_shift_is_visible_only_to_owner`, `test_shift_lifecycle_and_guards`, `test_full_shift_cannot_be_edited`, `test_shift_invariants`, `test_shift_edit_notifies_applicants_and_respects_state` |
| FR-05 Arama ve tahmini kazanç | `test_search_filters_and_estimate` |
| FR-06 Belge yükleme, onay, süre uyarısı | `test_document_review_and_expiry_scan`, `test_document_expiring_before_shift_is_not_valid` |
| FR-07 Uygunluk kontrolü ve ret nedenleri | `test_eligible_worker_can_apply`, `test_missing_skill_is_reported`, `test_missing_document_blocks_application`, `test_schedule_conflict_is_detected`, `test_deadline_passed`, `test_all_reasons_are_collected`, `test_specifications_compose_with_operators`, `test_domain_errors_map_to_http_codes` |
| FR-08 Başvuru kabul/ret, kontenjan | `test_scenario1_personnel_need_five_attendants`, `test_capacity_never_exceeded` |
| FR-09 Durum yaşam döngüsü | `test_assignment_happy_path_follows_pdf_lifecycle`, `test_illegal_transitions_from_applied`, `test_no_show_is_terminal_and_frees_slot`, `test_restore_state_from_database_value`, `test_cancellation_reopens_slot` |
| FR-10 Konumla giriş–çıkış ve bayraklar | `test_geofence_violation_requires_manual_review`, `test_check_in_too_early_is_rejected`, `test_missing_check_out_is_closed_by_sweep_and_flagged`, `test_check_in_outside_geofence_is_flagged_and_needs_note_to_approve`, `test_payload_validation_returns_422` |
| FR-11 Saat onayı ve uyuşmazlık | `test_suggested_minutes_deducts_break_proportionally`, `test_dispute_flow_resolved_by_platform_admin`, `test_dispute_then_resolution_leads_to_hours_approved`, `test_payment_cannot_be_recorded_before_hours_approval` |
| FR-12 Kalem bazlı ücret | `test_pricing_strategy.py` (9 test), `test_scenario3_night_shift_end_to_end`, `test_night_shift_earnings_breakdown_over_http` |
| FR-13 Günlük ödeme kaydı | `test_scenario2_and_5_location_checkin_approval_and_daily_payment`, `test_pay_chain_is_idempotent_on_redelivery`, `test_payment_status_transitions`, `test_full_flow_over_http` |
| FR-14 Karşılıklı puanlama | `test_mutual_rating_only_after_completion` |
| FR-15 Yedek çalışan teklifi | `test_expired_offers_are_not_listed_even_before_sweep`, `test_business_cannot_mark_late_assigned_backup_as_no_show_immediately`, `test_scenario4_no_show_backup_offer_single_assignment`, `test_backup_offers_expire_and_next_wave_is_sent`, `test_backup_search_exhausted_notifies_business`, `test_concurrent_backup_acceptance_assigns_exactly_one_worker`, `test_backup_worker_assigned_after_start_is_not_marked_no_show_immediately`, `test_no_show_triggers_backup_offer_and_only_one_backup_is_assigned` |
| FR-16 Bildirimler | `test_shift_reminder_is_sent_once_two_hours_before`, `test_document_expiry_notice_is_sent_once`, `test_acceptance_creates_notification_for_worker`, `test_shift_edit_notifies_applicants_and_respects_state`, `test_backup_search_exhausted_notifies_business` |
| FR-17 İşletme raporları | `test_business_report_metrics` |
| FR-18 Platform yönetimi ve denetim kaydı | `test_pay_rule_update_is_versioned`, `test_pay_rule_update_is_versioned_and_applies_to_new_calculations`, `test_audit_log_records_events` |
| NFR Eşzamanlılık | `test_events_are_published_outside_store_lock`, `test_concurrent_backup_acceptance_assigns_exactly_one_worker` |
| NFR Güvenlik / yalıtım | `test_security.py` (5 test), `test_business_data_is_isolated`, `test_worker_cannot_approve_hours_or_create_shifts`, `test_worker_cannot_use_business_or_admin_endpoints` |

## UML–kod tutarlılığı

`python scripts/check_uml_consistency.py` her push'ta CI'da (`uml` işi) çalışır; sınıf diyagramlarındaki sınıf/metot adlarını, durum diyagramlarındaki durumları, sıra diyagramlarındaki çağrıları ve ER varlıklarını kod ve `db/schema.sql` ile karşılaştırır. Son yerel çalıştırma: 11 dosyada betiğin isim/varlık kontrolleri geçti; bu semantik UML doğruluğunun tam kanıtı değildir. Mimari, bileşen, dağıtım ve use-case ayrıca elle incelenir. Hedef şema ve gerçek RAM deposu ayrıdır.

## Gerçek yerel sunucu doğrulaması
27 HTTP isteği Uvicorn üzerinden tamamlandı: demo reset, üç rol, konum giriş, gelmeme, yedek teklif kabulü, çıkış, saat onayı, ücret kaydı ve audit erişimi. Çalışan 1.215,00 TL; platform 90,00 TL; işletme toplam 1.305,00 TL. Kanıt: `evidence/live-http-smoke.json`. Tarayıcı testi değildir.
