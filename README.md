# 🌍 Sequential Trip Planner Agent  
*A Multi-Stage Travel Planning System built with Google ADK + Gemini*

---

## 📌 Project Overview

The **Sequential Trip Planner Agent** is a multi-step AI workflow built using **Google Agent Development Kit (ADK)** and powered by **Gemini models** on Vertex AI.

This project demonstrates how to design a **structured, sequential AI pipeline** that:

1. Extracts trip requirements from free-form text  
2. Estimates trip cost using a deterministic tool  
3. Generates a polished travel plan with itinerary, packing list, and budget summary  

The system uses **SequentialAgent orchestration**, ensuring each step runs in strict order and shares state between agents.

---

# 🚀 Technologies Used

- Python 3.10+
- Google Agent Development Kit (ADK)
- Gemini 2.0 Flash (Vertex AI)
- Deterministic Cost Estimation Tool
- Dataclasses for structured inputs

---

# 🏗️ System Architecture

## 🔄 Sequential Pipeline Flow

User Input
   │
   ▼
OutlineAgent
(Extract structured trip details)
   │
   ▼
BudgeterAgent
(Call deterministic cost estimation tool)
   │
   ▼
FinalizerAgent
(Generate itinerary + packing list + budget summary)
   │
   ▼
Final Output


---

# 🧠 Agent Breakdown

---

## 1️⃣ OutlineAgent

### 🎯 Purpose
Parses free-form travel requests into structured JSON.

### 🧾 Output Format

```json
{
  "destination": "Paris",
  "start_date": "2025-06-01",
  "days": 5,
  "travelers": 2,
  "style": "standard",
  "notes": "Anniversary trip"
}
```