"""Métricas usadas na análise, implementadas só com pandas/numpy."""

import numpy as np
import pandas as pd


def taxa_por(df: pd.DataFrame, coluna: str | list[str], alvo: str = "fraude") -> pd.DataFrame:
    """Taxa de fraude, volume e participação por grupo.

    Comparar contagem de fraudes entre grupos de tamanhos diferentes engana:
    o grupo maior sempre "tem mais fraude". Por isso a métrica principal é a taxa.
    """
    tabela = df.groupby(coluna, observed=True)[alvo].agg(compras="size", fraudes="sum", taxa="mean")
    tabela["pct_compras"] = tabela["compras"] / tabela["compras"].sum()
    tabela["pct_fraudes"] = tabela["fraudes"] / tabela["fraudes"].sum()
    return tabela


def auc(score: pd.Series, y: pd.Series) -> float:
    """AUC pela estatística de Mann-Whitney: a chance de uma fraude ter score maior
    que uma compra legítima. 0,5 = sem poder; abaixo de 0,5 = relação invertida.
    Linhas com score nulo são ignoradas.
    """
    m = score.notna()
    s, y = score[m], y[m].astype(bool)
    n1, n0 = y.sum(), (~y).sum()
    if n1 == 0 or n0 == 0:
        raise ValueError("É preciso ter as duas classes para calcular a AUC.")
    postos = s.rank()  # empates recebem o posto médio
    return float((postos[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def tabela_limiares(score: pd.Series, y: pd.Series, limiares) -> pd.DataFrame:
    """Para cada limiar (alerta se score >= limiar): % de compras alertadas,
    precisão (fraudes entre os alertas) e recall (fraudes capturadas)."""
    y = np.asarray(y, dtype=bool)
    score = np.asarray(score)
    linhas = []
    for limiar in limiares:
        alerta = score >= limiar
        n_alertas = alerta.sum()
        acertos = (alerta & y).sum()
        linhas.append(
            {
                "limiar": limiar,
                "pct_alertadas": n_alertas / len(y),
                "precisao": acertos / n_alertas if n_alertas else np.nan,
                "recall": acertos / y.sum(),
            }
        )
    return pd.DataFrame(linhas).set_index("limiar")
