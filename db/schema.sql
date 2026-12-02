-- GigWork – PostgreSQL 16 ilişkisel veritabanı şeması
-- Kritik iş kuralları veritabanı kısıtlarıyla da güvenceye alınır:
--   * aynı çalışan aynı vardiyaya bir kez başvurur              (uq_assignment_worker_shift)
--   * bir atamaya tek kazanç ve tek ödeme kaydı                  (UNIQUE assignment_id)
--   * bir çalışanın onaylı vardiyaları zamanda çakışamaz         (ex_worker_no_overlap – btree_gist)
--   * bir yedek teklif zinciri yalnızca bir kez kabul edilir     (uq_offer_one_accepted)
--   * puan 1–5, değerlendirme yön başına tek                     (CHECK + UNIQUE)

CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TYPE user_role          AS ENUM ('WORKER','BUSINESS_ADMIN','PLATFORM_ADMIN');
CREATE TYPE account_status     AS ENUM ('PENDING_REVIEW','ACTIVE','SUSPENDED');
CREATE TYPE shift_status       AS ENUM ('DRAFT','OPEN','FULL','IN_PROGRESS','COMPLETED','CANCELLED');
CREATE TYPE assignment_status  AS ENUM ('APPLIED','ACCEPTED','CHECKED_IN','COMPLETED','HOURS_APPROVED',
                                        'PAYMENT_RECORDED','REJECTED','WITHDRAWN','CANCELLED','NO_SHOW','DISPUTED');
CREATE TYPE document_status    AS ENUM ('PENDING','APPROVED','REJECTED');
CREATE TYPE line_item_type     AS ENUM ('BASE_PAY','NIGHT_PREMIUM','WEEKEND_PREMIUM','PLATFORM_FEE');
CREATE TYPE payment_status     AS ENUM ('PENDING','PROCESSING','PAID','FAILED');
CREATE TYPE offer_status       AS ENUM ('PENDING','ACCEPTED','DECLINED','EXPIRED','SUPERSEDED');
CREATE TYPE rating_direction   AS ENUM ('BUSINESS_TO_WORKER','WORKER_TO_BUSINESS');

