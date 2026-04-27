"""
Configuração central do pipeline ETL - Olist E-Commerce Dataset.
Centraliza caminhos, nomes de arquivos e parâmetros globais.
"""

from pathlib import Path

# ─── Raiz do projeto ────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent

# ─── Caminhos de dados ──────────────────────────────────────────────────────
RAW_DIR      = ROOT / "archive (1)"    # CSVs originais do Olist
STAGING_DIR  = ROOT / "data" / "staging"
MART_DIR     = ROOT / "data" / "mart"
LOG_DIR      = ROOT / "logs"
DB_PATH      = ROOT / "data" / "olist_etl.db"

# ─── Mapeamento dos arquivos brutos ─────────────────────────────────────────
RAW_FILES = {
    "orders":       RAW_DIR / "olist_orders_dataset.csv",
    "order_items":  RAW_DIR / "olist_order_items_dataset.csv",
    "customers":    RAW_DIR / "olist_customers_dataset.csv",
    "products":     RAW_DIR / "olist_products_dataset.csv",
    "sellers":      RAW_DIR / "olist_sellers_dataset.csv",
    "payments":     RAW_DIR / "olist_order_payments_dataset.csv",
    "reviews":      RAW_DIR / "olist_order_reviews_dataset.csv",
    "geolocation":  RAW_DIR / "olist_geolocation_dataset.csv",
    "categories":   RAW_DIR / "product_category_name_translation.csv",
}

# ─── Colunas de data por tabela ─────────────────────────────────────────────
DATE_COLUMNS = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "reviews": [
        "review_creation_date",
        "review_answer_timestamp",
    ],
}

# ─── PKs esperadas por tabela (para checagem de duplicatas) ─────────────────
PRIMARY_KEYS = {
    "orders":      ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "customers":   ["customer_id"],
    "products":    ["product_id"],
    "sellers":     ["seller_id"],
    "payments":    ["order_id", "payment_sequential"],
    "reviews":     ["review_id"],
}
