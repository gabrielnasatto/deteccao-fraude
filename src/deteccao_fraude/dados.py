"""Leitura, junção, limpeza e criação de variáveis.

Pipeline: carregar_brutos -> montar_base -> limpar -> criar_features -> enriquecer.
Uso pela linha de comando (gera data/processed/base_analitica.parquet):

    uv run python -m deteccao_fraude.dados
"""

from pathlib import Path

import numpy as np
import pandas as pd

from deteccao_fraude.config import BASE_ANALITICA, DADOS_BRUTOS

ARQUIVOS = {
    "transacoes": "transacoes.csv",
    "scores_comportamentais": "scores_comportamentais.csv",
    "scores_financeiros": "scores_financeiros.csv",
    "scores_modelo": "scores_modelo.csv",
    "dim_paises": "dim_paises.csv",
    "dim_categorias": "dim_categorias.csv",
}

SCORES = [f"score_{i}" for i in range(1, 11)]

# Mesmas faixas usadas na etapa SQL, para os números serem comparáveis.
FAIXAS_VALOR = [0, 10, 25, 50, 100, 250, 500, np.inf]
ROTULOS_VALOR = ["< R$10", "R$10–25", "R$25–50", "R$50–100", "R$100–250", "R$250–500", "R$500+"]

DIAS_SEMANA = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def carregar_brutos(pasta: Path = DADOS_BRUTOS) -> dict[str, pd.DataFrame]:
    """Lê os 6 CSVs da pasta raw. Os arquivos nunca são alterados."""
    tabelas = {nome: pd.read_csv(pasta / arquivo) for nome, arquivo in ARQUIVOS.items()}
    tabelas["transacoes"]["data_compra"] = pd.to_datetime(tabelas["transacoes"]["data_compra"])
    return tabelas


def montar_base(tabelas: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Junta transações e scores (1:1 por id_transacao) e remove as transações de teste.

    Equivalente em pandas do sql/01_abt.sql. O validate="one_to_one" faz o merge
    falhar se algum id estiver duplicado, em vez de multiplicar linhas em silêncio.
    """
    base = tabelas["transacoes"]
    for nome in ["scores_comportamentais", "scores_financeiros", "scores_modelo"]:
        base = base.merge(tabelas[nome], on="id_transacao", how="inner", validate="one_to_one")

    if len(base) != len(tabelas["transacoes"]):
        raise ValueError("O merge perdeu transações: os ids das tabelas de score não batem.")

    return base.loc[base["is_teste"] == 0].reset_index(drop=True)


def limpar(df: pd.DataFrame) -> pd.DataFrame:
    """Padroniza os documentos e trata os nulos que têm significado de negócio.

    - entrega_doc_1 (1/0) e entrega_doc_3 (Y/N) viram 0/1.
    - entrega_doc_2 tem três estados: aprovado (Y), recusado (N) e não solicitado (nulo).
      O nulo não é dado faltante: o documento só é pedido em parte das compras.
    - pais nulo vira "Desconhecido".
    - Os scores nulos NÃO são preenchidos aqui. A imputação depende da base de treino
      e fica para a etapa de modelagem, para evitar vazamento de informação.
    """
    df = df.copy()
    df["doc_1_entregue"] = df["entrega_doc_1"].astype("int8")
    df["doc_3_entregue"] = df["entrega_doc_3"].map({"Y": 1, "N": 0}).astype("int8")
    df["doc_2_status"] = pd.Categorical(
        df["entrega_doc_2"].map({"Y": "aprovado", "N": "recusado"}).fillna("não solicitado"),
        categories=["não solicitado", "aprovado", "recusado"],
    )
    df["pais"] = df["pais"].fillna("Desconhecido")
    return df


def agrupar_paises(pais: pd.Series, volume_minimo: int = 1_000) -> pd.Series:
    """Mantém os países com pelo menos `volume_minimo` compras e junta o resto em "Outros".

    Países com poucas compras geram taxas instáveis (2 fraudes em 3 compras = 67%).
    """
    contagem = pais.value_counts()
    grandes = contagem[contagem >= volume_minimo].index
    return pais.where(pais.isin(grandes) | (pais == "Desconhecido"), "Outros")


def criar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Cria as variáveis usadas na análise (e candidatas para o modelo)."""
    df = df.copy()
    df["hora"] = df["data_compra"].dt.hour.astype("int8")
    df["dia_semana"] = pd.Categorical(
        df["data_compra"].dt.day_of_week.map(dict(enumerate(DIAS_SEMANA))),
        categories=DIAS_SEMANA,
        ordered=True,
    )
    df["madrugada"] = df["hora"].between(0, 4).astype("int8")
    df["faixa_valor"] = pd.cut(
        df["valor_compra"], bins=FAIXAS_VALOR, labels=ROTULOS_VALOR, right=False
    )
    df["log_valor"] = np.log10(df["valor_compra"])
    df["doc_pendente"] = ((df["doc_1_entregue"] == 0) | (df["doc_2_status"] == "recusado")).astype(
        "int8"
    )
    df["pais_grupo"] = agrupar_paises(df["pais"])
    # Os nulos dos scores aparecem em pares (mesmas linhas), então um indicador por par basta.
    df["scores_2_3_ausentes"] = df["score_2"].isna().astype("int8")
    df["scores_4_10_ausentes"] = df["score_4"].isna().astype("int8")
    return df


def enriquecer(df: pd.DataFrame, tabelas: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Traz departamento/risco da categoria e região do país (relação muitos-para-um)."""
    categorias = tabelas["dim_categorias"][
        ["id_categoria", "departamento", "nivel_risco_categoria"]
    ]
    paises = tabelas["dim_paises"][["sigla_pais", "regiao"]]
    n = len(df)
    df = df.merge(
        categorias,
        left_on="categoria_produto",
        right_on="id_categoria",
        how="left",
        validate="many_to_one",
    ).drop(columns="id_categoria")
    df = df.merge(
        paises, left_on="pais", right_on="sigla_pais", how="left", validate="many_to_one"
    ).drop(columns="sigla_pais")
    assert len(df) == n, "Um merge com dimensão não pode mudar o número de linhas."
    return df


COLUNAS_FINAIS = [
    "id_transacao",
    "data_compra",
    "hora",
    "dia_semana",
    "madrugada",
    "valor_compra",
    "log_valor",
    "faixa_valor",
    "pais",
    "pais_grupo",
    "regiao",
    "produto",
    "categoria_produto",
    "departamento",
    "nivel_risco_categoria",
    "doc_1_entregue",
    "doc_2_status",
    "doc_3_entregue",
    "doc_pendente",
    *SCORES,
    "scores_2_3_ausentes",
    "scores_4_10_ausentes",
    "score_fraude_modelo",
    "fraude",
]


def pipeline(pasta: Path = DADOS_BRUTOS) -> pd.DataFrame:
    """Executa todas as etapas e devolve a base analítica."""
    tabelas = carregar_brutos(pasta)
    base = montar_base(tabelas)
    base = enriquecer(criar_features(limpar(base)), tabelas)
    return base[COLUNAS_FINAIS]


if __name__ == "__main__":
    base = pipeline()
    BASE_ANALITICA.parent.mkdir(parents=True, exist_ok=True)
    base.to_parquet(BASE_ANALITICA, index=False)
    print(f"{len(base):,} linhas x {base.shape[1]} colunas -> {BASE_ANALITICA}")
