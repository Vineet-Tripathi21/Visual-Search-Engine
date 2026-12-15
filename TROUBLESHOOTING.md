# Troubleshooting Guide

Common issues and solutions for the Visual Product Search Engine.

## 🐍 Python & Backend Issues

### 1. PyTorch Import Error

**Error:**
```
ImportError: DLL load failed while importing _multiarray_umath
```

**Solution (Windows):**
```powershell
# Set environment variable before running
$env:KMP_DUPLICATE_LIB_OK = 'TRUE'
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**For macOS/Linux:**
```bash
export MKL_THREADING_LAYER=GNU
uvicorn app.main:app --reload
```

---

### 2. Python Version Incompatibility

**Error:**
```
ERROR: Could not find a version that satisfies the requirement pytorch (...)
No matching distribution found for pytorch
```

**Solution:**
```bash
python --version  # Check your Python version

# If Python 3.14.0 or higher, downgrade to 3.11.1
# Download from https://www.python.org/downloads/
# Remove old version from PATH (Windows):
# System > Environment Variables > PATH > Remove Python 3.14 entry
```

---

### 3. Requirements Installation Fails

**Error:**
```
pip install failed with exit code 1
```

**Solution:**
```bash
# Update pip
python -m pip install --upgrade pip

# Clear pip cache
pip cache purge

# Install with verbose output
pip install -r requirements.txt -v

# Try with minimal dependencies first
pip install fastapi uvicorn sqlalchemy
```

---

### 4. Module Not Found Error

**Error:**
```
ModuleNotFoundError: No module named 'clip'
```

**Solution:**
```bash
# Ensure you're in virtual environment
source venv/bin/activate  # macOS/Linux
.\venv\Scripts\activate   # Windows

# Reinstall dependencies
pip install -r requirements.txt

# Verify installation
python -c "import clip; print(clip.__version__)"
```

---

## 🗄️ Database Issues

### 1. PostgreSQL Connection Error

**Error:**
```
psycopg2.OperationalError: could not connect to server: Connection refused
```

**Solution:**
```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql  # Linux
brew services list                # macOS
Services app                      # Windows

# Start PostgreSQL if stopped
sudo systemctl start postgresql   # Linux
brew services start postgresql   # macOS

# Verify connection
psql -h localhost -U postgres -c "SELECT 1"
```

---

### 2. Database "visual_search" Not Found

**Error:**
```
FATAL: database "visual_search" does not exist
```

**Solution:**
```bash
# Connect as admin
psql -h localhost -U postgres

# Create database
CREATE DATABASE visual_search;

# Verify
\l  # List all databases
\q  # Exit
```

---

### 3. Wrong Credentials

**Error:**
```
FATAL: role "postgres" does not exist
or
FATAL: Ident authentication failed for user "postgres"
```

**Solution:**
```bash
# Check your .env file DATABASE_URL
cat backend/.env | grep DATABASE_URL

# Test connection with correct credentials
psql -h localhost -U postgres -d visual_search

# If password wrong, reset it (as superuser):
psql -U postgres -d postgres
ALTER USER postgres WITH PASSWORD 'your_new_password';
\q
```

---

### 4. Seed Data Fails

**Error:**
```
(psycopg2.errors.UniqueViolation) duplicate key value violates unique constraint
```

**Solution:**
```bash
# Drop and recreate tables
psql -h localhost -U postgres -d visual_search -c \
  "DROP TABLE IF EXISTS products CASCADE; DROP TABLE IF EXISTS search_histories CASCADE;"

# Reseed
cd backend
python -m scripts.seed_database
```

---

## 🤖 CLIP & Embeddings Issues

### 1. CLIP Model Download Hangs

**Error:**
```
Downloading (…)blems/pytorch_model.bin: 100%|██████| 338M/338M [stuck...]
```

**Solution:**
```bash
# Kill the process (Ctrl+C)
# Check internet connection
ping huggingface.co

# Manual download (set environment)
export HF_HOME=~/.cache/huggingface
export TRANSFORMERS_CACHE=~/.cache/huggingface

# Retry installation
python -m scripts.generate_embeddings
```

---

### 2. Out of Memory (OOM) Error

**Error:**
```
RuntimeError: CUDA out of memory. Tried to allocate X MB on GPU
or
MemoryError: Unable to allocate X GB for embeddings
```

**Solution:**
```bash
# Use CPU instead of GPU
# Edit backend/.env
CLIP_DEVICE=cpu

# Or process in smaller batches
python -c "
from app.services.clip_service import CLIPService
clip = CLIPService(device='cpu', batch_size=8)  # Reduce batch_size
"
```

---

### 3. Embeddings Generation Fails Partially

**Error:**
```
Processed: 133/150 products ✓
Failed: 17 products ✗
```

**This is expected!** Broken image URLs cause failures.

**Solution:**
```bash
# Check which images failed
# Look for 404 or timeout errors in logs

