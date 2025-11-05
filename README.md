# Agro Dala.IA Backend

ML-қуатты ауыл шаруашылығы ұсыныстар жүйесі FastAPI backend-пен.

## 🚀 Quick Start (Локал әзірлеу)

### Талаптар

- Docker & Docker Compose
- Python 3.10+
- (Қосымша) OpenWeather API key

### Орнату

1. **Clone және навигация:**
   ```bash
   git clone https://github.com/Zhasik1/agro-dala.ia.git
   cd agro-dala.ia
   ```

2. **Environment файлын жасау:**
   ```bash
   cp .env.example .env
   # .env файлын API кілттерімен өңдеу
   ```

3. **Сервистерді іске қосу:**
   ```bash
   docker-compose up -d
   ```

4. **Миграцияларды іске қосу:**
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

5. **Қызметтерге қол жеткізу:**
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Metrics: http://localhost:8000/metrics
   - MinIO Console: http://localhost:9001 (minioadmin / minioadmin123)

### Әзірлеу процесі

**Тестілер іске қосу:**
```bash
docker-compose exec backend pytest -v
```

**Логтарды қарау:**
```bash
docker-compose logs -f backend
```

**Database миграциялар:**
```bash
# Жаңа миграция жасау
docker-compose exec backend alembic revision --autogenerate -m "description"

# Миграцияларды қолдану
docker-compose exec backend alembic upgrade head

# Rollback
docker-compose exec backend alembic downgrade -1
```

**Сервистерді тоқтату:**
```bash
docker-compose down
```

---

## 🏗️ Архитектура

```
Flutter App → API Gateway → FastAPI Backend → PostgreSQL
                               ↓
                          ML Service (ONNX Runtime)
                               ↓
                          Redis (Celery)
                               ↓
                          MinIO/S3 (Reports/Models)
```

### Негізгі компоненттер

- **FastAPI Backend**: REST API, бизнес логика, endpoint-тар
- **PostgreSQL**: Дерекқор (users, farms, predictions, т.б.)
- **Redis**: Кэш және Celery broker
- **MinIO**: S3-compatible объектілік сақтау
- **ONNX Runtime**: ML model inference
- **Prometheus + Grafana**: Monitoring (болашақта)

## 📡 API Endpoints

### Health
- `GET /api/v1/health` — Қызмет денсаулығы
- `GET /api/v1/health/live` — Liveness probe (K8s)
- `GET /api/v1/health/ready` — Readiness probe (K8s)

### Predictions
- `POST /api/v1/predict-crop` — Crop ұсынысы (ONNX inference)
  ```json
  {
    "farm_id": "uuid",
    "coordinates": {"lat": 54.88, "lon": 69.14},
    "area_ha": 2.5,
    "season": "spring",
    "soil": {"N": 12, "P": 20, "K": 110, "pH": 5.6, "moisture_pct": 18},
    "past_crop": "wheat"
  }
  ```

- `POST /api/v1/predict-fertilizer` — Fertilizer calculator
  ```json
  {
    "farm_id": "uuid",
    "soil": {"N": 12, "P": 20, "K": 110, "pH": 5.6, "moisture_pct": 18},
    "predicted_crop": "wheat",
    "area_ha": 2.5
  }
  ```

### Weather
- `GET /api/v1/weather?lat={lat}&lon={lon}` — Ауа райы деректері risk флагтарымен

### Reports
- `POST /api/v1/report` — PDF есеп генерациялау
  ```json
  {
    "farm_id": "uuid",
    "farm_name": "Test Farm",
    "crop": "wheat",
    "confidence": 87.5,
    "fertilizer_recs": [
      {
        "element": "N",
        "current": 12,
        "target": 45,
        "fertilizer": "Ammonium Nitrate",
        "kg_per_ha": 95.7,
        "total_kg": 239.2
      }
    ],
    "soil_data": {...}
  }
  ```
- `GET /api/v1/report/{report_id}` — Get report status/download URL

### Admin
- `POST /api/v1/train` — Trigger model training (protected)
- `GET /api/v1/train/{job_id}` — Training job status

