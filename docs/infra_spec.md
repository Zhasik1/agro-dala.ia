# Agro Dala.IA — Инфрақұрылымдық және Операциялық Құжаттама

## 1) IT-ге арналған қысқа PROMPT / тапсырма

```
Тақырыбы: Agro Dala.IA — инфрақұрылымдық және операциялық талаптар

Сәлем — бізге Agro Dala.IA мобильдік қосымшасы (Flutter) + FastAPI backend + ML (XGBoost/ONNX) өндірісте орналастыру, қауіпсіздік, мониторинг, CI/CD және қолдау үшін IT/Infra командасының көмегі қажет. Талаптар қысқаша:

1. Контейнер негізінде орналастыру (Docker). Продукт K8s-та немесе managed сервисте (Cloud Run / ECS) жүруі тиіс.
2. PostgreSQL дерекқоры (репликация + резервтік көшірме), S3-компатибльді объектілік сақтау модельдер мен PDF есептерге.
3. TLS, OAuth2/JWT авторизация, API Gateway (NGINX/Ingress), WAF.
4. CI/CD: GitHub Actions → staging → production; автоматты миграциялар (Alembic).
5. Мониторинг: Prometheus + Grafana; логтар ELK немесе Loki+Grafana; Sentry — қателерге.
6. ML inference: модельдер ONNX немесе BentoML/TorchServe арқылы қызмет етіп, latency < 300ms (бастапқы мақсат).
7. Алғашқы ресурстық талап (test/prod): backend pod — 1–2 vCPU, 2–4 GB RAM; модель тренирлеу үшін GPU ноды қажет болса бөлек pipeline.
8. Апталық резерв, тәулік бойы алерттер, 24/7 бақылау опциясы — келісім бойынша.

Толық спецификация, API, DB схемасы және деплой нұсқаулығын қосымша тіркедім. Осы талаптарды қарап, орналастыру жоспарын (timebox + жауапты тұлғалар) жіберіңіз. Спасибо.
```

---

## 2) Толық техникалық сипаттама — IT/Infra деңгейінде

### A. Экзекутив-шолуы (one-liner)

**Agro Dala.IA** — Flutter фронтенді арқылы фермерлерден жинайтын топырақ/учаске деректерін FastAPI арқылы өңдеп, ML модельдер (crop recommendation, fertilizer calc) арқылы нақты ұсыныстар беретін жүйе. Қосымша PDF есептер мен тарих сақтайды.

---

### B. Жүйе архитектурасының қысқаша картасы

```
[Flutter Mobile App] <-HTTPS-> [API Gateway / Ingress] -> [FastAPI (uvicorn/gunicorn)] -> [ML Inference Service (BentoML/ONNX Runtime)] 
                                                                 \-> [PostgreSQL DB] 
                                                                 \-> [Object Storage (S3)] 
                                                                 \-> [OpenWeather API (external)]
                                                                 \-> [Workers (Celery/RQ) for async tasks]
Monitoring: Prometheus + Grafana
Logging: ELK / Loki
Error Tracking: Sentry
CI/CD: GitHub Actions -> Docker Registry -> K8s
```

---

### C. Компоненттер мен міндеттері

#### 1) Frontend

- **Технология**: Flutter (Dart)
- **Міндеті**: Пайдаланушыдан сенімді түрде деректер жинау (N,P,K,pH,ылғал,координаттар), offline режимі, формаларды валидациялау, нәтижені көрсету, PDF экспортты триггерлеу.
- **API**: HTTPS POST/GET JSON арқылы FastAPI-ге сұраныс жібереді.
- **Қауіпсіздік**: TLS, OAuth2/JWT токенді Keychain/Keystore ішінде сақтау.

#### 2) Backend (API)

- **Технология**: Python 3.10+, FastAPI, Uvicorn, Gunicorn (process manager)
- **Міндеті**:
  - REST/JSON API: `/api/v1/predict-crop`, `/api/v1/predict-fertilizer`, `/api/v1/report`, `/api/v1/train`, `/api/v1/health`.
  - Аутентификация/авторизация.
  - ML inference шақыру (локал немесе модель-серверге).
  - Асинхронды тапсырмалар (Celery/Redis немесе RQ).
  - PDF генерация (WeasyPrint / wkhtmltopdf) — нәтижені S3-ке сақтау.
- **Performance**: uvicorn workers = CPU cores, keep-alive ON; gzip, brotli compression.

#### 3) ML Inference / Training

