FROM node:20-alpine AS frontend-builder

WORKDIR /frontend

COPY frontend/web_dashboard/package*.json ./
RUN npm install

COPY frontend/web_dashboard/ ./
RUN VITE_API_URL="" npm run build

FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY backend/ .

COPY --from=frontend-builder /frontend/dist /app/static

RUN pip install -r requirements-placementflow.txt --no-cache-dir

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "placementflow.main:app", "--host", "0.0.0.0", "--port", "8000"]
