"""
LOAD — Carga das tabelas transformadas no banco SQLite.

Estratégia: REPLACE (truncate + insert) para garantir idempotência.
O banco é criado automaticamente em data/olist_etl.db.
"""

import pandas as pd
from sqlalchemy import create_engine, text
from loguru import logger
from config import DB_PATH


def get_engine():
    """Cria a engine SQLAlchemy apontando para o arquivo SQLite."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{DB_PATH}")
    return engine


def load_table(df: pd.DataFrame, table_name: str, engine) -> None:
    """Carrega um DataFrame em uma tabela do banco, substituindo se já existir."""
    df.to_sql(
        name=table_name,
        con=engine,
        if_exists="replace",
        index=False,
        chunksize=10_000,
    )
    logger.info(f"[LOAD] {table_name:20s} → {len(df):>8,} linhas gravadas no banco")


def load_all(mart: dict) -> None:
    """Carrega todas as tabelas do mart no banco SQLite."""
    logger.info("─" * 55)
    logger.info("INICIANDO CARGA NO BANCO")
    logger.info("─" * 55)

    engine = get_engine()

    # Staging tables (dados limpos intermediários)
    staging_tables = {k: v for k, v in mart.items() if not k.startswith(("dim_", "fct_"))}
    # Mart tables (dimensões e fatos)
    mart_tables = {k: v for k, v in mart.items() if k.startswith(("dim_", "fct_"))}

    for name, df in {**staging_tables, **mart_tables}.items():
        load_table(df, name, engine)

    # Cria índices nas chaves mais usadas em queries analíticas
    with engine.connect() as conn:
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_fct_order_id   ON fct_sales (order_id)",
            "CREATE INDEX IF NOT EXISTS idx_fct_customer   ON fct_sales (customer_id)",
            "CREATE INDEX IF NOT EXISTS idx_fct_seller     ON fct_sales (seller_id)",
            "CREATE INDEX IF NOT EXISTS idx_fct_product    ON fct_sales (product_id)",
            "CREATE INDEX IF NOT EXISTS idx_fct_yearmonth  ON fct_sales (purchase_year_month)",
            "CREATE INDEX IF NOT EXISTS idx_fct_status     ON fct_sales (order_status)",
        ]
        for idx_sql in indexes:
            conn.execute(text(idx_sql))
        conn.commit()

    logger.info(f"Carga concluída. Banco em: {DB_PATH}")
    logger.info(f"Tabelas criadas: {list(mart.keys())}")
