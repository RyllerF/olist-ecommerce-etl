"""
EXTRACT — Camada de extração dos dados brutos.

Responsabilidade única: ler os CSVs originais e retorná-los como DataFrames.
Nenhuma transformação é feita aqui.
"""

import pandas as pd
from loguru import logger
from config import RAW_FILES, LOG_DIR

LOG_DIR.mkdir(parents=True, exist_ok=True)
logger.add(LOG_DIR / "etl.log", rotation="10 MB", level="INFO")


def load_csv(name: str, **kwargs) -> pd.DataFrame:
    """Carrega um CSV pelo nome mapeado em config.RAW_FILES."""
    path = RAW_FILES[name]
    if not path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")

    df = pd.read_csv(path, **kwargs)
    logger.info(f"[EXTRACT] {name:15s} → {len(df):>8,} linhas | {df.shape[1]} colunas")
    return df


def extract_all() -> dict[str, pd.DataFrame]:
    """
    Carrega todos os datasets do Olist de uma vez.
    Retorna dicionário: nome → DataFrame.
    """
    logger.info("=" * 55)
    logger.info("INICIANDO EXTRAÇÃO")
    logger.info("=" * 55)

    datasets = {}
    for name in RAW_FILES:
        datasets[name] = load_csv(name)

    logger.info(f"Extração concluída — {len(datasets)} tabelas carregadas.")
    return datasets