# Either:
# 1. Fix image URLs in catalog.json
# 2. Or skip those products

# Re-run generation: it only embeds products missing from the index,
# so it retries the failed ones and skips everything already indexed
python -m scripts.generate_embeddings
```

---

## 🌐 Frontend Issues

### 1. Frontend Won't Load

**Error:**
```
[ERROR] ENOENT: no such file or directory, open '/frontend/node_modules'
or
Cannot find module 'react'
```

**Solution:**
```bash
cd frontend

# Clear and reinstall
rm -rf node_modules package-lock.json
npm install

# Verify installation
npm list react
```

---

### 2. API Connection Error

**Error:**
```
Failed to fetch from /api/search/text
CORS error: Access to XMLHttpRequest has been blocked
```

**Solution:**
```bash
# Check backend is running
curl http://localhost:8000/api/health

# Check CORS_ORIGINS in backend/.env
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# Restart backend after changing .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

### 3. Vite HMR Issues

**Error:**
```
[HMR] Failed to connect to WebSocket
or
WebSocket connection to 'ws://localhost:5173/...' failed
```

**Solution:**
```bash
# Kill and restart Vite
npm run dev

# If still broken, check firewall
# Windows Firewall may block WebSocket

# Or rebuild from scratch
rm -rf node_modules dist
npm install
npm run dev
```

---

### 4. Image Upload Fails

**Error:**
```
413 Payload Too Large
```

**Solution:**
```bash
# Check MAX_UPLOAD_SIZE_MB in .env (default 10MB)
MAX_UPLOAD_SIZE_MB=50

# Restart backend
# Note: Vite frontend has a default ~5MB limit, adjust if needed
```

---

## 🔍 Search Issues

### 1. Search Timeout (60+ seconds)

**Error:**
```
504 Gateway Timeout
Request failed with status code 504
```

**Reason:** CLIP encoding takes 20-30 seconds first run  
**Solution:**
```bash
# Increase axios timeout in frontend/.env or frontend/src/api/client.js
# Default changed to 300000ms (5 minutes) for CLIP warmup

# Or use GPU acceleration in backend/.env
CLIP_DEVICE=cuda
```

---

### 2. No Results Returned

**Error:**
```
Response: {
  "status": "success",
  "results": [],
  "count": 0
}
```

**Solution:**
```bash
# Check FAISS index exists
ls backend/data/faiss_index/

# Regenerate if missing
cd backend
python -m scripts.generate_embeddings

# Verify products in database
psql -h localhost -U postgres -d visual_search -c "SELECT COUNT(*) FROM products;"
```

---

### 3. Low Similarity Scores

**Issue:**
```
All similarity scores < 0.5
```

**Solution:**
```bash
# This is normal if query poorly matches catalog
# Try different queries:
- "red leather shoes"
- "formal oxford shoes"
- "men's dress shoes"

# Check image quality
# Blurry/low-res images get low scores
```

---

## 🔧 System Configuration

### 1. Port Already in Use

**Error:**
```
OSError: [Errno 98] Address already in use
```

**Solution:**
```bash
# Find what's using port 8000 (backend)
lsof -i :8000      # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Kill the process
kill -9 <PID>      # macOS/Linux
taskkill /PID <PID> /F  # Windows

# Or use different port
uvicorn app.main:app --port 8001
```

---

### 2. Environment Variables Not Loading

**Error:**
```
KeyError: 'DATABASE_URL'
```

**Solution:**
```bash
# Check .env file exists in backend/
ls backend/.env

# Reload environment
source backend/.env  # macOS/Linux
$env:DATABASE_URL = "postgresql://..."  # Windows PowerShell

# Or ensure it's in correct directory
cd backend
python app/main.py
```

---

## 📝 Getting Help

1. **Check logs first:**
   ```bash
   tail -f backend.log
   npm run dev 2>&1 | tee frontend.log
   ```

2. **Enable debug mode:**
   ```env
   DEBUG=True
   LOG_LEVEL=DEBUG
   ```

3. **Test individual components:**
   ```bash
   # Test backend API
   curl http://localhost:8000/api/health
   
   # Test database
   python -m scripts.test_database
   
   # Test embeddings
   python -m scripts.test_embeddings
   ```

4. **Open an issue:**
   - Include error message
   - Your environment (OS, Python version, etc.)
   - Steps to reproduce
   - Relevant logs

---

## 🔗 Useful Resources

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [PyTorch Troubleshooting](https://pytorch.org/get-started/locally/)
- [CLIP GitHub Issues](https://github.com/openai/CLIP/issues)
- [Vite Documentation](https://vitejs.dev/)

---

**Still stuck?** Open an issue on GitHub with detailed logs and environment info!
