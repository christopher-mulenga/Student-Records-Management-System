#!/usr/bin/env bash
# verify.sh — full end-to-end smoke test.
# Assumes: PostgreSQL is running, `student_records` DB exists,
#          `.env` is populated, venv is active.

set -euo pipefail

echo "── 1. Apply migrations ────────────────────────────────"
FLASK_APP=run.py FLASK_ENV=development flask db upgrade

echo "── 2. Tables + constraints ────────────────────────────"
psql -h localhost -U student_admin -d student_records -Atc "SELECT COUNT(*) = 3 FROM pg_tables WHERE schemaname = 'public' AND tablename IN ('students','courses','enrollments');" | grep -qx "t" || { echo "FAIL: tables missing"; exit 1; }
psql -h localhost -U student_admin -d student_records -c "\d students" \
  | grep -q "ck_students_dob_past" \
  || { echo "FAIL: DOB check constraint missing"; exit 1; }
echo "OK"

echo "── 3. Unit + integration tests ────────────────────────"
pytest -q || { echo "FAIL: pytest failed"; exit 1; }

echo "── 4. Boot dev server ─────────────────────────────────"
FLASK_APP=run.py FLASK_ENV=development python run.py >/tmp/sr.log 2>&1 &
APP_PID=$!
trap 'kill $APP_PID 2>/dev/null || true' EXIT
sleep 2

echo "── 5. Public routes respond ───────────────────────────"
for path in /login /register; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:5000$path")
  [ "$code" = "200" ] || { echo "FAIL: $path → $code"; exit 1; }
  echo "  $path → 200"
done

echo "── 6. Auth guard redirects protected routes ───────────"
for path in / /students/ /courses/; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:5000$path")
  [ "$code" = "302" ] || { echo "FAIL: $path → $code"; exit 1; }
  echo "  $path → 302"
done

echo "── 7. Security headers present ────────────────────────"
hdrs=$(curl -s -D - -o /dev/null http://127.0.0.1:5000/login)
for h in X-Content-Type-Options X-Frame-Options Referrer-Policy Content-Security-Policy; do
  echo "$hdrs" | grep -qi "^$h:" || { echo "FAIL: missing $h"; exit 1; }
  echo "  $h ✓"
done

echo "── 8. CSRF rejects tokenless POST ─────────────────────"
code=$(curl -s -o /dev/null -w "%{http_code}" -X POST http://127.0.0.1:5000/login)
[ "$code" = "400" ] || { echo "FAIL: CSRF guard → $code"; exit 1; }
echo "  POST /login without token → 400 ✓"

echo "── 9. Static assets reachable ─────────────────────────"
for asset in /static/css/style.css /static/js/main.js; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:5000$asset")
  [ "$code" = "200" ] || { echo "FAIL: $asset → $code"; exit 1; }
  echo "  $asset → 200"
done

echo "── 10. Custom 404 ─────────────────────────────────────"
code=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:5000/nope)
[ "$code" = "404" ] || { echo "FAIL: 404 → $code"; exit 1; }
echo "  /nope → 404 ✓"

echo
echo "═══════════════════════════════════════════════════════"
echo "  All automated checks passed. Now verify manually:"
echo "    · Log in via the browser"
echo "    · Create, edit, delete a student"
echo "    · Create a course, enroll a student, set a grade"
echo "    · Check dashboard counts against psql"
echo "    · Resize to 375 px — sidebar collapses, hamburger works"
echo "═══════════════════════════════════════════════════════"
