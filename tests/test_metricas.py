import numpy as np
import pandas as pd
import pytest

from deteccao_fraude.metricas import auc, tabela_limiares, taxa_por


def test_auc_score_perfeito_e_invertido():
    y = pd.Series([0, 0, 1, 1])
    assert auc(pd.Series([1, 2, 3, 4]), y) == 1.0
    assert auc(pd.Series([4, 3, 2, 1]), y) == 0.0


def test_auc_score_constante_vale_meio():
    assert auc(pd.Series([7, 7, 7, 7]), pd.Series([0, 1, 0, 1])) == 0.5


def test_auc_ignora_nulos():
    y = pd.Series([0, 0, 1, 1, 1])
    assert auc(pd.Series([1, 2, 3, 4, np.nan]), y) == 1.0


def test_auc_exige_duas_classes():
    with pytest.raises(ValueError):
        auc(pd.Series([1, 2]), pd.Series([0, 0]))


def test_tabela_limiares_precisao_e_recall():
    score = [10, 60, 70, 90]
    y = [0, 0, 1, 1]
    t = tabela_limiares(score, y, [50, 80, 100])
    assert t.loc[50].tolist() == [0.75, 2 / 3, 1.0]
    assert t.loc[80].tolist() == [0.25, 1.0, 0.5]
    assert np.isnan(t.loc[100, "precisao"])  # nenhum alerta


def test_taxa_por_grupo():
    df = pd.DataFrame({"g": ["a", "a", "b", "b"], "fraude": [1, 0, 0, 0]})
    t = taxa_por(df, "g")
    assert t.loc["a", "taxa"] == 0.5
    assert t["pct_fraudes"].sum() == 1.0
