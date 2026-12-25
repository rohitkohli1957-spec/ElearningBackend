# Database migrations

The backend uses PostgreSQL as its source of truth. Apply migrations in filename order using the PostgreSQL client or the team-approved migration runner.

```bash
psql "$DATABASE_URL" -f migrations/001_initial.sql
psql "$DATABASE_URL" -f migrations/002_seed_demo.sql
```

Never run the demo seed against production. A future migration runner must record applied filenames and provide a reviewed forward-fix or rollback note for every migration.
