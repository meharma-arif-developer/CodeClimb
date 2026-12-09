# Deployment guide (production preparation)
This project is tested locally only. These steps prepare a real deployment; they have not been run on a live server.

1. **Never use `python run.py` in production** (it enables the debug server). Use a production WSGI server:
   - Windows: `pip install waitress` then `waitress-serve --listen=0.0.0.0:8000 run:app`
   - Linux: `pip install gunicorn` then `gunicorn -w 3 -b 0.0.0.0:8000 run:app`
2. Put it behind HTTPS (Nginx, Caddy or your host's TLS) and set `COOKIE_SECURE=1`.
3. Set a long random `SECRET_KEY` in the server's environment (not in Git).
4. Set `JUDGE0_*` (and optionally `MAIL_*`). For heavy use, self-host Judge0 and change only `JUDGE0_BASE_URL`.
5. Run `flask db upgrade`, `flask seed-content`, `flask create-admin` once.
6. SQLite is fine for a class project; for many users move to PostgreSQL by changing `DATABASE_URL` and adding the driver.
7. The rate limiter stores counters in memory. With several worker processes, set `RATELIMIT_STORAGE_URI` to a Redis URL.
8. Back up `instance/codeclimb.db` regularly.
9. Not yet implemented: Content-Security-Policy header (needs browser testing with Monaco), log shipping, monitoring.
