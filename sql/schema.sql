-- Student Records Management System — PostgreSQL schema
-- Compatible with PostgreSQL 13+. Safe to re-run only on an empty database.

BEGIN;

-- ── administrators ─────────────────────────────────────────────
CREATE TABLE administrators (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    email         VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(100) NOT NULL,
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    last_login    TIMESTAMPTZ
);
CREATE INDEX ix_administrators_username ON administrators (username);
CREATE INDEX ix_administrators_email    ON administrators (email);

-- ── students ───────────────────────────────────────────────────
CREATE TABLE students (
    id                  SERIAL PRIMARY KEY,
    registration_number VARCHAR(20) NOT NULL UNIQUE,
    first_name          VARCHAR(60) NOT NULL,
    last_name           VARCHAR(60) NOT NULL,
    gender              VARCHAR(10) NOT NULL,
    date_of_birth       DATE        NOT NULL,
    email               VARCHAR(120) UNIQUE,
    phone               VARCHAR(20),
    address             TEXT,
    city                VARCHAR(60),
    country             VARCHAR(60),
    registration_date   DATE        NOT NULL DEFAULT CURRENT_DATE,
    status              VARCHAR(15) NOT NULL DEFAULT 'Active',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_students_gender  CHECK (gender IN ('Male','Female','Other')),
    CONSTRAINT ck_students_status  CHECK (status IN ('Active','Inactive','Graduated','Suspended')),
    CONSTRAINT ck_students_dob_past CHECK (date_of_birth < CURRENT_DATE)
);
CREATE INDEX ix_students_registration_number ON students (registration_number);
CREATE INDEX ix_students_email               ON students (email);
CREATE INDEX ix_students_first_name          ON students (first_name);
CREATE INDEX ix_students_last_name           ON students (last_name);

-- ── courses ────────────────────────────────────────────────────
CREATE TABLE courses (
    id           SERIAL PRIMARY KEY,
    course_code  VARCHAR(15)  NOT NULL UNIQUE,
    course_name  VARCHAR(120) NOT NULL,
    description  TEXT,
    credits      INTEGER      NOT NULL DEFAULT 3,
    department   VARCHAR(80),
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_courses_credits CHECK (credits BETWEEN 1 AND 12)
);
CREATE INDEX ix_courses_course_code ON courses (course_code);

-- ── enrollments ────────────────────────────────────────────────
CREATE TABLE enrollments (
    id          SERIAL PRIMARY KEY,
    student_id  INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id   INTEGER NOT NULL REFERENCES courses(id)  ON DELETE CASCADE,
    enrolled_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    grade       VARCHAR(2),
    CONSTRAINT uq_enrollment_student_course UNIQUE (student_id, course_id),
    CONSTRAINT ck_enrollments_grade CHECK (grade IS NULL OR grade IN ('A','B','C','D','E','F'))
);
CREATE INDEX ix_enrollments_student_id ON enrollments (student_id);
CREATE INDEX ix_enrollments_course_id  ON enrollments (course_id);

-- ── updated_at trigger ─────────────────────────────────────────
CREATE OR REPLACE FUNCTION trg_set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER students_set_updated_at
BEFORE UPDATE ON students
FOR EACH ROW EXECUTE FUNCTION trg_set_updated_at();

COMMIT;