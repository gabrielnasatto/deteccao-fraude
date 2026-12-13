"""Dados sintéticos mínimos com o mesmo esquema dos CSVs reais.

Os dados do curso não estão no repositório, então os testes (e o CI) usam esta amostra.
"""

import pandas as pd
import pytest


@pytest.fixture
def tabelas() -> dict[str, pd.DataFrame]:
    ids = [1, 2, 3, 4, 5]
    transacoes = pd.DataFrame(
        {
            "id_transacao": ids,
            "data_compra": pd.to_datetime(
                [
                    "2020-03-02 02:10:00",  # segunda, madrugada
                    "2020-03-03 14:00:00",
                    "2020-03-04 23:59:00",
                    "2020-03-07 04:59:00",  # sábado, madrugada
                    "2020-03-08 05:00:00",  # domingo, fora da madrugada
                ]
            ),
            "valor_compra": [5.0, 10.0, 260.0, 500.0, 42.0],
            "pais": ["BR", "AR", None, "BR", "UY"],
            "produto": list("abcde"),
            "categoria_produto": ["c1", "c2", "c1", "c2", "c1"],
            "entrega_doc_1": [1, 0, 1, 1, 1],
            "entrega_doc_2": [None, "Y", "N", None, "Y"],
            "entrega_doc_3": ["Y", "N", "Y", "N", "Y"],
            "canal_venda": ["web"] * 5,
            "is_teste": [0, 0, 0, 0, 1],
            "versao_api": ["v1"] * 5,
        }
    )
    comportamentais = pd.DataFrame(
        {
            "id_transacao": ids,
            **{
                f"score_{i}": [1.0, None if i == 2 else 2.0, 3.0, 4.0, 5.0] for i in (1, 2, 4, 5, 7)
            },
        }
    )
    financeiros = pd.DataFrame(
        {
            "id_transacao": ids,
            **{f"score_{i}": [1.0, None if i == 3 else 2.0, 3.0, 4.0, 5.0] for i in (3, 6, 9, 10)},
        }
    )
    modelo = pd.DataFrame(
        {
            "id_transacao": ids,
            "score_8": [0.1, 0.2, 0.3, 0.4, 0.5],
            "score_fraude_modelo": [10, 90, 95, 40, 50],
            "fraude": [0, 1, 1, 0, 0],
        }
    )
    dim_paises = pd.DataFrame(
        {
            "sigla_pais": ["BR", "AR", "UY"],
            "regiao": ["América do Sul"] * 3,
        }
    )
    dim_categorias = pd.DataFrame(
        {
            "id_categoria": ["c1", "c2"],
            "departamento": ["Moda", "Casa"],
            "nivel_risco_categoria": ["baixo", "alto"],
        }
    )
    return {
        "transacoes": transacoes,
        "scores_comportamentais": comportamentais,
        "scores_financeiros": financeiros,
        "scores_modelo": modelo,
        "dim_paises": dim_paises,
        "dim_categorias": dim_categorias,
    }
