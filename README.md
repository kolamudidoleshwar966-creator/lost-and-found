# The Lost & Found Detective

> **"Lost something? Let AI find it."**

An AI-powered campus Lost & Found platform built with **React + Vite + Tailwind CSS**, **FastAPI + SQLAlchemy + SQLite**, **OpenCV + CLIP**, **SentenceTransformers**, and a **LangGraph Multi-Agent Orchestrator**.

---

## Architecture & Multi-Agent System

1. **Image Recognition Agent** (`backend/app/agents/image_agent.py`)
   - Preprocesses uploaded photos via OpenCV (`cv2`), extracting HSV color palettes, edge density, and ORB keypoints.
   - Generates visual embeddings with **CLIP (`openai/clip-vit-base-patch32`)** and computes calibrated cosine similarity.
   - Includes a clearly labelled **Fallback: OpenCV HSV + Spatial Edge Descriptor** when CLIP weights are unavailable or offline.

2. **NLP Description Matching Agent** (`backend/app/agents/nlp_agent.py`)
   - Extracts brands, colors, materials/attributes, and salient keywords.
   - Computes semantic text embeddings using **SentenceTransformers (`sentence-transformers/all-MiniLM-L6-v2`)**.
   - Includes a clearly labelled **Fallback: TF-IDF + Brand/Color/Category NLP Engine**.

3. **Location Matching Agent** (`backend/app/agents/location_agent.py`)
   - Uses admin-configured campus buildings, adjacency graphs (`nearby_locations`), campus zones, and Haversine GPS distance decay.

4. **Time Matching Agent** (`backend/app/agents/time_agent.py`)
   - Evaluates temporal proximity and physical causality between reported lost and found timestamps.

5. **Ownership Verification Agent** (`backend/app/agents/verification_agent.py`)
   - Generates private verification questions without exposing confidential found-item details.
   - Scores claimant answers against confidential records and routes every claim to Administrator review (AI similarity is never treated as proof of ownership).

6. **Notification Agent** (`backend/app/agents/notification_agent.py`)
   - Issues persistent in-app alerts with timestamps and read/unread status for potential matches, verification requests, approvals, handovers, and status changes.

7. **Central Multi-Agent Orchestrator** (`backend/app/agents/orchestrator.py`)
   - Uses a **LangGraph `StateGraph`** pipeline to run the agents, apply configurable weighted scoring (default: Image 40%, Description 30%, Location 15%, Time 15%), rank candidate pairs, save `AIMatch` results, and trigger verification + notifications.

---

## Project Structure

```text
lost-and-found-detective/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── database/
│   │   ├── models/
│   │   ├── routes/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   └── uploads/
├── requirements.txt
└── README.md
```

---

## Demo Accounts (Seeded Automatically on Startup)

| Role | Name | Email | Password |
| :--- | :--- | :--- | :--- |
| **Student** | Alex Rivera | `student@campus.edu` | `Student@123` |
| **Student** | Maya Lin | `maya@campus.edu` | `Student@123` |
| **Staff** | Marcus Brooks | `staff@campus.edu` | `Staff@123` |
| **Admin** | Dr. Elena Vance | `admin@campus.edu` | `Admin@123` |

---

## Setup & Execution Instructions

### 1. Backend Setup

```bash
cd lost-and-found-detective/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r ../requirements.txt
```

#### Downloading External AI Models (Optional / Recommended)
By default, the backend uses locally cached HuggingFace models from `backend/.model_cache` (or automatically falls back to clearly labelled OpenCV + TF-IDF engines if offline). To pre-download `openai/clip-vit-base-patch32` and `sentence-transformers/all-MiniLM-L6-v2` into `backend/.model_cache`:

```bash
HF_HOME=./.model_cache .venv/bin/python -c "
from sentence_transformers import SentenceTransformer
from transformers import CLIPModel, CLIPProcessor
SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
CLIPModel.from_pretrained('openai/clip-vit-base-patch32')
"
```

#### Start Backend API Server

```bash
cd lost-and-found-detective/backend
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API docs are available at `http://localhost:8000/docs`.

### 2. Frontend Setup

```bash
cd lost-and-found-detective/frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

### 3. Run Automated Tests

```bash
cd lost-and-found-detective/backend
.venv/bin/pytest -v
```
# lost-and-found
