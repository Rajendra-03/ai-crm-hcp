# AI-First CRM – HCP Log Interaction Module

An AI-powered Customer Relationship Management system for pharmaceutical field representatives to log, analyze, and manage Healthcare Professional (HCP) interactions using LangGraph and Groq LLM.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Redux Toolkit |
| Backend | Python 3.11 + FastAPI |
| AI Agent Framework | LangGraph |
| LLM | Groq – `llama-3.3-70b-versatile` |
| Database | SQLite (hcp_crm.db) |
| Font | Google Fonts – DM Sans |

---

## Features

- **Structured Form** — Log HCP interactions with fields for type, date, time, attendees, topics, sentiment, materials, samples, and outcomes
- **AI Chat Auto-Fill** — Describe your meeting in natural language and the AI fills the form automatically
- **AI Field Editing** — Say "change name to Dr. John and sentiment to negative" to update only specific fields
- **Preview Before Save** — Review all details before confirming the log
- **5 LangGraph Agent Tools** — Full AI-powered backend
- **Interaction History** — Search, edit, and delete past logs
- **AI Summaries** — Auto-generated summaries for every interaction

---

## LangGraph AI Agent & Tools

The LangGraph agent (`backend/agent.py`) orchestrates 5 tools:

### 1. `log_interaction` *(Mandatory)*
Captures interaction data and uses the LLM (`llama-3.3-70b-versatile` via Groq) to generate a concise AI summary before saving to the database. Automatically fills date and time if not provided.

### 2. `edit_interaction` *(Mandatory)*
Allows the AI agent to modify specific fields of an already-logged interaction by ID. Supports updating: `hcp_name`, `interaction_type`, `topics_discussed`, `outcomes`, `sentiment`, `follow_up_actions`, `materials_shared`, `samples_distributed`, `date`, `time`.

### 3. `analyze_sentiment`
Uses the LLM to infer HCP sentiment (Positive / Neutral / Negative) from free-text notes about the interaction, with a brief rationale.

### 4. `suggest_followups`
Generates 3 AI-powered, context-aware follow-up action recommendations for the field rep based on HCP name, topics discussed, and outcomes.

### 5. `search_hcp_history`
Retrieves past interaction records for a specific HCP from the database, returning the most recent entries so reps can reference historical context.

---

## AI Chat Commands

| Say this | What happens |
|----------|-------------|
| `Met with Dr. Smith, discussed Product X, sentiment positive, shared brochures` | Auto-fills entire form |
| `change name to Dr. John` | Updates HCP Name only |
| `update date to 2026-05-10` | Updates Date only |
| `change time to 14:30` | Updates Time only |
| `set topics to Product Y launch` | Updates Topics only |
| `change sentiment to negative` | Updates Sentiment only |
| `update outcomes to agreed to prescribe` | Updates Outcomes only |
| `set follow-up to call next week` | Updates Follow-up Actions only |
| `change materials to clinical study` | Updates Materials Shared only |
| `update samples to Product X 20mg` | Updates Samples only |
| `change type to Phone Call` | Updates Interaction Type only |
| `Search interactions for Dr. Patel` | Shows past interactions |
| `Analyze sentiment: HCP was very receptive` | Analyzes sentiment |

---

## Project Structure

```
ai-crm-hcp/
├── backend/
│   ├── main.py          # FastAPI routes (CRUD + /agent/chat)
│   ├── agent.py         # LangGraph agent + 5 tools
│   ├── requirements.txt
│   └── .env             # GROQ_API_KEY goes here (not committed)
└── frontend/
    ├── public/
    │   └── index.html
    ├── src/
    │   ├── App.js        # Root layout
    │   ├── App.css       # All styles
    │   ├── index.js      # Entry point
    │   ├── index.css     # Base styles
    │   ├── api/
    │   │   └── api.js    # Fetch wrappers for backend
    │   ├── store/
    │   │   └── store.js  # Redux store + async thunks
    │   └── components/
    │       ├── LogInteractionForm.js   # Main form + preview
    │       ├── InteractionsList.js     # History view
    │       └── AIAssistant.js          # Chat panel + auto-fill logic
    └── package.json
```

---

## Setup & Run

### Prerequisites
- Node.js >= 18
- Python >= 3.10
- A free Groq API key from [console.groq.com](https://console.groq.com)

### 1. Clone the repo
```bash
git clone https://github.com/YOURUSERNAME/ai-crm-hcp.git
cd ai-crm-hcp
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate

pip install fastapi uvicorn groq langchain-groq langgraph langchain-core python-dotenv
```

Create a `.env` file inside `backend/`:
```
GROQ_API_KEY=your_groq_api_key_here
```

Start the backend:
```bash
python -m uvicorn main:app --reload --port 8000
```

Backend runs at: `http://localhost:8000`
API docs at: `http://localhost:8000/docs`

### 3. Frontend Setup
```bash
cd frontend
npm install
npm start
```

Frontend runs at: `http://localhost:3000`

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/interactions/` | List all interactions |
| POST | `/interactions/` | Create new interaction |
| GET | `/interactions/{id}` | Get single interaction |
| PUT | `/interactions/{id}` | Update interaction |
| DELETE | `/interactions/{id}` | Delete interaction |
| POST | `/agent/chat` | Chat with AI agent |
| GET | `/hcps/` | List all unique HCP names |

---

## Architecture

```
React (UI) ──► Redux Store ──► FastAPI ──► LangGraph Agent
                                               │
                                          [5 Tools]
                                               │
                                    Groq LLM (llama-3.3-70b-versatile)
                                               │
                                         SQLite Database
```

---

## Notes
- The model `gemma2-9b-it` was decommissioned by Groq. This project uses `llama-3.3-70b-versatile` as a replacement, which is also mentioned in the assignment as an alternative model.
- SQLite is used for simplicity. The same SQL schema works with MySQL or PostgreSQL by changing the connection string in `main.py`.
