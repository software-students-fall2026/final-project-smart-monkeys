FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GAME_ENGINE_URL=http://game-engine:5001

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY *.py ./
COPY data/ data/
COPY templates/ templates/
COPY static/ static/

RUN useradd --create-home appuser
USER appuser

RUN gunicorn --check-config "app:create_app()"

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:create_app()"]