- **Inference**: BentoML / TorchServe / FastAPI + ONNX Runtime. Модельдер ONNX форматта (XGBoost → ONNX) экспортталады — жылдам және портативті.
- **Training**:
  - Scheduled pipeline (GitHub Actions / Airflow).
  - Data cleaning → feature engineering → cross-validation → model selection → versioning (MLflow) → export ONNX → push to registry (S3).
  - Метрика: AUC/accuracy/F1/MAE (тапсырмаға сәйкес).

#### 4) Дерекқор

- **БД**: PostgreSQL 12+ (қажет болса TimescaleDB extension).
- **Schema**: users, farms, soil_samples, predictions, fertilizer_recs, weather_logs, model_versions.
- **Репликация**: Streaming, read replica.
- **Backups**: daily pg_dump + weekly base backup (physical) → S3.

#### 5) Object Storage

- S3-compatible (MinIO/AWS S3) — модельдер, PDF, артефактар.

#### 6) Messaging / Async

- Redis (broker) + Celery — ауыр тапсырмалар, планировкалар.

#### 7) Observability

- **Metrics**: Prometheus (`/metrics`), Grafana dashboards.
- **Tracing**: OpenTelemetry.
- **Logging**: Structured JSON → Fluentd → Elasticsearch немесе Loki.
- **Errors**: Sentry.

#### 8) Security

