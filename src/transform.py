"""
TRANSFORM — Limpeza, padronização e construção das tabelas analíticas.

Camadas:
  1. Staging  → limpeza básica por tabela (tipos, datas, nulos)
  2. Mart     → tabelas dimensão e fato prontas para análise
"""

import pandas as pd
import numpy as np
from loguru import logger
from config import DATE_COLUMNS


# ══════════════════════════════════════════════════════════════════════════════
# STAGING — limpeza individual por tabela
# ══════════════════════════════════════════════════════════════════════════════

def _parse_dates(df: pd.DataFrame, table: str) -> pd.DataFrame:
    """Converte colunas de data/hora para datetime."""
    for col in DATE_COLUMNS.get(table, []):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def _strip_strings(df: pd.DataFrame) -> pd.DataFrame:
    """Remove espaços extras de todas as colunas de texto."""
    str_cols = df.select_dtypes(include="object").columns
    df[str_cols] = df[str_cols].apply(lambda s: s.str.strip())
    return df


def stage_orders(df: pd.DataFrame) -> pd.DataFrame:
    df = _parse_dates(df.copy(), "orders")
    df = _strip_strings(df)
    df = df.drop_duplicates(subset=["order_id"])
    # Consistência temporal: purchase deve ser antes ou igual a approved
    mask_inconsistent = (
        df["order_approved_at"].notna()
        & (df["order_approved_at"] < df["order_purchase_timestamp"])
    )
    if mask_inconsistent.sum() > 0:
        logger.warning(f"[STAGE orders] {mask_inconsistent.sum()} pedidos com data de aprovação anterior à compra — removidos.")
        df = df[~mask_inconsistent]
    logger.info(f"[STAGE orders]     → {len(df):>8,} linhas após limpeza")
    return df


