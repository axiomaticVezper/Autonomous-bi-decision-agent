"""
Autonomous Observer & Anomaly Detector
=======================================
Monitors Exasol metric tables and identifies statistically significant
deviations from historical baselines.
"""

from typing import List, Dict, Any
from backend_engine import ExasolDataEngine


class AnomalyObserver:
    """Scans today's aggregated metrics against the prior-period baseline."""

    def __init__(self, db_engine: ExasolDataEngine):
        self.db = db_engine

    # ------------------------------------------------------------------
    def check_revenue_anomalies(
        self, threshold_pct: float = 10.0
    ) -> List[Dict[str, Any]]:
        """Compare today's total revenue per category against the 6-day
        historical average.  Return every category where the percentage
        change exceeds *-threshold_pct* (i.e. a drop larger than the
        threshold).
        """
        sql = f"""
        WITH baseline AS (
            SELECT
                category,
                AVG(daily_rev) AS avg_daily_rev
            FROM (
                SELECT category,
                       transaction_date,
                       SUM(revenue) AS daily_rev
                FROM   sales_transactions
                WHERE  transaction_date < '2026-08-24'
                GROUP  BY category, transaction_date
            ) sub
            GROUP BY category
        ),
        today AS (
            SELECT category,
                   SUM(revenue) AS today_rev
            FROM   sales_transactions
            WHERE  transaction_date = '2026-08-24'
            GROUP  BY category
        )
        SELECT
            t.category,
            t.today_rev,
            b.avg_daily_rev                                    AS expected_rev,
            ROUND((t.today_rev - b.avg_daily_rev)
                  / b.avg_daily_rev * 100, 2)                  AS pct_change
        FROM today t
        JOIN baseline b ON t.category = b.category
        WHERE (t.today_rev - b.avg_daily_rev)
              / b.avg_daily_rev * 100 <= -{threshold_pct}
        ORDER BY pct_change ASC
        """
        df = self.db.execute_query(sql)

        anomalies: list[dict] = []
        for _, row in df.iterrows():
            anomalies.append({
                "metric":      "Revenue",
                "category":    row["category"],
                "actual":      float(row["today_rev"]),
                "expected":    float(row["expected_rev"]),
                "pct_change":  float(row["pct_change"]),
                "severity":    "CRITICAL" if row["pct_change"] <= -20 else "WARNING",
                "description": (
                    f"{row['category']} revenue dropped "
                    f"{abs(row['pct_change']):.1f}% vs. expected baseline."
                ),
            })
        return anomalies

    # ------------------------------------------------------------------
    def check_regional_breakdown(
        self, category: str
    ) -> List[Dict[str, Any]]:
        """Return today's revenue per region for *category*, compared
        with the 6-day regional baseline."""
        sql = f"""
        WITH baseline AS (
            SELECT region,
                   AVG(daily_rev) AS avg_daily_rev
            FROM (
                SELECT region,
                       transaction_date,
                       SUM(revenue) AS daily_rev
                FROM   sales_transactions
                WHERE  category = '{category}'
                  AND  transaction_date < '2026-08-24'
                GROUP  BY region, transaction_date
            ) sub
            GROUP BY region
        ),
        today AS (
            SELECT region,
                   SUM(revenue) AS today_rev
            FROM   sales_transactions
            WHERE  category = '{category}'
              AND  transaction_date = '2026-08-24'
            GROUP  BY region
        )
        SELECT
            t.region,
            t.today_rev,
            b.avg_daily_rev                                    AS expected_rev,
            ROUND((t.today_rev - b.avg_daily_rev)
                  / b.avg_daily_rev * 100, 2)                  AS pct_change
        FROM today t
        JOIN baseline b ON t.region = b.region
        ORDER BY pct_change ASC
        """
        return self.db.execute_query(sql).to_dict(orient="records")
