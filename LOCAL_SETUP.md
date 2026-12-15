# 🚀 Local Setup Guide for Windows

This guide will help you run the Visual Search project locally with PostgreSQL on your Windows machine without Docker.

## ✅ System Requirements Check

Your system has:
- ✅ Python 3.14.0 (required: 3.11+)
- ✅ Node.js v24.11.1 (required: 18+)
- ✅ Windows OS

## 📋 Step 1: Install PostgreSQL

### Option A: PostgreSQL Installer (Recommended)
1. Download from: https://www.postgresql.org/download/windows/
2. Run the installer and follow these settings:
   - **Port:** 5432 (default)
   - **Username:** postgres
   - **Password:** your_secure_password (remember this!)
   - **Install pgAdmin:** Yes (helpful for management)
3. Verify installation in PowerShell:
   ```powershell
   psql --version
   ```

### Option B: PostgreSQL via Chocolatey (if installed)
```powershell
choco install postgresql
```

### Option C: Windows Subsystem for Linux (WSL)
```bash
wsl
sudo apt-get install postgresql postgresql-contrib
sudo service postgresql start
```

---

## 📦 Step 2: Create PostgreSQL Database

Open PowerShell or Command Prompt:

```powershell
psql -U postgres -c "CREATE DATABASE visual_search;"
```

When prompted, enter your PostgreSQL password.

Verify the database was created:
```powershell
psql -U postgres -c "\l"
```

You should see `visual_search` in the list.

---

## 🐍 Step 3: Set Up Backend (Python)

### 3.1 Navigate to Backend
```powershell
cd "c:\Users\Vineet\Desktop\Amazon Project\backend"
```

### 3.2 Create Virtual Environment
```powershell
python -m venv venv
```

### 3.3 Activate Virtual Environment
```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1

# If you get execution policy error, run:
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

You should see `(venv)` prefix in your terminal.

### 3.4 Create `.env` File
In the `backend/` folder, create a `.env` file with:

```env
# Database
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/visual_search

# CLIP Model
CLIP_MODEL=openai/clip-vit-base-patch32

# Paths
FAISS_INDEX_PATH=data/faiss_index/catalog.index
UPLOAD_DIR=uploads

# CORS (for local development)
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# Debug
DEBUG=False
```

**⚠️ Replace `YOUR_PASSWORD` with your PostgreSQL password!**

### 3.5 Install Dependencies
```powershell
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

⏳ **Note:** This will take 5-15 minutes (PyTorch download is ~1.5GB)

### 3.6 Initialize Database
```powershell
python -m scripts.seed_database
```

### 3.7 Run Backend
```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

✅ Backend running at: `http://localhost:8000`

---

## 🎨 Step 4: Set Up Frontend (Node.js)

### 4.1 In a New PowerShell Terminal, Navigate to Frontend
```powershell
cd "c:\Users\Vineet\Desktop\Amazon Project\frontend"
```

### 4.2 Install Dependencies
```powershell
npm install
```

### 4.3 Run Development Server
```powershell
npm run dev
```

✅ Frontend running at: `http://localhost:5173`

---

## 🧪 Step 5: Verify Everything Works

### Test Backend API
Open your browser and visit:
- http://localhost:8000/docs (Swagger UI)
- http://localhost:8000/health (if implemented)

### Test Frontend
Open your browser and visit:
- http://localhost:5173

---

## 🛠️ Common Issues & Solutions

### Issue: `psycopg2` fails to install
**Solution:**
```powershell
pip install psycopg2-binary  # Pre-compiled binary, no C++ build needed
```

### Issue: PyTorch installation fails
**Solution:** Install with CPU-only (already in requirements):
```powershell
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

### Issue: Port 8000 or 5173 already in use
**Solution:** Change the port:
```powershell
# Backend on different port
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001

# Frontend on different port (update vite.config.js)
npm run dev -- --port 3001
```

### Issue: PostgreSQL connection fails
**Solution:** Verify PostgreSQL is running:
```powershell
pg_isready -h localhost -p 5432 -U postgres
```

If not running, start PostgreSQL (Windows Service):
```powershell
# Check status
Get-Service postgresql-x64-15  # (version may differ)

# Start service (if stopped)
Start-Service postgresql-x64-15
```

### Issue: "ModuleNotFoundError: No module named 'torch'"
**Solution:** Ensure virtual environment is activated (see step 3.3)

---

## 📁 Project Structure Quick Reference

```
backend/
├── app/
│   ├── main.py          # FastAPI app entry
│   ├── config.py        # Configuration (read from .env)
│   ├── database.py      # SQLAlchemy setup
│   ├── models.py        # Database models
│   ├── routers/         # API endpoints
│   └── services/        # CLIP, FAISS, Search logic
├── scripts/
│   ├── seed_database.py         # Load products from JSON
│   ├── import_kaggle_dataset.py # Balanced catalog from the Kaggle dataset
│   ├── generate_embeddings.py   # Embed products missing from the index (--rebuild for all)
│   └── export_streamlit_data.py # Data for the Streamlit demo
├── data/
│   ├── catalog.json     # Product data
│   └── faiss_index/     # Vector search index
└── requirements.txt     # Python dependencies

frontend/
├── src/
│   ├── App.jsx          # Main component
│   ├── api/client.js    # API calls to backend
│   ├── components/      # React components
│   └── pages/           # Page components
├── package.json         # Node dependencies
└── vite.config.js       # Vite bundler config
```

---

## 🚀 Quick Start (After First Setup)

Once everything is installed, to start development:

### Terminal 1 - Backend
```powershell
cd "c:\Users\Vineet\Desktop\Amazon Project\backend"
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Terminal 2 - Frontend
```powershell
cd "c:\Users\Vineet\Desktop\Amazon Project\frontend"
npm run dev
```

Open `http://localhost:5173` in your browser and start testing!

---

## 📊 Dependency Versions (Updated for Latest Compatibility)

| Package | Version | Python 3.14 Compatible |
|---------|---------|------------------------|
| FastAPI | 0.115.0+ | ✅ Yes |
| Uvicorn | 0.32.0+ | ✅ Yes |
| SQLAlchemy | 2.1.0+ | ✅ Yes |
| Pydantic Settings | 2.5.0+ | ✅ Yes |
| PyTorch | 2.5.0+ | ✅ Yes |
| Transformers | 4.45.0+ | ✅ Yes |
| Pillow | 11.0.0+ | ✅ Yes |
| FAISS (CPU) | 1.8.0+ | ✅ Yes |
| psycopg2-binary | 2.9.0+ | ✅ Yes |
| React | 18.3.1+ | ✅ Yes |
| Vite | 5.3.1+ | ✅ Yes |

---

## 🆘 Need Help?

If you encounter issues:
1. Check the error message carefully
2. Try the "Common Issues" section above
3. Verify environment variables in `.env` are correct
4. Ensure PostgreSQL is running: `pg_isready -h localhost`
5. Check that ports 8000 and 5173 are available

Happy coding! 🎉
