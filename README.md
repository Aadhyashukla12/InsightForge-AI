# InsightForge AI

## Multi-Agent AI Research & Content Platform

InsightForge AI is a multi-agent content generation platform that uses
LangGraph and Groq LLMs to research, generate, validate, and publish
technical AI/ML articles.

## Key Features

- Multi-agent AI workflow using LangGraph
- Automated AI/ML topic selection
- AI-powered article generation
- Web research using Tavily
- Automated content validation
- Revision loop for rejected content
- Local storage for development
- Cloudflare R2 support for production
- Static web interface for browsing generated articles

## Architecture

Topic Selection
       ↓
Tutorial / News Agent
       ↓
Content Generation
       ↓
Validator Agent
       ↓
Revision if required
       ↓
Approved Article
       ↓
Storage

## Tech Stack

### AI / Backend
- Python
- LangGraph
- LangChain
- Groq
- FastAPI

### APIs & Services
- Tavily
- Cloudflare R2

### Frontend
- HTML
- CSS
- JavaScript

## Running Locally

### 1. Create virtual environment

```bash
python -m venv .venv