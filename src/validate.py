"""
VALIDATE — Testes de qualidade de dados pós-carga.

Verifica integridade referencial, nulos críticos e consistência
das métricas principais. Resultados gravados no log.
"""

from sqlalchemy import create_engine, text
from loguru import logger
from config import DB_PATH


CHECKS = [
    # ── Volumetria esperada ──────────────────────────────────────────────
    ("Pedidos únicos em fct_sales",
     "SELECT COUNT(DISTINCT order_id) FROM fct_sales",
     lambda v: v > 90_000, "deve ter > 90 mil pedidos únicos"),

    ("Itens totais em fct_sales",
     "SELECT COUNT(*) FROM fct_sales",
     lambda v: v > 110_000, "deve ter > 110 mil itens"),

    # ── Nulos em campos críticos ─────────────────────────────────────────
    ("Nulos em order_id",
     "SELECT COUNT(*) FROM fct_sales WHERE order_id IS NULL",
     lambda v: v == 0, "order_id não pode ter nulos"),

    ("Nulos em customer_id",
     "SELECT COUNT(*) FROM fct_sales WHERE customer_id IS NULL",
     lambda v: v == 0, "customer_id não pode ter nulos"),

    ("Nulos em price",
     "SELECT COUNT(*) FROM fct_sales WHERE price IS NULL",
     lambda v: v == 0, "price não pode ter nulos"),

    # ── Consistência de valores ──────────────────────────────────────────
    ("Preços negativos",
     "SELECT COUNT(*) FROM fct_sales WHERE price < 0",
     lambda v: v == 0, "não deve haver preços negativos"),

    ("Scores fora do intervalo 1-5",
     "SELECT COUNT(*) FROM fct_sales WHERE review_score NOT BETWEEN 1 AND 5 AND review_score IS NOT NULL",
     lambda v: v == 0, "review_score deve estar entre 1 e 5"),

    # ── Integridade referencial ──────────────────────────────────────────
    ("Clientes sem dim_customers",
     """SELECT COUNT(*) FROM fct_sales f
        LEFT JOIN dim_customers d ON f.customer_id = d.customer_id
        WHERE d.customer_id IS NULL""",
     lambda v: v == 0, "todo cliente em fct deve existir na dimensão"),

    ("Vendedores sem dim_sellers",
     """SELECT COUNT(*) FROM fct_sales f
        LEFT JOIN dim_sellers d ON f.seller_id = d.seller_id
        WHERE d.seller_id IS NULL""",
     lambda v: v == 0, "todo vendedor em fct deve existir na dimensão"),

    # ── Métricas de negócio ──────────────────────────────────────────────
    ("Taxa de entrega no prazo",
     "SELECT ROUND(AVG(on_time_delivery) * 100, 1) FROM fct_sales WHERE on_time_delivery IS NOT NULL",
     lambda v: v > 80, "taxa de entrega no prazo deve ser > 80%"),

    ("Faturamento total (sanidade)",
     "SELECT ROUND(SUM(price), 2) FROM fct_sales",
     lambda v: v > 10_000_000, "faturamento total deve ser > R$ 10 milhões"),
]


def run_validation() -> dict:
    """Executa todos os checks e retorna um resumo."""
    logger.info("─" * 55)
    logger.info("INICIANDO VALIDAÇÃO DE QUALIDADE")
    logger.info("─" * 55)

    engine = create_engine(f"sqlite:///{DB_PATH}")
    results = {"passed": 0, "failed": 0, "details": []}

    with engine.connect() as conn:
        for name, sql, condition, message in CHECKS:
            value = conn.execute(text(sql)).scalar()
            passed = condition(value)
            status = "✓ PASS" if passed else "✗ FAIL"
            log_fn = logger.info if passed else logger.warning

            log_fn(f"[VALIDATE] {status} | {name}: {value} — {message}")
            results["passed" if passed else "failed"] += 1
            results["details"].append({
                "check": name, "value": value,
                "passed": passed, "message": message,
            })

    total = results["passed"] + results["failed"]
    logger.info(
        f"Validação concluída: {results['passed']}/{total} checks passaram "
        f"| {results['failed']} falhas"
    )
    return results
