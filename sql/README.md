# SQL scripts

Two SQL files live here:

- **`schema.sql`** — full schema definition (tables, indexes, constraints, `updated_at` trigger). Use when you want to provision the database without running Flask-Migrate.
- **`seed.sql`** — sample data for manual testing. Load after `schema.sql` or after `flask db upgrade`.

## When to use which

| Situation | Recommended |
|---|---|
| Local development | `flask db upgrade` |
| CI pipeline (fresh DB each run) | `psql -f sql/schema.sql` |
| DBA review / handoff | `sql/schema.sql` |
| Production first deploy | `flask db upgrade` (keeps history), or `schema.sql` + `flask db stamp head` |

## Applying `schema.sql` on a fresh database

```bash
sudo -u postgres psql -c "DROP DATABASE IF EXISTS student_records;"
sudo -u postgres psql -c "CREATE DATABASE student_records OWNER student_admin;"
sudo -u postgres psql -d student_records -f sql/schema.sql
```

If you then want Alembic to track future changes:

```bash
export FLASK_APP=run.py FLASK_ENV=development
flask db stamp head
```

## Loading sample data

```bash
sudo -u postgres psql -d student_records -f sql/seed.sql
```

## Resetting everything

```bash
sudo -u postgres psql -d student_records <<'SQL'
DROP TABLE IF EXISTS enrollments, students, courses, administrators CASCADE;
SQL
flask db upgrade
```

Or with `schema.sql`:

```bash
sudo -u postgres psql -d student_records <<'SQL'
DROP TABLE IF EXISTS enrollments, students, courses, administrators CASCADE;
SQL
sudo -u postgres psql -d student_records -f sql/schema.sql
```