def stage_order_items(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df = df.drop_duplicates(subset=["order_id", "order_item_id"])
    df["price"]         = pd.to_numeric(df["price"], errors="coerce")
    df["freight_value"] = pd.to_numeric(df["freight_value"], errors="coerce")
    # Remove itens sem valor
    df = df[df["price"].notna() & (df["price"] >= 0)]
    logger.info(f"[STAGE order_items] → {len(df):>8,} linhas após limpeza")
    return df


def stage_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = _strip_strings(df.copy())
    df = df.drop_duplicates(subset=["customer_id"])
    df["customer_state"] = df["customer_state"].str.upper()
    logger.info(f"[STAGE customers]   → {len(df):>8,} linhas após limpeza")
    return df


def stage_products(df: pd.DataFrame) -> pd.DataFrame:
    df = _strip_strings(df.copy())
    df = df.drop_duplicates(subset=["product_id"])
    # Preenche categoria ausente com "desconhecido"
    df["product_category_name"] = df["product_category_name"].fillna("desconhecido")
    logger.info(f"[STAGE products]    → {len(df):>8,} linhas após limpeza")
    return df


def stage_sellers(df: pd.DataFrame) -> pd.DataFrame:
    df = _strip_strings(df.copy())
    df = df.drop_duplicates(subset=["seller_id"])
    df["seller_state"] = df["seller_state"].str.upper()
    logger.info(f"[STAGE sellers]     → {len(df):>8,} linhas após limpeza")
    return df


def stage_payments(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df = df.drop_duplicates(subset=["order_id", "payment_sequential"])
    df["payment_value"] = pd.to_numeric(df["payment_value"], errors="coerce").fillna(0)
    logger.info(f"[STAGE payments]    → {len(df):>8,} linhas após limpeza")
    return df


def stage_reviews(df: pd.DataFrame) -> pd.DataFrame:
    df = _parse_dates(df.copy(), "reviews")
    df = _strip_strings(df)
    df = df.drop_duplicates(subset=["review_id"])
    df["review_score"] = pd.to_numeric(df["review_score"], errors="coerce")
    logger.info(f"[STAGE reviews]     → {len(df):>8,} linhas após limpeza")
    return df


def stage_categories(df: pd.DataFrame) -> pd.DataFrame:
    df = _strip_strings(df.copy())
    df.columns = ["category_pt", "category_en"]
    logger.info(f"[STAGE categories]  → {len(df):>8,} linhas após limpeza")
    return df


def run_staging(raw: dict) -> dict:
    logger.info("─" * 55)
    logger.info("INICIANDO STAGING")
    logger.info("─" * 55)
    return {
        "orders":      stage_orders(raw["orders"]),
        "order_items": stage_order_items(raw["order_items"]),
        "customers":   stage_customers(raw["customers"]),
        "products":    stage_products(raw["products"]),
        "sellers":     stage_sellers(raw["sellers"]),
        "payments":    stage_payments(raw["payments"]),
        "reviews":     stage_reviews(raw["reviews"]),
        "categories":  stage_categories(raw["categories"]),
    }


# ══════════════════════════════════════════════════════════════════════════════
# MART — dimensões e fato analíticos
# ══════════════════════════════════════════════════════════════════════════════

def build_dim_customers(customers: pd.DataFrame) -> pd.DataFrame:
    """Dimensão de clientes com colunas renomeadas para clareza."""
    dim = customers[[
        "customer_id",
        "customer_unique_id",
        "customer_city",
        "customer_state",
        "customer_zip_code_prefix",
    ]].copy()
    dim.rename(columns={
        "customer_zip_code_prefix": "zip_code",
        "customer_city": "city",
        "customer_state": "state",
    }, inplace=True)
    logger.info(f"[MART dim_customers] → {len(dim):>8,} linhas")
    return dim


def build_dim_products(products: pd.DataFrame, categories: pd.DataFrame) -> pd.DataFrame:
    """Dimensão de produtos com tradução da categoria para inglês."""
    dim = products[[
        "product_id",
        "product_category_name",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ]].copy()
    dim = dim.merge(
        categories,
        left_on="product_category_name",
        right_on="category_pt",
        how="left",
    )
    dim.drop(columns=["category_pt"], inplace=True)
    dim.rename(columns={
        "product_category_name": "category_pt",
        "category_en": "category_en",
    }, inplace=True)
    dim["category_en"] = dim["category_en"].fillna(dim["category_pt"])
    logger.info(f"[MART dim_products]  → {len(dim):>8,} linhas")
    return dim


def build_dim_sellers(sellers: pd.DataFrame) -> pd.DataFrame:
    """Dimensão de vendedores."""
    dim = sellers[[
        "seller_id",
        "seller_city",
        "seller_state",
        "seller_zip_code_prefix",
    ]].copy()
    dim.rename(columns={
        "seller_zip_code_prefix": "zip_code",
        "seller_city": "city",
        "seller_state": "state",
    }, inplace=True)
    logger.info(f"[MART dim_sellers]   → {len(dim):>8,} linhas")
    return dim


def build_fct_sales(
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
    payments: pd.DataFrame,
    reviews: pd.DataFrame,
) -> pd.DataFrame:
    """
    Fato principal: 1 linha por item de pedido.

    Métricas calculadas:
      - valor do item (price + freight)
      - valor total pago pelo pedido (pagamento agregado)
      - tempo de entrega em dias
      - nota de avaliação do pedido
      - flags: entregue no prazo, pedido cancelado
    """
    logger.info("[MART fct_sales] construindo fato principal...")

    # — Agrega pagamentos por pedido
    pay_agg = (
        payments.groupby("order_id")
        .agg(
            total_payment_value=("payment_value", "sum"),
            payment_installments=("payment_installments", "max"),
            payment_type=("payment_type", lambda x: x.mode().iloc[0] if len(x) > 0 else None),
        )
        .reset_index()
    )

    # — Nota média de avaliação por pedido
    review_agg = (
        reviews.groupby("order_id")
        .agg(review_score=("review_score", "mean"))
        .reset_index()
    )

    # — Base: itens de pedido
    fct = order_items.copy()

    # — Join com pedidos (datas, status, cliente)
    fct = fct.merge(
        orders[[
            "order_id", "customer_id", "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ]],
        on="order_id",
        how="left",
    )

    # — Join com pagamentos agregados
    fct = fct.merge(pay_agg, on="order_id", how="left")

    # — Join com avaliação
    fct = fct.merge(review_agg, on="order_id", how="left")

    # ─── Métricas derivadas ───────────────────────────────────────────────
    fct["item_total_value"] = fct["price"] + fct["freight_value"]

    fct["delivery_days"] = (
        (fct["order_delivered_customer_date"] - fct["order_purchase_timestamp"])
        .dt.total_seconds() / 86400
    ).round(1)

    fct["estimated_days"] = (
        (fct["order_estimated_delivery_date"] - fct["order_purchase_timestamp"])
        .dt.total_seconds() / 86400
    ).round(1)

    fct["on_time_delivery"] = (
        fct["order_delivered_customer_date"] <= fct["order_estimated_delivery_date"]
    ).where(fct["order_delivered_customer_date"].notna(), other=np.nan)

    # ─── Colunas de calendário ────────────────────────────────────────────
    fct["purchase_year"]  = fct["order_purchase_timestamp"].dt.year
    fct["purchase_month"] = fct["order_purchase_timestamp"].dt.month
    fct["purchase_year_month"] = fct["order_purchase_timestamp"].dt.to_period("M").astype(str)
    fct["purchase_weekday"] = fct["order_purchase_timestamp"].dt.day_name()

    # ─── Seleção e ordenação das colunas finais ───────────────────────────
    fct = fct[[
        "order_id", "order_item_id",
        "customer_id", "seller_id", "product_id",
        "order_status",
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
        "price", "freight_value", "item_total_value",
        "total_payment_value", "payment_type", "payment_installments",
        "review_score",
        "delivery_days", "estimated_days", "on_time_delivery",
        "purchase_year", "purchase_month", "purchase_year_month", "purchase_weekday",
    ]]

    logger.info(f"[MART fct_sales]     → {len(fct):>8,} linhas | {fct.shape[1]} colunas")
    return fct


def run_mart(staged: dict) -> dict:
    logger.info("─" * 55)
    logger.info("INICIANDO CONSTRUÇÃO DO MART")
    logger.info("─" * 55)
    return {
        "dim_customers": build_dim_customers(staged["customers"]),
        "dim_products":  build_dim_products(staged["products"], staged["categories"]),
        "dim_sellers":   build_dim_sellers(staged["sellers"]),
        "fct_sales":     build_fct_sales(
            staged["orders"],
            staged["order_items"],
            staged["payments"],
            staged["reviews"],
        ),
    }