---

## Project Structure

```
agro-dala.ia/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app factory
│   ├── config.py            # Settings (Pydantic)
│   ├── logging_setup.py     # Structured logging
│   └── routes/
│       ├── health.py        # Health checks
│       ├── predictions.py   # Crop/fertilizer endpoints
│       ├── weather.py       # Weather proxy
│       ├── reports.py       # PDF generation
│       └── training.py      # ML training triggers
├── alembic/                 # Database migrations
├── charts/backend/          # Helm chart for K8s
├── tests/                   # Pytest tests
├── Dockerfile               # Multi-stage production image
├── docker-compose.yml       # Local dev stack
├── requirements.txt         # Python dependencies
└── docs/
    └── infra_spec.md        # Full technical specification
```

---

## Database Schema

- **users** — User accounts (email, role)
- **farms** — Farm locations and metadata
- **soil_samples** — N, P, K, pH, moisture measurements
- **weather_logs** — Historical weather data
- **predictions** — Crop recommendations with confidence
- **fertilizer_recs** — Fertilizer application suggestions
- **model_versions** — ML model registry with metrics

---

## Deployment

### Kubernetes (Production)

```bash
# Build and push image
docker build -t ghcr.io/zhasik1/agro-dala-backend:v0.1.0 .
docker push ghcr.io/zhasik1/agro-dala-backend:v0.1.0

# Deploy with Helm
helm upgrade --install backend ./charts/backend \
  --namespace agrodala \
  --create-namespace \
  --set image.tag=v0.1.0 \
  --values ./charts/backend/values-production.yaml
```

### CI/CD

GitHub Actions workflow (`.github/workflows/ci-cd.yml`) handles:
1. Lint & test on PR
2. Docker build/push on merge to `main`
3. Helm deploy to staging
4. Manual promotion to production

---

## Configuration

All configuration via environment variables (see `.env.example`).

**Critical secrets** (production):
- `DATABASE_URL` — PostgreSQL connection string
- `REDIS_URL` — Redis broker URL
- `S3_ACCESS_KEY` / `S3_SECRET_KEY` — Object storage credentials
- `OPENWEATHER_API_KEY` — Weather API key
- `JWT_SECRET` — Auth token signing key (use `openssl rand -base64 32`)

Store secrets in Kubernetes Secrets or managed service (Vault, AWS Secrets Manager).

---

## Monitoring & Observability

- **Metrics:** Prometheus `/metrics` endpoint (request counts, latencies)
- **Logs:** Structured JSON via `structlog` → ELK/Loki
- **Errors:** Sentry integration (configure `SENTRY_DSN`)
- **Tracing:** OpenTelemetry (optional)

**Grafana Dashboards:**
- API request throughput & latency
- Database connection pool & query performance
- ML inference time per model version
- Celery queue length

---

## Security

- TLS termination at Ingress
- JWT authentication for protected endpoints
- Rate limiting (API Gateway / middleware)
- Database credentials in Secrets
- Read-only filesystem for containers
- Non-root user (UID 1000)

---

## Troubleshooting

**Backend won't start:**
```bash
docker-compose logs backend
# Check DATABASE_URL, missing migrations, or dependency issues
```

**Database connection errors:**
```bash
docker-compose ps postgres
docker-compose exec postgres pg_isready -U agrodala
```

**MinIO access issues:**
```bash
# Create bucket manually
docker-compose exec minio mc alias set local http://localhost:9000 minioadmin minioadmin123
docker-compose exec minio mc mb local/agrodala
```

---

## Contributing

1. Fork repository
2. Create feature branch: `git checkout -b feature/my-feature`
3. Run tests: `pytest`
4. Commit changes: `git commit -am 'Add feature'`
5. Push: `git push origin feature/my-feature`
6. Open Pull Request

---

## License

[Specify license or "Proprietary"]

---

## Support

- **Documentation:** `docs/infra_spec.md`
- **Issues:** GitHub Issues
- **Email:** [support email]
