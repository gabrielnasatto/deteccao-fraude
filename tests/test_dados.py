import pandas as pd
import pytest

from deteccao_fraude import dados


def test_montar_base_remove_transacoes_de_teste(tabelas):
    base = dados.montar_base(tabelas)
    assert len(base) == 4
    assert 5 not in base["id_transacao"].to_numpy()


def test_montar_base_falha_com_id_duplicado(tabelas):
    duplicado = tabelas["scores_modelo"].iloc[[0]]
    tabelas["scores_modelo"] = pd.concat([tabelas["scores_modelo"], duplicado])
    with pytest.raises(pd.errors.MergeError):
        dados.montar_base(tabelas)


def test_limpar_padroniza_documentos_e_pais(tabelas):
    base = dados.limpar(dados.montar_base(tabelas))
    assert base["doc_3_entregue"].tolist() == [1, 0, 1, 0]
    assert base["doc_2_status"].astype(str).tolist() == [
        "não solicitado",
        "aprovado",
        "recusado",
        "não solicitado",
    ]
    assert base.loc[2, "pais"] == "Desconhecido"


def test_limpar_nao_imputa_scores(tabelas):
    base = dados.limpar(dados.montar_base(tabelas))
    assert base["score_2"].isna().sum() == 1


def test_features_de_tempo_e_documentacao(tabelas):
    base = dados.criar_features(dados.limpar(dados.montar_base(tabelas)))
    assert base["madrugada"].tolist() == [1, 0, 0, 1]
    assert base["dia_semana"].astype(str).tolist() == ["seg", "ter", "qua", "sáb"]
    # pendente = doc 1 não entregue OU doc 2 recusado
    assert base["doc_pendente"].tolist() == [0, 1, 1, 0]
    assert base["scores_2_3_ausentes"].tolist() == [0, 1, 0, 0]


def test_faixa_valor_usa_limite_inferior_fechado(tabelas):
    base = dados.criar_features(dados.limpar(dados.montar_base(tabelas)))
    # 10 entra em R$10–25 e 500 em R$500+, como no SQL (valor < 10, valor < 25 ...)
    assert base["faixa_valor"].astype(str).tolist() == [
        "< R$10",
        "R$10–25",
        "R$250–500",
        "R$500+",
    ]


def test_agrupar_paises_junta_os_pequenos():
    pais = pd.Series(["BR"] * 5 + ["AR"] * 2 + ["Desconhecido"])
    grupo = dados.agrupar_paises(pais, volume_minimo=3)
    assert grupo.tolist() == ["BR"] * 5 + ["Outros"] * 2 + ["Desconhecido"]


def test_enriquecer_nao_muda_numero_de_linhas(tabelas):
    base = dados.criar_features(dados.limpar(dados.montar_base(tabelas)))
    final = dados.enriquecer(base, tabelas)
    assert len(final) == len(base)
    assert final.loc[0, "departamento"] == "Moda"


def test_pipeline_lendo_csvs(tabelas, tmp_path):
    for nome, arquivo in dados.ARQUIVOS.items():
        tabelas[nome].to_csv(tmp_path / arquivo, index=False)
    base = dados.pipeline(tmp_path)
    assert list(base.columns) == dados.COLUNAS_FINAIS
    assert len(base) == 4
