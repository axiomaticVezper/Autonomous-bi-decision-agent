"""
Exasol Data Layer & Mock Engine Module
======================================
Supports native Exasol connection (pyexasol) or an embedded in-memory
database (DuckDB) that simulates Exasol SQL dialect for local standalone
execution.

The mock engine is pre-seeded with a realistic e-commerce scenario
demonstrating: revenue drops, regional stockouts, warehouse surplus,
and logistics transfer capacity.
"""

import os
import random
from datetime import datetime, timedelta
import pandas as pd
import duckdb


# ---------------------------------------------------------------------------
# Schema DDL – mirrors what would live in a real Exasol instance
# ---------------------------------------------------------------------------
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS sales_transactions (
    transaction_id  VARCHAR(50),
    transaction_date DATE,
    region          VARCHAR(50),
    store_id        VARCHAR(50),
    category        VARCHAR(50),
    product_id      VARCHAR(50),
    product_name    VARCHAR(100),
    units_sold      INT,
    unit_price      DECIMAL(10,2),
    revenue         DECIMAL(12,2)
);

CREATE TABLE IF NOT EXISTS store_inventory (
    store_id      VARCHAR(50),
    region        VARCHAR(50),
    product_id    VARCHAR(50),
    product_name  VARCHAR(100),
    category      VARCHAR(50),
    stock_level   INT,
    reorder_point INT,
    status        VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS warehouse_inventory (
    warehouse_id   VARCHAR(50),
    warehouse_name VARCHAR(100),
    region         VARCHAR(50),
    product_id     VARCHAR(50),
    product_name   VARCHAR(100),
    available_units INT,
    reserved_units  INT
);

CREATE TABLE IF NOT EXISTS logistics_capacity (
    route_id            VARCHAR(50),
    source_warehouse    VARCHAR(50),
    source_region       VARCHAR(50),
    dest_region         VARCHAR(50),
    available_trucks    INT,
    max_capacity_units  INT,
    transfer_time_hours INT,
    cost_per_unit       DECIMAL(10,2)
);

CREATE TABLE IF NOT EXISTS executed_actions (
    action_id       VARCHAR(50),
    action_type     VARCHAR(100),
    source          VARCHAR(50),
    destination     VARCHAR(50),
    product_id      VARCHAR(50),
    product_name    VARCHAR(100),
    units           INT,
    status          VARCHAR(50),
    created_at      TIMESTAMP,
    verified_at     TIMESTAMP,
    verified_status VARCHAR(50),
    notes           VARCHAR(500)
);
"""


# ---------------------------------------------------------------------------
# Products catalogue used across all seed data
# ---------------------------------------------------------------------------
ELECTRONICS_PRODUCTS = [
    ("PROD-ELEC-01", 'UltraSmart TV 55"',   799.99),
    ("PROD-ELEC-02", "ProBook Laptop 15",    1299.99),
    ("PROD-ELEC-03", "SoundMax Headphones",  199.99),
    ("PROD-ELEC-04", "SmartWatch Ultra",     349.99),
    ("PROD-ELEC-05", "TabletAir 10",         499.99),
]

HOME_PRODUCTS = [
    ("PROD-HOME-01", "AirPure Purifier",  299.99),
    ("PROD-HOME-02", "BrewMaster Coffee",  89.99),
    ("PROD-HOME-03", "RoboVac Pro",       449.99),
]

APPAREL_PRODUCTS = [
    ("PROD-APP-01", "ClassicFit Jacket",  129.99),
    ("PROD-APP-02", "RunFast Sneakers",    99.99),
]

ALL_PRODUCTS = {
    "Electronics":    ELECTRONICS_PRODUCTS,
    "Home & Kitchen": HOME_PRODUCTS,
    "Apparel":        APPAREL_PRODUCTS,
}

REGIONS = ["North", "South", "East", "West"]
TODAY = datetime(2026, 8, 24).date()


class ExasolDataEngine:
    """Unified Exasol / DuckDB-mock data engine."""

    def __init__(self, dsn=None, user=None, password=None,
                 schema="MAIN", use_mock=True):
        self.use_mock = use_mock or not dsn
        self.schema = schema

        if self.use_mock:
            self.conn = duckdb.connect(database=":memory:", read_only=False)
            self._init_mock_schema()
            self._seed_mock_data()
        else:
            import pyexasol
            self.conn = pyexasol.connect(
                dsn=dsn, user=user, password=password, schema=schema
            )

    # ------------------------------------------------------------------
    # Schema bootstrap
    # ------------------------------------------------------------------
    def _init_mock_schema(self):
        for stmt in SCHEMA_SQL.strip().split(";"):
            stmt = stmt.strip()
            if stmt:
                self.conn.execute(stmt)

    # ------------------------------------------------------------------
    # Seed realistic scenario data
    # ------------------------------------------------------------------
    def _seed_mock_data(self):
        random.seed(42)
        self._seed_sales()
        self._seed_store_inventory()
        self._seed_warehouse_inventory()
        self._seed_logistics()

    def _seed_sales(self):
        """Generate 7 days of sales across all regions/categories/products.

        Scenario baked in:
        • Days 2-7 (historical): normal baseline sales for every region.
        • Day 1 (today = 2026-08-24):
          – South region Electronics: 3 top products drop to near-zero
            sales (simulating an out-of-stock event).
          – All other region/category combos stay at baseline.

        This creates a clearly detectable ~18 % overall Electronics
        revenue drop driven by a ~42 % collapse in the South region.
        """
        rows = []
        tx_counter = 0

        for day_offset in range(7, 0, -1):          # day 7 … 1
            tx_date = TODAY - timedelta(days=day_offset - 1)
            is_today = (tx_date == TODAY)

            for region in REGIONS:
                stores = [f"STORE-{region}-{i:02d}" for i in range(1, 4)]

                for cat, products in ALL_PRODUCTS.items():
                    for pid, pname, price in products:
                        for store in stores:
                            # Baseline units per store per product per day
                            base_units = random.randint(8, 15)

                            # --- SCENARIO INJECTION ---
                            if (is_today and region == "South"
                                    and cat == "Electronics"
                                    and pid in ("PROD-ELEC-01",
                                                "PROD-ELEC-02",
                                                "PROD-ELEC-03")):
                                # Out-of-stock: almost no sales
                                units = random.randint(0, 1)
                            else:
                                units = base_units

                            revenue = round(units * price, 2)
                            tx_counter += 1
                            rows.append({
                                "transaction_id": f"TX-{tx_counter:06d}",
                                "transaction_date": tx_date,
                                "region": region,
                                "store_id": store,
                                "category": cat,
                                "product_id": pid,
                                "product_name": pname,
                                "units_sold": units,
                                "unit_price": price,
                                "revenue": revenue,
                            })

        df = pd.DataFrame(rows)
        self.conn.register("_tmp_sales", df)
        self.conn.execute(
            "INSERT INTO sales_transactions SELECT * FROM _tmp_sales"
        )
        self.conn.unregister("_tmp_sales")

    def _seed_store_inventory(self):
        """South stores for top-3 Electronics products are OUT_OF_STOCK."""
        rows = []
        for region in REGIONS:
            stores = [f"STORE-{region}-{i:02d}" for i in range(1, 4)]
            for cat, products in ALL_PRODUCTS.items():
                for pid, pname, price in products:
                    for store in stores:
                        if (region == "South" and cat == "Electronics"
                                and pid in ("PROD-ELEC-01",
                                            "PROD-ELEC-02",
                                            "PROD-ELEC-03")):
                            stock = 0
                            status = "OUT_OF_STOCK"
                        elif (region == "South" and cat == "Electronics"):
                            stock = random.randint(3, 8)
                            status = "LOW_STOCK"
                        else:
                            stock = random.randint(40, 200)
                            status = "IN_STOCK"

                        rows.append({
                            "store_id": store,
                            "region": region,
                            "product_id": pid,
                            "product_name": pname,
                            "category": cat,
                            "stock_level": stock,
                            "reorder_point": 30,
                            "status": status,
                        })
        df = pd.DataFrame(rows)
        self.conn.register("_tmp_si", df)
        self.conn.execute(
            "INSERT INTO store_inventory SELECT * FROM _tmp_si"
        )
        self.conn.unregister("_tmp_si")

    def _seed_warehouse_inventory(self):
        """North warehouse has ample Electronics stock; South is depleted."""
        rows = []
        wh_map = {
            "North": ("WH-NORTH-01", "North Hub Warehouse"),
            "East":  ("WH-EAST-01",  "East Distribution Center"),
            "South": ("WH-SOUTH-01", "South Logistics Hub"),
            "West":  ("WH-WEST-01",  "West Fulfillment Center"),
        }
        for region, (wh_id, wh_name) in wh_map.items():
            for cat, products in ALL_PRODUCTS.items():
                for pid, pname, _ in products:
                    if region == "South" and cat == "Electronics" and pid in (
                        "PROD-ELEC-01", "PROD-ELEC-02", "PROD-ELEC-03"
                    ):
                        avail, reserved = 0, 0
                    elif region == "North" and cat == "Electronics":
                        avail = random.randint(800, 1500)
                        reserved = random.randint(50, 150)
                    else:
                        avail = random.randint(100, 500)
                        reserved = random.randint(10, 50)

                    rows.append({
                        "warehouse_id": wh_id,
                        "warehouse_name": wh_name,
                        "region": region,
                        "product_id": pid,
                        "product_name": pname,
                        "available_units": avail,
                        "reserved_units": reserved,
                    })
        df = pd.DataFrame(rows)
        self.conn.register("_tmp_wh", df)
        self.conn.execute(
            "INSERT INTO warehouse_inventory SELECT * FROM _tmp_wh"
        )
        self.conn.unregister("_tmp_wh")

    def _seed_logistics(self):
        """Inter-warehouse transfer routes."""
        rows = [
            {"route_id": "ROUTE-N-S", "source_warehouse": "WH-NORTH-01",
             "source_region": "North", "dest_region": "South",
             "available_trucks": 4, "max_capacity_units": 800,
             "transfer_time_hours": 18, "cost_per_unit": 4.50},
            {"route_id": "ROUTE-E-S", "source_warehouse": "WH-EAST-01",
             "source_region": "East", "dest_region": "South",
             "available_trucks": 2, "max_capacity_units": 300,
             "transfer_time_hours": 24, "cost_per_unit": 6.00},
            {"route_id": "ROUTE-W-S", "source_warehouse": "WH-WEST-01",
             "source_region": "West", "dest_region": "South",
             "available_trucks": 1, "max_capacity_units": 150,
             "transfer_time_hours": 36, "cost_per_unit": 8.50},
            {"route_id": "ROUTE-N-E", "source_warehouse": "WH-NORTH-01",
             "source_region": "North", "dest_region": "East",
             "available_trucks": 3, "max_capacity_units": 600,
             "transfer_time_hours": 12, "cost_per_unit": 3.50},
        ]
        df = pd.DataFrame(rows)
        self.conn.register("_tmp_log", df)
        self.conn.execute(
            "INSERT INTO logistics_capacity SELECT * FROM _tmp_log"
        )
        self.conn.unregister("_tmp_log")

    # ------------------------------------------------------------------
    # Public query / statement API
    # ------------------------------------------------------------------
    def execute_query(self, query_sql: str) -> pd.DataFrame:
        """Run a SELECT and return results as a Pandas DataFrame."""
        if self.use_mock:
            return self.conn.execute(query_sql).df()
        else:
            return self.conn.export_to_pandas(query_sql)

    def execute_statement(self, statement_sql: str):
        """Run a DDL / DML statement (INSERT, UPDATE, DELETE, …)."""
        self.conn.execute(statement_sql)
