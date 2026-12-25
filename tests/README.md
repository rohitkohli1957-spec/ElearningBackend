# Backend tests

Run from `ElearningBackend`:

```bash
pytest -q
```

The current tests cover route registration and request/response schema contracts without requiring PostgreSQL. Integration tests must be added with a test `DATABASE_URL` before the backend is considered verified.
