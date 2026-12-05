FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir . && useradd -r detector
USER detector
EXPOSE 8080
# Secrets (DB URL, JWT secret, Sentry DSN, store credentials) come from the environment.
# Hosts such as Render set PORT; 8080 is the default elsewhere.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips=*"]
