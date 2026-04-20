# PayPulse AI: Project Walkthrough

Welcome to **PayPulse AI** (formerly UPI Insight), a modern, full-stack analytics platform designed to monitor, analyze, and optimize UPI transaction infrastructure. This document provides a complete overview of the system architecture, core features, and how to run the application.

## 🌟 System Overview

PayPulse AI ingests raw transaction logs and transforms them into actionable business intelligence. It answers critical questions such as:
- *Which UPI app is currently the most reliable?*
- *When is it safest to process high-value transactions?*
- *Why are transactions failing (infrastructure vs. bank declines)?*
- *Who are the high-risk users causing disproportionate load?*

The system replaces static data processing with a **Live Interactive Dashboard** featuring animated visualizations, real-time data tracking, and an AI-powered data assistant.

---

## 🏗️ Architecture Stack

The project operates on a decoupled architecture:

### 1. Backend (FastAPI & Python)
- **`api_server.py`**: A high-performance FastAPI server running on port `8000`. It serves all JSON endpoints for the frontend, utilizing cached data to ensure sub-100ms response times.
- **Analytical Modules**: 
  - `reliability.py`: Calculates success/failure rates per app.
  - `peak_analysis.py`: Identifies traffic surges and hourly failure rates.
  - `failure_analysis.py`: Categorizes root causes (e.g., `network_issue`, `bank_decline`).
  - `risk_profiling.py`: Segments users into Low, Medium, and High-risk tiers.
- **Data Caching**: Processed data is stored in `c:\UPI\cache\` (JSON/CSV) to avoid recalculating heavy metrics on every API call.
- **Legacy Admin**: `app.py` runs a Streamlit dashboard that can still be used for backend administration and regenerating mock data.

### 2. Frontend (React + Vite + Tailwind)
Located in `c:\UPI\frontend`:
- **Framework**: React 18 with TypeScript, bundled by Vite for instant hot-module replacement.
- **Styling**: TailwindCSS for modern, responsive, glassmorphism-inspired UI components.
- **Visualizations**: `recharts` for interactive charts and `framer-motion` for smooth layout transitions and micro-animations.
- **State Management**: React Hooks (`useState`, `useEffect`) fetching data via a central `api.ts` service layer.

### 3. AI Insights Engine (`genai_insights.py`)
A robust, three-tier hybrid AI system:
1. **Tier 1 (Instant)**: Fast regex/intent matching for factual data lookups (e.g., "Which app is best?").
2. **Tier 2 (Local LLM)**: Uses **Ollama (`llama3`)** for local, free, rate-limit-proof complex reasoning.
3. **Tier 3 (Cloud LLM)**: Falls back to **Google Gemini API (`gemini-2.0-flash`)** if Ollama is unavailable.

---

## 🚀 Core Features

### 1. Live Activity Dashboard
- **Dynamic Greetings**: Adapts to the current time of day.
- **Live Banner**: When viewing "Today's" data, a pulsing live banner displays users active this hour, total daily users, projected end-of-day totals, and a real-time progress bar of the day.

### 2. Traffic Safety Timeline
- **Hourly Risk Matrix**: Analyzes the safety of transactions hour-by-hour.
- **Animated Playback**: An interactive timeline that plays through the 24-hour cycle, animating reliability scores, active users, and safety ratings dynamically.

### 3. App Intelligence
- **Head-to-Head Comparisons**: Visualizes the market share and success rates of Google Pay, PhonePe, and Paytm.
- **Technical Breakdown**: Identifies exactly *why* apps fail (e.g., Paytm suffering from network issues vs. GPay experiencing bank declines).

### 4. Smart AI Assistant
- A chat interface seamlessly integrated into the dashboard.
- Uses **Markdown Rendering** to display beautiful tables, bullet points, and colored text.
- Automatically injects your live dashboard metrics into the LLM context, ensuring the AI grounds its answers strictly in your actual system data.

---

## 💻 How to Run the Project

You need two terminals open to run both the backend and the frontend.

### Terminal 1: Start the Backend (FastAPI)
```bash
cd c:\UPI
python -m uvicorn api_server:app --port 8000 --reload
```
*(The `--reload` flag ensures the server restarts automatically if you edit Python files).*

### Terminal 2: Start the Frontend (Vite)
```bash
cd c:\UPI\frontend
npm run dev
```

### Accessing the App
1. Open your browser and go to: **`http://localhost:5173`**
2. Click **"Open Dashboard"** to enter the main application.
3. Select different time ranges (Today, 7D, 15D, 30D) to watch the metrics animate and update dynamically.

---

## 🛠️ Future Extensibility
- **Database Integration**: Swap out the CSV generation logic in `app.py` to pull directly from a PostgreSQL or MongoDB database.
- **Authentication**: Add JWT tokens to FastAPI and a login screen in React to secure the dashboard.
- **Webhooks**: Implement real-time WebSocket connections in FastAPI to push transaction updates to the React frontend instantly, rather than relying on interval polling.
