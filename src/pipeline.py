"""
PIPELINE — Orquestrador principal do ETL Olist.

Executa as etapas em sequência:
  1. Extract  → lê os CSVs brutos
  2. Staging  → limpa e tipifica cada tabela
  3. Mart     → constrói dimensões e fato analítico
  4. Load     → grava no banco SQLite
  5. Validate → testes de qualidade de dados
"""

import time
import sys
from pathlib import Path

# Garante que src/ está no sys.path ao rodar diretamente
sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from extract  import extract_all
from transform import run_staging, run_mart
from load     import load_all
from validate import run_validation
from config   import LOG_DIR

LOG_DIR.mkdir(parents=True, exist_ok=True)
logger.add(LOG_DIR / "etl.log", rotation="10 MB", level="INFO", mode="w")


def run_pipeline():
    start_total = time.perf_counter()
    logger.info("╔" + "═" * 53 + "╗")
    logger.info("║       PIPELINE ETL — OLIST E-COMMERCE DATASET       ║")
    logger.info("╚" + "═" * 53 + "╝")

    # ── 1. EXTRACT ────────────────────────────────────────────────────────
    t = time.perf_counter()
    raw = extract_all()
    logger.info(f"Extract concluído em {time.perf_counter() - t:.1f}s\n")

    # ── 2. STAGING ────────────────────────────────────────────────────────
    t = time.perf_counter()
    staged = run_staging(raw)
    logger.info(f"Staging concluído em {time.perf_counter() - t:.1f}s\n")

    # ── 3. MART ───────────────────────────────────────────────────────────
    t = time.perf_counter()
    mart = run_mart(staged)
    logger.info(f"Mart concluído em {time.perf_counter() - t:.1f}s\n")

    # ── 4. LOAD ───────────────────────────────────────────────────────────
    t = time.perf_counter()
    load_all({**staged, **mart})
    logger.info(f"Load concluído em {time.perf_counter() - t:.1f}s\n")

    # ── 5. VALIDATE ───────────────────────────────────────────────────────
    t = time.perf_counter()
    results = run_validation()
    logger.info(f"Validação concluída em {time.perf_counter() - t:.1f}s\n")

    elapsed = time.perf_counter() - start_total
    logger.info("═" * 55)
    logger.info(f"PIPELINE FINALIZADO em {elapsed:.1f}s")
    logger.info(f"Checks: {results['passed']} passaram | {results['failed']} falharam")
    logger.info("═" * 55)

    return results


if __name__ == "__main__":
    run_pipeline()
