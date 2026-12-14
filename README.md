# SynSurance Copilot

A multi-agent assistant for car-insurance claims. A customer describes the incident in free text; a pipeline of LLM agents anonymizes the text, extracts the facts, triages the claim, lists the documents needed, estimates the compensation and drafts the reply to the customer, with a PDF export of the file.

## Pipeline

| Step | Agent | What it does |
|---|---|---|
| 1 | Privacy | Masks personal data (phone numbers, emails, policy numbers, plate numbers, IBANs) before the text goes further |
| 2 | Extraction | Turns the description into a structured claim (date, place, vehicles, damage, people involved) |
| 3 | Triage | Classifies the claim type (accident, glass, theft, fire, water damage) and its urgency, with business rules |
| 4 | Pricing | Estimates a compensation range |
| 5 | Assistance | Finds nearby services (garages, towing) with OpenStreetMap |
| 6 | Checklist | Lists the documents and steps required for that type of claim |
| 7 | Message | Drafts a clear message to the customer |
| 8 | Quality | Scores how complete the declaration is and what is missing |

The orchestrator (`src/orchestrator.py`) runs the agents in order and records each step's duration and result; the Streamlit app (`app.py`) shows the result as a dashboard and exports it as a PDF.

## How to run

```bash
pip install -r requirements.txt
cp .env.example .env        # then add a Groq or OpenRouter API key
streamlit run app.py
```

The default provider is [Groq](https://console.groq.com); OpenRouter can be chosen in the sidebar.

## Project structure

```
app.py                  Streamlit interface
src/config.py           Settings read from .env
src/orchestrator.py     Runs the agent pipeline
src/agents/             The eight agents
src/rules/              Business rules for triage and checklists
src/models/             Pydantic data models
src/llm/client.py       Groq / OpenRouter client
src/export/             PDF report
```

## Limits

A prototype built for learning: the compensation estimates are indicative, and the output must be reviewed by a claims handler.

## Tools

Python, Streamlit, Groq / OpenRouter LLMs, Pydantic, Plotly, fpdf2, OpenStreetMap (Nominatim, Overpass).
