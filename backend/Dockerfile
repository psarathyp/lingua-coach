FROM python:3.13-slim

# Print logs straight away and don't write .pyc files into the mounted folder.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install packages first, so Docker can reuse this layer when only code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# fastapi dev reloads on code changes; --host 0.0.0.0 makes it reachable from outside the container.
# Migrations run first, so the tables always match the models; if one fails, the server doesn't start.
# exec hands the process over to fastapi, so it receives Docker's stop signal directly.
CMD ["sh", "-c", "alembic upgrade head && exec fastapi dev app/main.py --host 0.0.0.0 --port 8000"]
