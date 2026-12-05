
FROM python:3.13-slim


COPY --from=ghcr.io/astral-sh/uv:0.13.1 /uv /uvx /bin/


ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8000


WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev


COPY . .
RUN SECRET_KEY=build-only DATABASE_URL=sqlite:////tmp/build.db python manage.py collectstatic --noinput

# Run as a normal user, not root: a bug in the app can then do much less damage.
RUN useradd --create-home --uid 1000 app && chown -R app:app /app
USER app

EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]

CMD ["gunicorn", "config.wsgi:application", "--workers", "3", "--access-logfile", "-"]