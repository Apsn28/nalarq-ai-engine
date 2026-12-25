FROM node:22-bookworm-slim AS frontend
WORKDIR /project/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
WORKDIR /project
COPY --chown=10001:10001 app ./app
COPY --chown=10001:10001 data ./data
COPY --chown=10001:10001 artifacts ./artifacts
COPY --chown=10001:10001 alembic.ini requirements.txt ./
COPY --chown=10001:10001 migrations ./migrations
COPY --chown=10001:10001 --from=frontend /project/frontend/dist ./frontend/dist
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --uid 10001 --create-home nalarq \
    && mkdir /database \
    && chown nalarq:nalarq /database
USER nalarq
ENV NALARQ_DATABASE_URL=sqlite:////database/nalarq.sqlite3
EXPOSE 8000
CMD ["sh","-c","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
