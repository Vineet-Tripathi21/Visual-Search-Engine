# Production Deployment Guide

Guide for deploying the Visual Product Search Engine to production environments.

## 🏢 Deployment Options

### 1. Docker Compose (Recommended for Small-Scale)

**Pros:** Simple, self-contained, works anywhere  
**Cons:** Single machine, limited scaling

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Shutdown
docker-compose down
```

### 2. Kubernetes (Recommended for Enterprise)

**Pros:** Auto-scaling, high availability, load balancing  
**Cons:** More complex setup

```bash
# Build and push images to registry
docker build -t your-registry/visual-search:latest ./backend
docker push your-registry/visual-search:latest

# Deploy to Kubernetes
kubectl apply -f k8s/
kubectl get pods
kubectl logs <pod-name>
```

### 3. Cloud Platforms

#### AWS (Recommended)
- **ECS** - Container orchestration
- **RDS** - PostgreSQL database (managed)
- **ElastiCache** - Redis caching
- **S3** - Model/data storage
- **CloudFront** - CDN for frontend

#### Google Cloud
- **Cloud Run** - Serverless containers
- **Cloud SQL** - PostgreSQL
- **Memorystore** - Redis
- **Cloud Storage** - Models/uploads

#### Azure
- **Container Instances** - Containerized deployment
- **Azure Database** - PostgreSQL
- **Azure Cache** - Redis
- **Blob Storage** - Models/uploads

## 🔧 Environment Configuration

Create production `.env`:

```env
# Database (use managed service)
DATABASE_URL=postgresql://user:pass@rds.amazonaws.com:5432/visual_search

# Security
DEBUG=False
SECRET_KEY=your-secret-key-here

# Performance
WORKERS=8
CLIP_DEVICE=cuda  # Use GPU if available

# Logging
LOG_LEVEL=INFO

# Limits
MAX_UPLOAD_SIZE_MB=50
REQUEST_TIMEOUT=60
```

## 📊 Performance Optimization

### Backend

```python
# Enable query caching
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_product(product_id: int):
    return db.query(Product).get(product_id)
```

### Database

```sql
-- Create indices for faster queries
CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_products_brand ON products(brand);

-- Vacuum and analyze regularly
VACUUM ANALYZE products;
```

### Frontend

```javascript
// Enable code splitting
import { lazy } from 'react'
const SearchResults = lazy(() => import('./pages/SearchResults'))

// Implement lazy loading for images
<img loading="lazy" src={url} />
```

### Caching Strategy

```
User Request
    ↓
Redis Cache (check)
    ↓ (miss)
API Endpoint
    ↓
Redis Cache (store for 1 hour)
    ↓
Return Response
```

## 🔐 Security Checklist

- [ ] HTTPS/TLS enabled
- [ ] CORS properly configured
- [ ] API rate limiting enabled
- [ ] Input validation on all endpoints
- [ ] SQL injection prevention (parameterized queries)
- [ ] CSRF protection
- [ ] XSS protection
- [ ] Secrets in environment variables (not hardcoded)
- [ ] Database backups enabled
- [ ] Regular security patches applied
- [ ] WAF (Web Application Firewall) enabled
- [ ] DDoS protection enabled

## 📈 Scaling Strategy

### Phase 1: Single Server (Current)
- All services on one machine
- Suitable for <100 QPS

### Phase 2: Separate Services
```
Load Balancer
    ↓
┌─────────┬─────────┬──────────┐
│ Backend │ Backend │ Frontend │
│  (x2)   │  (x2)   │  (x1)    │
└─────────┴─────────┴──────────┘
    ↓          ↓
   RDS     ElastiCache
```
- Suitable for 100-1K QPS

### Phase 3: Microservices
```
API Gateway
    ↓
┌──────────────┬──────────────┬──────────────┐
│ Search Svc   │ Product Svc  │ Admin Svc    │
│  (x4)        │  (x2)        │  (x2)        │
└──────────────┴──────────────┴──────────────┘
    ↓              ↓              ↓
  FAISS        PostgreSQL      Redis
  Shards       Replication    Cluster
```
- Suitable for 1K-100K QPS

## 📊 Monitoring & Alerting

### Metrics to Track

```python
# Request latency
from prometheus_client import Histogram

request_duration = Histogram('request_duration_seconds', 'Request latency')

@app.middleware("http")
async def log_metrics(request, call_next):
    with request_duration.time():
        response = await call_next(request)
    return response
```

### Key Alerts

- Response time > 2s
- Error rate > 1%
- Database connection pool exhausted
- GPU memory usage > 90%
- Disk space < 10%
- API rate limit exceeded

### Tools

- **Prometheus** - Metrics collection
- **Grafana** - Visualization
- **ELK Stack** - Log aggregation
- **Datadog** - APM

## 🔄 Continuous Deployment

### GitHub Actions Example

```yaml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run tests
        run: pytest backend/tests/

  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Build and push Docker image
        run: |
          docker build -t ${{ secrets.REGISTRY }}/visual-search:${{ github.sha }} .
          docker push ${{ secrets.REGISTRY }}/visual-search:${{ github.sha }}
      - name: Deploy to Kubernetes
        run: |
          kubectl set image deployment/visual-search \
            visual-search=${{ secrets.REGISTRY }}/visual-search:${{ github.sha }}
```

## 🔍 Troubleshooting

### High Latency
- Check FAISS index size
- Enable GPU acceleration
- Implement caching
- Use CDN for frontend

### Database Performance
- Analyze slow queries
- Add appropriate indices
- Enable query caching
- Consider read replicas

### Memory Issues
- Profile with `memory_profiler`
- Implement batch processing
- Use generators instead of lists

## 📋 Deployment Checklist

Before going live:

- [ ] All tests passing
- [ ] Environment variables configured
- [ ] Database migrations applied
- [ ] FAISS index generated
- [ ] SSL/TLS certificates installed
- [ ] Monitoring configured
- [ ] Backup strategy implemented
- [ ] Load testing completed
- [ ] Security audit passed
- [ ] Documentation updated

## 🆘 Rollback Plan

```bash
# If deployment fails
kubectl rollout undo deployment/visual-search
docker-compose down
docker-compose up -d  # Previous version from git history
```

---

For questions or issues, please open an issue on GitHub.