-- ------------------------------------------------------------------ işletme
CREATE TABLE business (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(150) NOT NULL,
    sector          VARCHAR(60)  NOT NULL,
    contact_person  VARCHAR(120) NOT NULL,
    status          account_status NOT NULL DEFAULT 'PENDING_REVIEW',
    rating_sum      INT NOT NULL DEFAULT 0,
    rating_count    INT NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE work_location (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id  UUID NOT NULL REFERENCES business(id) ON DELETE CASCADE,
    name         VARCHAR(120) NOT NULL,
    address      TEXT NOT NULL,
    city         VARCHAR(60) NOT NULL,
    district     VARCHAR(60) NOT NULL,
    lat          NUMERIC(9,6) NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lng          NUMERIC(9,6) NOT NULL CHECK (lng BETWEEN -180 AND 180),
    radius_m     INT NOT NULL DEFAULT 150 CHECK (radius_m BETWEEN 30 AND 2000)
);

-- ------------------------------------------------------------------ kullanıcı
CREATE TABLE app_user (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email          VARCHAR(254) NOT NULL UNIQUE,
    password_hash  TEXT NOT NULL,
    role           user_role NOT NULL,
    full_name      VARCHAR(120) NOT NULL,
    phone          VARCHAR(20),
    status         account_status NOT NULL DEFAULT 'ACTIVE',
    business_id    UUID REFERENCES business(id),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_business_admin_has_business
        CHECK ((role = 'BUSINESS_ADMIN') = (business_id IS NOT NULL))
);

CREATE TABLE worker_profile (
    user_id           UUID PRIMARY KEY REFERENCES app_user(id) ON DELETE CASCADE,
    city              VARCHAR(60) NOT NULL,
    district          VARCHAR(60) NOT NULL,
    home_lat          NUMERIC(9,6) NOT NULL,
    home_lng          NUMERIC(9,6) NOT NULL,
    experience_years  SMALLINT NOT NULL DEFAULT 0 CHECK (experience_years >= 0),
    max_travel_km     NUMERIC(5,1) NOT NULL DEFAULT 15,
    rating_sum        INT NOT NULL DEFAULT 0,
    rating_count      INT NOT NULL DEFAULT 0,
    completed_shifts  INT NOT NULL DEFAULT 0,
    no_show_count     INT NOT NULL DEFAULT 0
);

CREATE TABLE skill (
    code  VARCHAR(40) PRIMARY KEY,
    name  VARCHAR(80) NOT NULL
);

CREATE TABLE worker_skill (
    worker_id   UUID REFERENCES worker_profile(user_id) ON DELETE CASCADE,
    skill_code  VARCHAR(40) REFERENCES skill(code),
    PRIMARY KEY (worker_id, skill_code)
);

CREATE TABLE worker_availability (
    id         BIGSERIAL PRIMARY KEY,
    worker_id  UUID NOT NULL REFERENCES worker_profile(user_id) ON DELETE CASCADE,
    weekday    SMALLINT NOT NULL CHECK (weekday BETWEEN 0 AND 6),
    start_time TIME NOT NULL,
    end_time   TIME NOT NULL
);

CREATE TABLE document_type (
    code  VARCHAR(40) PRIMARY KEY,
    name  VARCHAR(80) NOT NULL
);

CREATE TABLE worker_document (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    worker_id    UUID NOT NULL REFERENCES worker_profile(user_id) ON DELETE CASCADE,
    doc_type     VARCHAR(40) NOT NULL REFERENCES document_type(code),
    file_ref     TEXT NOT NULL,
    expires_at   DATE,
    status       document_status NOT NULL DEFAULT 'PENDING',
    reviewed_by  UUID REFERENCES app_user(id),
    review_note  TEXT,
    expiry_notice_sent BOOLEAN NOT NULL DEFAULT FALSE,   -- süre uyarısı tek sefer
    uploaded_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_document_expiry ON worker_document (expires_at) WHERE status = 'APPROVED';

-- ------------------------------------------------------------------ vardiya
CREATE TABLE shift (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id           UUID NOT NULL REFERENCES business(id),
    location_id           UUID NOT NULL REFERENCES work_location(id),
    title                 VARCHAR(120) NOT NULL,
    category              VARCHAR(40)  NOT NULL,
    description           TEXT,
    start_at              TIMESTAMPTZ NOT NULL,
    end_at                TIMESTAMPTZ NOT NULL,
    headcount             SMALLINT NOT NULL CHECK (headcount > 0),
    hourly_rate           NUMERIC(10,2) NOT NULL CHECK (hourly_rate > 0),
    break_minutes         SMALLINT NOT NULL DEFAULT 0 CHECK (break_minutes >= 0),
    application_deadline  TIMESTAMPTZ NOT NULL,
    status                shift_status NOT NULL DEFAULT 'DRAFT',
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (end_at > start_at),
    CHECK (application_deadline <= start_at)
);
CREATE INDEX ix_shift_search ON shift (status, start_at, category);

CREATE TABLE shift_required_skill (
    shift_id    UUID REFERENCES shift(id) ON DELETE CASCADE,
    skill_code  VARCHAR(40) REFERENCES skill(code),
    PRIMARY KEY (shift_id, skill_code)
);

CREATE TABLE shift_required_document (
    shift_id  UUID REFERENCES shift(id) ON DELETE CASCADE,
    doc_type  VARCHAR(40) REFERENCES document_type(code),
    PRIMARY KEY (shift_id, doc_type)
);

-- ------------------------------------------------------------------ başvuru / atama
CREATE TABLE assignment (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shift_id              UUID NOT NULL REFERENCES shift(id),
    worker_id             UUID NOT NULL REFERENCES worker_profile(user_id),
    status                assignment_status NOT NULL DEFAULT 'APPLIED',
    via_backup_offer      BOOLEAN NOT NULL DEFAULT FALSE,
    -- vardiya zamanı kopyası: çakışma kısıtı için (shift tablosundan tetikleyiciyle güncellenir)
    work_period           TSTZRANGE NOT NULL,
    check_in_at           TIMESTAMPTZ,
    check_in_lat          NUMERIC(9,6),
    check_in_lng          NUMERIC(9,6),
    check_in_distance_m   NUMERIC(8,1),
    check_out_at          TIMESTAMPTZ,
    check_out_lat         NUMERIC(9,6),
    check_out_lng         NUMERIC(9,6),
    check_out_distance_m  NUMERIC(8,1),
    attendance_flags      TEXT[] NOT NULL DEFAULT '{}',
    approved_minutes      INT CHECK (approved_minutes >= 0),
    approved_by           UUID REFERENCES app_user(id),
    approval_note         TEXT,
    reminder_sent_at      TIMESTAMPTZ,           -- vardiya hatırlatması tek sefer gönderilir
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_assignment_worker_shift UNIQUE (shift_id, worker_id),
    -- Çalışanın aktif atamaları zaman olarak çakışamaz
    CONSTRAINT ex_worker_no_overlap EXCLUDE USING gist (
        worker_id WITH =, work_period WITH &&
    ) WHERE (status IN ('ACCEPTED','CHECKED_IN','COMPLETED','HOURS_APPROVED','PAYMENT_RECORDED','DISPUTED'))
);
CREATE INDEX ix_assignment_shift_status ON assignment (shift_id, status);

-- Durum geçmişi (State deseninin denetim izi)
CREATE TABLE assignment_status_history (
    id             BIGSERIAL PRIMARY KEY,
    assignment_id  UUID NOT NULL REFERENCES assignment(id) ON DELETE CASCADE,
    status         assignment_status NOT NULL,
    changed_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    changed_by     UUID REFERENCES app_user(id)
);

-- ------------------------------------------------------------------ ücret ve ödeme
CREATE TABLE pay_rule_version (
    version                VARCHAR(20) PRIMARY KEY,
    platform_fee_per_hour  NUMERIC(8,2) NOT NULL,
    night_premium_rate     NUMERIC(4,3) NOT NULL,
    weekend_premium_rate   NUMERIC(4,3) NOT NULL,
    night_start            TIME NOT NULL DEFAULT '22:00',
    night_end              TIME NOT NULL DEFAULT '06:00',
    stack_premiums         BOOLEAN NOT NULL DEFAULT FALSE,
    valid_from             TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by             UUID REFERENCES app_user(id)
);

CREATE TABLE earnings_record (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assignment_id  UUID NOT NULL UNIQUE REFERENCES assignment(id),   -- idempotent hesap
    shift_id       UUID NOT NULL REFERENCES shift(id),
    worker_id      UUID NOT NULL REFERENCES worker_profile(user_id),
    business_id    UUID NOT NULL REFERENCES business(id),
    work_date      DATE NOT NULL,
    rule_version   VARCHAR(20) NOT NULL REFERENCES pay_rule_version(version),
    worker_amount  NUMERIC(12,2) NOT NULL,
    platform_fee   NUMERIC(12,2) NOT NULL,
    calculated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE earnings_line_item (
    id           BIGSERIAL PRIMARY KEY,
    earnings_id  UUID NOT NULL REFERENCES earnings_record(id) ON DELETE CASCADE,
    type         line_item_type NOT NULL,
    minutes      INT NOT NULL CHECK (minutes >= 0),
    rate         NUMERIC(10,2) NOT NULL,
    amount       NUMERIC(12,2) NOT NULL,
    description  TEXT
);

CREATE TABLE payment_record (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assignment_id  UUID NOT NULL UNIQUE REFERENCES assignment(id),   -- vardiya başına tek ödeme kaydı
    earnings_id    UUID NOT NULL UNIQUE REFERENCES earnings_record(id),
    worker_id      UUID NOT NULL REFERENCES worker_profile(user_id),
    business_id    UUID NOT NULL REFERENCES business(id),
    work_date      DATE NOT NULL,
    worker_amount  NUMERIC(12,2) NOT NULL,
    service_fee    NUMERIC(12,2) NOT NULL,
    status         payment_status NOT NULL DEFAULT 'PENDING',
    reference      VARCHAR(40) NOT NULL UNIQUE,                       -- simülasyon referansı
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_payment_worker_date ON payment_record (worker_id, work_date);
CREATE INDEX ix_payment_business_date ON payment_record (business_id, work_date);

-- ------------------------------------------------------------------ yedek teklif
CREATE TABLE backup_offer (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shift_id                UUID NOT NULL REFERENCES shift(id),
    worker_id               UUID NOT NULL REFERENCES worker_profile(user_id),
    replaced_assignment_id  UUID NOT NULL REFERENCES assignment(id),
    score                   NUMERIC(6,4) NOT NULL,
    status                  offer_status NOT NULL DEFAULT 'PENDING',
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at              TIMESTAMPTZ NOT NULL,
    UNIQUE (shift_id, worker_id)
);
-- Bir boş kontenjan için yalnızca bir teklif kabul edilebilir
CREATE UNIQUE INDEX uq_offer_one_accepted ON backup_offer (replaced_assignment_id) WHERE status = 'ACCEPTED';
CREATE INDEX ix_offer_pending_expiry ON backup_offer (expires_at) WHERE status = 'PENDING';

-- ------------------------------------------------------------------ puan, bildirim, şikâyet
CREATE TABLE rating (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assignment_id  UUID NOT NULL REFERENCES assignment(id),
    direction      rating_direction NOT NULL,
    rater_id       UUID NOT NULL REFERENCES app_user(id),
    ratee_id       UUID NOT NULL,
    stars          SMALLINT NOT NULL CHECK (stars BETWEEN 1 AND 5),
    criteria       JSONB NOT NULL,
    comment        VARCHAR(500),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (assignment_id, direction)
);

CREATE TABLE notification (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    type        VARCHAR(30) NOT NULL,
    message     TEXT NOT NULL,
    is_read     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_notification_inbox ON notification (user_id, is_read, created_at DESC);

CREATE TABLE complaint (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raised_by      UUID NOT NULL REFERENCES app_user(id),
    assignment_id  UUID REFERENCES assignment(id),
    subject        VARCHAR(150) NOT NULL,
    description    TEXT NOT NULL,
    status         VARCHAR(10) NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','RESOLVED','REJECTED')),
    resolution     TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------------ olay günlüğü (outbox / işlem kayıtları)
CREATE TABLE event_log (
    id            BIGSERIAL PRIMARY KEY,
    event_id      VARCHAR(32) NOT NULL UNIQUE,
    event_name    VARCHAR(60) NOT NULL,
    payload       JSONB NOT NULL,
    occurred_at   TIMESTAMPTZ NOT NULL,
    published_at  TIMESTAMPTZ           -- outbox yayıncısı doldurur
);
CREATE INDEX ix_event_unpublished ON event_log (id) WHERE published_at IS NULL;

-- Denetim izi değiştirilemez
CREATE RULE event_log_no_update AS ON UPDATE TO event_log
    WHERE OLD.payload IS DISTINCT FROM NEW.payload DO INSTEAD NOTHING;
CREATE RULE event_log_no_delete AS ON DELETE TO event_log DO INSTEAD NOTHING;
