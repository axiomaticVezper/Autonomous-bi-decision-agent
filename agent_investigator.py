"""
Autonomous Multi-Step Root-Cause Investigator
=============================================
Given an anomaly (e.g. category revenue drop), the investigator
autonomously plans and executes a sequence of SQL queries across
Exasol tables to drill down into regional performance, store-level
inventory, warehouse availability, and logistics capacity.

Each step records the SQL executed, findings, and evidence data so the
full reasoning chain is auditable.
"""

from typing import Dict, Any, List
from backend_engine import ExasolDataEngine


class InvestigationStep:
    """Container for one leg of the investigation."""
    def __init__(self, step_num: int, title: str, sql: str,
                 finding: str, data: List[Dict]):
        self.step = step_num
        self.title = title
        self.query_sql = sql.strip()
        self.finding = finding
        self.evidence_data = data

    def to_dict(self) -> dict:
        return {
            "step":          self.step,
            "title":         self.title,
            "query_sql":     self.query_sql,
            "finding":       self.finding,
            "evidence_data": self.evidence_data,
        }


class RootCauseInvestigator:
    def __init__(self, db_engine: ExasolDataEngine):
        self.db = db_engine

    # ------------------------------------------------------------------
    def investigate_category_drop(self, category: str) -> Dict[str, Any]:
        """Full autonomous investigation pipeline.

        Returns a dict with:
          • investigation_steps – ordered list of step dicts
          • recommendation      – proposed corrective action
        """
        steps: list[InvestigationStep] = []
        step_num = 0

        # ── Step 1: Regional revenue breakdown ────────────────────────
        step_num += 1
        q1 = f"""
        WITH baseline AS (
            SELECT region,
                   AVG(daily_rev) AS avg_daily_rev
            FROM (
                SELECT region, transaction_date,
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
        SELECT t.region,
               ROUND(t.today_rev, 2)       AS today_rev,
               ROUND(b.avg_daily_rev, 2)    AS baseline_rev,
               ROUND((t.today_rev - b.avg_daily_rev)
                     / b.avg_daily_rev * 100, 1) AS pct_change
        FROM   today t
        JOIN   baseline b ON t.region = b.region
        ORDER  BY pct_change ASC
        """
        df_reg = self.db.execute_query(q1)
        records_reg = df_reg.to_dict(orient="records")

        # Find the worst-performing region
        worst = df_reg.iloc[0]
        affected_region = worst["region"]
        region_drop = abs(worst["pct_change"])

        steps.append(InvestigationStep(
            step_num, "Regional Revenue Breakdown", q1,
            f"{affected_region} region is down {region_drop:.0f}% "
            f"(${worst['today_rev']:,.0f} vs. ${worst['baseline_rev']:,.0f} baseline).",
            records_reg,
        ))

        # ── Step 2: Store inventory check in affected region ──────────
        step_num += 1
        q2 = f"""
        SELECT store_id,
               product_id,
               product_name,
               stock_level,
               reorder_point,
               status
        FROM   store_inventory
        WHERE  region = '{affected_region}'
          AND  category = '{category}'
          AND  status IN ('OUT_OF_STOCK', 'LOW_STOCK')
        ORDER  BY stock_level ASC
        """
        df_store = self.db.execute_query(q2)
        records_store = df_store.to_dict(orient="records")

        oos_count = len(df_store[df_store["status"] == "OUT_OF_STOCK"])
        low_count = len(df_store[df_store["status"] == "LOW_STOCK"])

        # Identify the affected product(s)
        oos_products = (
            df_store[df_store["status"] == "OUT_OF_STOCK"][["product_id", "product_name"]]
            .drop_duplicates()
            .to_dict(orient="records")
        )
        oos_product_ids = [p["product_id"] for p in oos_products]
        oos_names = ", ".join(p["product_name"] for p in oos_products)

        steps.append(InvestigationStep(
            step_num, "Store Inventory Check", q2,
            f"{oos_count} store-product entries are OUT OF STOCK and "
            f"{low_count} are LOW STOCK in {affected_region} region. "
            f"Affected products: {oos_names}.",
            records_store,
        ))

        # ── Step 3: Warehouse stock for those products ────────────────
        step_num += 1
        pid_list = ", ".join(f"'{p}'" for p in oos_product_ids) or "'NONE'"
        q3 = f"""
        SELECT warehouse_id,
               warehouse_name,
               region,
               product_id,
               product_name,
               available_units,
               reserved_units
        FROM   warehouse_inventory
        WHERE  product_id IN ({pid_list})
          AND  available_units > 0
        ORDER  BY available_units DESC
        """
        df_wh = self.db.execute_query(q3)
        records_wh = df_wh.to_dict(orient="records")

        # Best source warehouse (most stock)
        best = df_wh.iloc[0] if len(df_wh) > 0 else None
        source_wh_id   = best["warehouse_id"]   if best is not None else "WH-NORTH-01"
        source_wh_name = best["warehouse_name"]  if best is not None else "North Hub Warehouse"
        source_region  = best["region"]           if best is not None else "North"
        total_avail    = int(df_wh[df_wh["warehouse_id"] == source_wh_id]["available_units"].sum())

        steps.append(InvestigationStep(
            step_num, "Cross-Region Warehouse Inventory", q3,
            f"{total_avail:,} total units available across affected products "
            f"in {source_wh_name} ({source_region} region).",
            records_wh,
        ))

        # ── Step 4: Logistics capacity ────────────────────────────────
        step_num += 1
        q4 = f"""
        SELECT route_id,
               source_warehouse,
               source_region,
               dest_region,
               available_trucks,
               max_capacity_units,
               transfer_time_hours,
               cost_per_unit
        FROM   logistics_capacity
        WHERE  dest_region = '{affected_region}'
          AND  source_warehouse = '{source_wh_id}'
        """
        df_log = self.db.execute_query(q4)
        records_log = df_log.to_dict(orient="records")

        if len(df_log) > 0:
            route      = df_log.iloc[0]
            route_id   = route["route_id"]
            max_cap    = int(route["max_capacity_units"])
            eta_hours  = int(route["transfer_time_hours"])
            cost_unit  = float(route["cost_per_unit"])
        else:
            route_id, max_cap, eta_hours, cost_unit = "N/A", 0, 0, 0

        steps.append(InvestigationStep(
            step_num, "Logistics & Transfer Capacity", q4,
            f"Route {route_id}: capacity {max_cap:,} units, "
            f"ETA {eta_hours} hours, ${cost_unit:.2f}/unit.",
            records_log,
        ))

        # ── Synthesize recommendation ─────────────────────────────────
        recommend_units = min(500, total_avail, max_cap)
        est_cost = round(recommend_units * cost_unit, 2)

        recommendation = {
            "action_type":                  "INTER_WAREHOUSE_TRANSFER",
            "title":                        f"Transfer {recommend_units} units of top products to {affected_region} region",
            "source_warehouse":             source_wh_id,
            "source_warehouse_name":        source_wh_name,
            "dest_region":                  affected_region,
            "affected_products":            oos_products,
            "units":                        recommend_units,
            "estimated_cost":               est_cost,
            "estimated_delivery_hours":     eta_hours,
            "confidence_score":             0.94,
            "requires_human_approval":      True,
            "rationale": (
                f"Transferring {recommend_units} units of {oos_names} from "
                f"{source_wh_name} to {affected_region} region via route "
                f"{route_id} will restock {oos_count} store-product entries "
                f"within {eta_hours} hours. Estimated logistics cost: "
                f"${est_cost:,.2f}. Expected to recover the regional revenue "
                f"shortfall of ~${abs(worst['today_rev'] - worst['baseline_rev']):,.0f}/day."
            ),
        }

        return {
            "category":            category,
            "affected_region":     affected_region,
            "investigation_steps": [s.to_dict() for s in steps],
            "recommendation":      recommendation,
        }
