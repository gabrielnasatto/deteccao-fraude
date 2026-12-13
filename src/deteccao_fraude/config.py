"""Caminhos do projeto, resolvidos a partir da raiz do repositório."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DADOS_BRUTOS = RAIZ / "data" / "raw"
DADOS_PROCESSADOS = RAIZ / "data" / "processed"
FIGURAS = RAIZ / "reports" / "figures"

BASE_ANALITICA = DADOS_PROCESSADOS / "base_analitica.parquet"
