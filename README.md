<<<<<<< HEAD
# 📚 Study Buddy AI

A multi-agent AI education system built with **LangChain**, **LangGraph**, **Streamlit**, and **5 different LLM providers**.

## 🎯 Provider Distribution

| Agent | Provider | Model | Rate Limit | Purpose |
|-------|----------|-------|------------|---------|
| 🧠 Coordinator | **Gemini** | gemini-2.0-flash | 15 RPM | Routing |
| 👨‍🏫 Explainer | **Groq** | llama-3.3-70b-versatile | 30 RPM | Teaching |
| 🔍 Knowledge Assessor | **Cerebras** | llama-3.3-70b | 30 RPM | Diagnosis |
| 🔎 Resource Finder | **Mistral** | mistral-small-latest | 60 RPM | Resources |
| 📝 Quiz Generator | **Cohere** | command-r-plus | 20 RPM | Quizzes |

## 🌟 Features

- ✅ **LangChain** integrations for all 5 providers
- ✅ **LangGraph** orchestration workflow
- ✅ **Built-in rate limiter** per provider
- ✅ **Persistent memory bank** (student profiles + history)
- ✅ **Interactive quizzes** with instant feedback
- ✅ **Analytics dashboard** with charts
- ✅ **Beautiful Streamlit UI**
- ✅ **Ready to deploy** on Railway / Render / Docker

## 🔑 Get API Keys (All Free Tiers)

| Provider | URL |
|----------|-----|
| Gemini | https://aistudio.google.com/apikey |
| Groq | https://console.groq.com/keys |
| Cerebras | https://cloud.cerebras.ai |
| Mistral | https://console.mistral.ai/api-keys |
| Cohere | https://dashboard.cohere.com/api-keys |

## 🚀 Quick Start

```bash
git clone <your-repo>
cd study-buddy-ai
pip install -r requirements.txt
cp .env.example .env  # Add your keys
streamlit run app.py
```

## 🐳 Docker

```bash
docker build -t study-buddy-ai .
docker run -p 8501:8501 --env-file .env study-buddy-ai
```

## ☁️ Deploy

### Railway
1. Push to GitHub
2. Connect on railway.app
3. Add all 5 API keys as env vars
4. Deploy! (auto-detects `railway.json`)

### Render
1. Push to GitHub
2. Connect on render.com
3. Add all 5 API keys as env vars
4. Deploy! (auto-detects `render.yaml`)

## 🏗️ Architecture

```
User → Streamlit UI → LangGraph
                         ↓
             Coordinator (Gemini)
                         ↓
                  Routing Logic
        ↓         ↓         ↓         ↓
    Assessor   Explainer  Quiz   Resources
   (Cerebras)   (Groq)  (Cohere) (Mistral)
        ↓         ↓         ↓         ↓
                  Memory Bank
```

## 📁 Structure

```
study-buddy-ai/
├── agents/                 # 5 agents, each bound to a provider
├── core/
│   ├── llm_factory.py     # ⭐ LangChain LLM factory + rate limiting
│   ├── graph.py           # LangGraph workflow
│   ├── memory_bank.py     # Persistent storage
│   └── state.py           # State definitions
├── config/                 # Provider assignments
├── ui/                     # Streamlit UI components
├── utils/                  # Helpers
└── app.py                  # Main entry
```

## 🔒 Rate Limiting

Automatic per-provider rate limiting via `RateLimiter` in `core/llm_factory.py`. Sleeps intelligently when RPM limits are hit.

## 💡 Example Queries

- "Explain quantum computing"
- "Give me a quiz on Python decorators"
- "Assess my knowledge of calculus"
- "Recommend resources to learn machine learning"

Built with ❤️ using LangChain + LangGraph.
=======
# Learnerspace-capstone-Project
>>>>>>> 99f4b7e9e8853b7f9402f9f31dc49bc790d3b700
