"""
Automated test suite for the Autonomous BI & Decision Agent.
Validates every stage of the autonomous loop against the mock Exasol engine.
"""

import pytest
from backend_engine import ExasolDataEngine
from agent_observer import AnomalyObserver
from agent_investigator import RootCauseInvestigator
from agent_executor import ActionExecutor, ActionVerifier


@pytest.fixture
def db():
    """Fresh in-memory database per test."""
    return ExasolDataEngine(use_mock=True)


# ── Data Layer ────────────────────────────────────────────────────────

class TestDataLayer:
    def test_tables_populated(self, db):
        for table in ("sales_transactions", "store_inventory",
                      "warehouse_inventory", "logistics_capacity"):
            cnt = db.execute_query(
                f"SELECT COUNT(*) AS n FROM {table}"
            )["n"].iloc[0]
            assert cnt > 0, f"{table} is empty"

    def test_sales_span_seven_days(self, db):
        df = db.execute_query("""
            SELECT COUNT(DISTINCT transaction_date) AS days
            FROM sales_transactions
        """)
        assert df["days"].iloc[0] == 7

    def test_south_electronics_today_lower(self, db):
        """Verify the scenario injection: South Electronics today < baseline."""
        df = db.execute_query("""
            SELECT SUM(revenue) AS rev
            FROM   sales_transactions
            WHERE  region = 'South'
              AND  category = 'Electronics'
              AND  transaction_date = '2026-08-24'
        """)
        today_rev = float(df["rev"].iloc[0])

        df2 = db.execute_query("""
            SELECT AVG(daily_rev) AS avg_rev FROM (
                SELECT SUM(revenue) AS daily_rev
                FROM   sales_transactions
                WHERE  region = 'South'
                  AND  category = 'Electronics'
                  AND  transaction_date < '2026-08-24'
                GROUP  BY transaction_date
            ) sub
        """)
        baseline = float(df2["avg_rev"].iloc[0])
        assert today_rev < baseline * 0.7, (
            f"Expected significant drop; today={today_rev}, baseline={baseline}"
        )


# ── Observer ──────────────────────────────────────────────────────────

class TestObserver:
    def test_detects_electronics_drop(self, db):
        obs = AnomalyObserver(db)
        anomalies = obs.check_revenue_anomalies(threshold_pct=10.0)
        assert len(anomalies) >= 1
        cats = [a["category"] for a in anomalies]
        assert "Electronics" in cats

    def test_severity_classification(self, db):
        obs = AnomalyObserver(db)
        anomalies = obs.check_revenue_anomalies(threshold_pct=5.0)
        elec = [a for a in anomalies if a["category"] == "Electronics"][0]
        assert elec["pct_change"] < 0
        assert elec["severity"] in ("WARNING", "CRITICAL")

    def test_regional_breakdown(self, db):
        obs = AnomalyObserver(db)
        breakdown = obs.check_regional_breakdown("Electronics")
        regions = [r["region"] for r in breakdown]
        assert "South" in regions
        south = [r for r in breakdown if r["region"] == "South"][0]
        assert south["pct_change"] < -20


# ── Investigator ──────────────────────────────────────────────────────

class TestInvestigator:
    def test_investigation_returns_four_steps(self, db):
        inv = RootCauseInvestigator(db)
        result = inv.investigate_category_drop("Electronics")
        assert len(result["investigation_steps"]) == 4

    def test_affected_region_is_south(self, db):
        inv = RootCauseInvestigator(db)
        result = inv.investigate_category_drop("Electronics")
        assert result["affected_region"] == "South"

    def test_recommendation_fields(self, db):
        inv = RootCauseInvestigator(db)
        result = inv.investigate_category_drop("Electronics")
        rec = result["recommendation"]
        assert rec["action_type"] == "INTER_WAREHOUSE_TRANSFER"
        assert rec["units"] > 0
        assert rec["confidence_score"] > 0.8
        assert rec["requires_human_approval"] is True
        assert rec["source_warehouse"] == "WH-NORTH-01"

    def test_each_step_has_sql_and_evidence(self, db):
        inv = RootCauseInvestigator(db)
        result = inv.investigate_category_drop("Electronics")
        for step in result["investigation_steps"]:
            assert "SELECT" in step["query_sql"].upper()
            assert isinstance(step["evidence_data"], list)
            assert len(step["finding"]) > 10


# ── Executor & Verifier ──────────────────────────────────────────────

class TestExecutorVerifier:
    def test_execute_and_verify_flow(self, db):
        inv = RootCauseInvestigator(db)
        result = inv.investigate_category_drop("Electronics")

        executor = ActionExecutor(db)
        action_id = executor.execute_transfer(result["recommendation"])
        assert action_id.startswith("ACT-")

        # Action should be logged
        df_act = db.execute_query(
            f"SELECT * FROM executed_actions WHERE action_id = '{action_id}'"
        )
        assert len(df_act) == 1
        assert df_act.iloc[0]["status"] == "EXECUTED"

        # Verify
        verifier = ActionVerifier(db)
        v = verifier.verify(action_id)
        assert v["verified"] is True
        assert v["stores_in_transit"] > 0

        # Check action record was updated
        df_v = db.execute_query(
            f"SELECT verified_status FROM executed_actions "
            f"WHERE action_id = '{action_id}'"
        )
        assert df_v.iloc[0]["verified_status"] == "SUCCESS_VERIFIED"