- HTTPS (Let's Encrypt немесе managed TLS).
- OAuth2 (Authorization Code) немесе қысқа өмірлі JWT.
- WAF + rate limiting (NGINX/API Gateway).
- Secrets Manager (Vault / AWS Secrets Manager).
- Storage encryption, private subnets, firewall rules.

---

### D. API спецификациясы (негізгі endpoint-тар)

#### 1) `POST /api/v1/predict-crop`

**Request**:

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

**Response**:

```json
{
  "crop": "wheat",
  "confidence_pct": 87.4,
  "alternative": [
    {"crop": "barley", "confidence": 9.1},
    {"crop": "canola", "confidence": 3.5}
  ],
  "feature_importances": {"N": 0.32, "P": 0.11, "K": 0.09, "pH": 0.28, "moisture": 0.2}
}
```

#### 2) `POST /api/v1/predict-fertilizer`

Request — soil + crop context.

**Response**:

```json
{
  "recommendations": [
    {"element": "N", "current": 12, "target": 45, "fertilizer": "Ammonium Nitrate", "kg_per_ha": 99},
    {"element": "P", "current": 20, "target": 40, "fertilizer": "Superphosphate", "kg_per_ha": 90}
  ],
  "notes": "Apply N in two splits: preplant and tillering"
}
```

#### 3) `GET /api/v1/weather?lat=..&lon=..`

OpenWeather (немесе локал) сұранысын проксирлейді, өңделген риск флагтарын қайтарады.

#### 4) `POST /api/v1/report`

PDF генерациясын триггерлейді; нәтижесінде S3-ке жүктелген файлға қолтаңбаланған URL қайтарады.

#### 5) `POST /api/v1/train`

Админ endpoint, protected. Модель тренингін (async) іске қосады, job id қайтарады.

#### 6) `GET /api/v1/health`

Қызметтің жағдайы мен readiness status.

---

### E. Дерекқор схемасы (негізгі кестелер)

- `users` — id, email, hashed_password, role, created_at
- `farms` — id, user_id, name, location_geo, area_ha, created_at
- `soil_samples` — id, farm_id, sample_date, N, P, K, pH, moisture, notes
- `weather_logs` — id, farm_id, timestamp, temp, humidity, rainfall
- `predictions` — id, farm_id, sample_id, model_version, predicted_crop, confidence, created_at
- `fertilizer_recs` — id, prediction_id, element, fertilizer_type, kg_per_ha, notes
- `model_versions` — id, name, metrics_json, artifact_path, created_at

---

### F. Deployment & Infra Нұсқаулары

#### 1) Local / Dev

- Dockerfile (backend), docker-compose (Postgres, Redis, MinIO).
- Командалар:

```bash
docker-compose up --build
# FastAPI http://localhost:8000
```

#### 2) Production

- Kubernetes (GKE/EKS/AKS) немесе cloud run alternatives.
- Компоненттер:
  - `Deployment` backend (FastAPI) + HPA (CPU target 60%)
  - `Deployment` model-server (BentoML)
  - `StatefulSet` postgres (немесе managed RDS)
  - `Deployment` redis
  - `Ingress` (NGINX) with TLS
  - `CronJob` backups
  - `Service` (ClusterIP)
- GPU node pool (training) бөлек.

#### 3) Dockerfile (мысал)

```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

#### 4) Liveness/Readiness

- Liveness: `/api/v1/health/live`
- Readiness: `/api/v1/health/ready`

---

### G. CI/CD (GitHub Actions)

1. `checkout`
2. `setup-python`
3. `pytest`
4. `docker build`
5. `docker push`
6. `helm upgrade --install` (staging)
7. `notify slack`

---

### H. ML Pipeline

1. Data ingestion: soil_samples + weather.
2. Preprocess: impute, feature engineering (GDD, rainfall).
3. Train: k-fold, hyperparameter tuning (Optuna).
4. Evaluate: AUC/MAE + calibration.
5. Version: MLflow.
6. Export: ONNX/BentoML artifact.
7. Serve: ONNX runtime or BentoML service.
8. Retrain schedule: weekly/monthly.

---

### I. Observability (Метрика және Алерт)

- API latency p95 < 500ms (alert if >1s for 5min).
- Error rate > 1% → alert.
- CPU > 80% 5 мин.
- Disk > 80%.
- DB replication lag > 5s.
- Sentry жаңа issue → #oncall.

**Grafana dashboards**:
- Request throughput/latency/errors.
- ML model: сұраныстар per `model_version`, inference time.
- DB metrics, WAL usage.
- Redis metrics, Celery queues.

---

### J. Security & Compliance

- TLS everywhere.
- JWT short expiry / OAuth2 refresh.
- RBAC: admin, agronomist, farmer.
- Rate limiting per user/IP.
- PII логтамау.
- Vuln scan (Snyk/Trivy).
- Prod-қа шығар алдында pentest.

---

### K. Backup & Disaster Recovery

- Daily logical dump → S3 (encrypted).
- Weekly base backup + WAL shipping.
- Model artifacts versioned immutable.
- RTO 1 сағ; RPO 4 сағ.
- Quarterly restore drill.

---

### L. Operational Runbook

1. Alert → Oncall.
2. Триаж: logs, metrics, DB health.
3. Backend pod crash → `kubectl describe`, restart.
4. DB issue → failover, `pg_restore` if needed.
5. Model drift → switch to previous `model_version` (canary).
6. Postmortem (root cause, mitigation).

---

### M. Access Control & Onboarding

- GitHub repo access by team.
- Env vars / secrets in Vault.
- OpenWeather API keys in secrets manager.
- Onboarding doc: docker-compose, tests, lint.

---

### N. Resource Sizing (Initial Prod)

- Backend: 2 replicas, 2 vCPU / 4 GB RAM.
- Model server: 1 replica 4 vCPU / 8 GB RAM.
- DB: db.m4.large + replica, 100 GB SSD.
- Redis: 1 vCPU / 2 GB RAM.
- Object storage: S3.
- Adjust after monitoring.

---

### O. Environment Variables (мысал)

```
DATABASE_URL=postgresql://user:pass@db:5432/agrodala
REDIS_URL=redis://redis:6379/0
S3_ENDPOINT=https://s3.amazonaws.com
S3_BUCKET=agrodala
OPENWEATHER_API_KEY=xxxx
JWT_SECRET=xxxx
MODEL_REGISTRY_BUCKET=s3://agrodala-models
ENV=production
```

---

### P. Operational Commands (dev)

```bash
# build & run
docker-compose build
docker-compose up -d

# migrations
alembic upgrade head

# tests
pytest

# docker push
docker build -t registry/agrodala/backend:1.0.0 .
docker push registry/agrodala/backend:1.0.0
```

---

### Q. Deliverables for IT Acceptance (checklist)

- [ ] Docker images in registry
- [ ] K8s manifests / Helm chart
- [ ] TLS on ingress
- [ ] DB backups configured + tested restore
- [ ] Logging & monitoring (Prometheus + Grafana + ELK)
- [ ] Sentry configured
- [ ] Secrets in Vault / Secrets Manager
- [ ] CI/CD pipeline established
- [ ] Load test report (≥100 rps)
- [ ] Security scan done
- [ ] Runbook & oncall rotation documented

---

### R. Қосымша ұсыныстар

- Inference latency optimization: quantization, ONNX Runtime thread pinning.
- Weather response caching (10–30 мин).
- CDN for static/PDF delivery.
- Canary deploy for model updates.

---

## 3) Қорытынды және келесі қадамдар

1. Құжатты IT командасына жібер: қысқаша PROMPT + толық сипаттама.
2. IT жауап: орналастыру жоспары (K8s/Cloud Run), жауапты тұлғалар, ресурстық лимиттер, таймлайн.
3. Дайынбыз: қажет болса Helm chart, Dockerfile, GitHub Actions workflow, FastAPI + ML код үлгілерін әзірлеуге көмектесеміз.
4. Арнайы формат (PDF/Word) керек болса — қосымша дайындауға болады.
