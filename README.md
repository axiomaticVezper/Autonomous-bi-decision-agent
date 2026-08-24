# Autonomous Business Intelligence & Decision Agent

> **Exasol AI Build Challenge Entry**

An autonomous AI data analyst agent that continuously monitors enterprise data
in Exasol, detects anomalies, investigates root causes across multiple datasets,
generates actionable recommendations, and—with human approval—executes corrective
business actions.

## The Autonomous Loop

```
Observe → Plan → Query → Analyze → Decide → Act → Verify → Repeat
```

### Live Demo Scenario (E-Commerce)

The agent is pre-loaded with a realistic e-commerce scenario:

1. **OBSERVE** — Detects Electronics revenue dropped ~18% vs. baseline
2. **INVESTIGATE** — Autonomously drills into regional data → finds South region
   down ~42% → discovers 3 top products OUT OF STOCK across 3 stores
3. **DISCOVER** — Finds 1,200+ units available in North Hub Warehouse
4. **RECOMMEND** — Proposes transferring 500 units via logistics route ROUTE-N-S
   (18-hour delivery, $4.50/unit)
5. **EXECUTE** — With human approval, updates Exasol inventory tables
6. **VERIFY** — Confirms store status changed to IN_TRANSIT

## Quick Start

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run tests (all 11 should pass)
pytest test_agent.py -v

# Launch the dashboard
streamlit run app.py
```

Then open **http://localhost:8501** in your browser.

## Architecture

```
                 ┌─────────────────────┐
                 │     User / Admin     │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │   AI Orchestrator    │
                 └──────────┬──────────┘
                            │
                 ┌──────────┴──────────┐
                 ▼                     ▼
          ┌─────────────┐       ┌──────────────┐
          │ Query Agent │       │ Action Agent  │
          └──────┬──────┘       └──────┬───────┘
                 │                     │
                 ▼                     ▼
          ┌──────────────────────────────────┐
          │             Exasol               │
          │  Sales · Inventory · Warehouses  │
          │  Logistics · Executed Actions    │
          └──────────────────────────────────┘
```

## Project Structure

| File | Purpose |
|:-----|:--------|
| `backend_engine.py` | Exasol data layer (pyexasol + DuckDB mock engine) |
| `agent_observer.py` | Anomaly detection & metric monitoring |
| `agent_investigator.py` | Multi-step root-cause investigation |
| `agent_executor.py` | Action execution & post-action verification |
| `app.py` | Streamlit executive dashboard |
| `test_agent.py` | Pytest test suite (11 tests) |
| `requirements.txt` | Python dependencies |

## Exasol Integration

The system supports **dual-mode** operation:

- **Mock Engine (DuckDB)** — Runs out-of-the-box with realistic seed data.
  No external database required.
- **Production Exasol** — Pass `dsn`, `user`, `password` to
  `ExasolDataEngine(use_mock=False, dsn="...", ...)` for a live Exasol
  connection via `pyexasol`.

## License

MIT
