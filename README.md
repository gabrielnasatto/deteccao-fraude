# Detecção de fraude em e-commerce

[![CI](https://github.com/gabrielnasatto/deteccao-fraude/actions/workflows/ci.yml/badge.svg)](https://github.com/gabrielnasatto/deteccao-fraude/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

Estudo de caso de fraude em compras online, desenvolvido ao longo da pós-graduação em Data Science + IA (UNIPDS). Cada etapa aborda o mesmo problema com uma ferramenta diferente.

![Taxa de fraude por combinação de documentos](reports/figures/05_fraude_por_documentos.png)

## Em resumo

- **O problema:** 7.500 fraudes (5% das compras) somam R$ 547 mil, ou 8,4% do valor vendido.
- **O sinal mais forte é a documentação.** Com documentação completa, a taxa de fraude cai para 1,6% em 66% das compras. Com documento 1 ausente e documento 2 recusado, sobe para 36%.
- **O score atual não sustenta uma regra boa.** O corte em uso alerta metade das compras com 7,9% de acerto, e nenhum limiar passa de 32% de precisão.
- **Há sinal não aproveitado:** quatro dos dez scores anonimizados separam fraude com relação invertida (score menor = mais risco).
- **Recomendação:** revisão manual de valor alto com documento pendente e de score ≥ 88 (11% das compras, 59% do valor fraudado), e retreino do modelo com as variáveis novas.

## Contexto

Base de 150 mil compras de março e abril de 2020, com 5% de fraude. A empresa já usa um modelo que atribui um score de fraude a cada compra. O objetivo é entender o que diferencia uma compra fraudulenta de uma legítima e indicar ao time de risco onde investir: regras, revisão manual ou um novo modelo.

## Etapas

| Etapa | Ferramentas | Status |
|---|---|---|
| [1. SQL: base de modelagem e fatores de risco](#1-sql-base-de-modelagem-e-fatores-de-risco) | SQL, DuckDB | Concluída |
| [2. Python: limpeza e análise exploratória](#2-python-limpeza-e-análise-exploratória) | pandas, Matplotlib, Seaborn, pytest | Concluída |
| 3. Modelagem | scikit-learn | Próxima |

---

## 1. SQL: base de modelagem e fatores de risco

Construção de uma base de modelagem a partir de seis tabelas cruas, identificação dos fatores de risco e avaliação do score de fraude em uso.

| Arquivo | Conteúdo |
|---|---|
| [`sql/00_carregar_dados.sql`](sql/00_carregar_dados.sql) | Carga dos 6 CSVs e perfil das colunas. Identifica 200 transações de teste e a mesma informação (documento entregue) gravada em três formatos. |
| [`sql/01_abt.sql`](sql/01_abt.sql) | Construção da `abt_fraude`: JOIN 1:1 por `id_transacao` entre transações e scores, com exclusão das transações de teste. São 150.000 linhas e 20 colunas, com as verificações de aceite. |
| [`sql/02_analises.sql`](sql/02_analises.sql) | Taxa de fraude por valor, documentação, horário, país, categoria e canal, e avaliação do score atual por decil. |
| [`reports/recomendacoes.md`](reports/recomendacoes.md) | Análise detalhada e recomendações para o time de risco. |

### Resultados

| Achado | Número |
|---|---|
| A fraude pesa mais no valor do que na quantidade | 5% das transações, 8,4% do valor (R$ 547 mil) |
| Documento recusado é o sinal mais forte | 22% de fraude, contra 5% na média |
| Compras acima de R$ 250 concentram o prejuízo | 2,6% das compras, 49% do valor fraudado |
| O score atual não ordena o risco | A faixa abaixo de 30 tem mais fraude que as faixas intermediárias |
| O corte atual do modelo é pouco preciso | Alerta 48% das compras, com 7,9% de acerto |

Canal de venda e classificação de risco das categorias não apresentam diferença relevante na taxa de fraude.

**Recomendação:** revisão manual das compras acima de R$ 250 com documentação pendente e das compras com score acima de 88. O critério cobre 11% das transações e 59% do valor fraudado. Em paralelo, retreino do modelo com documentação, valor e horário como variáveis.

![Taxa de fraude por decil do score](reports/figures/03_score_por_decil.png)

### SQL utilizado

- `CREATE TABLE AS` com `read_csv_auto` na carga, e `INNER JOIN` 1:1 na montagem da base
- CTEs para organizar as análises em etapas
- Agregação condicional com `FILTER` e `CASE WHEN`
- Window functions: `NTILE` para os decis do score, `RANK` no cálculo da AUC e `SUM() OVER ()` para percentuais do total
- `HAVING` com volume mínimo na comparação entre segmentos
- Validação da tabela final: contagem de linhas, colunas e duplicidade de chave

---

## 2. Python: limpeza e análise exploratória

A base da etapa 1 foi refeita em pandas, com testes que confirmam que os números batem com o SQL. A análise vai além da etapa 1 em quatro pontos: combinação dos documentos, valor × documentação, poder dos 10 scores anonimizados e escolha do limiar do score atual.

| Arquivo | Conteúdo |
|---|---|
| [`notebooks/01_limpeza_e_preparacao.ipynb`](notebooks/01_limpeza_e_preparacao.ipynb) | Grão das tabelas, junção com `validate="one_to_one"`, diagnóstico de nulos e formatos, limpeza, 9 variáveis novas e exportação em Parquet. |
| [`notebooks/02_analise_exploratoria.ipynb`](notebooks/02_analise_exploratoria.ipynb) | Taxa de fraude por documentação, valor, tempo, país e categoria; AUC individual dos scores; curva de precisão e recall do score atual. |
| [`src/deteccao_fraude/`](src/deteccao_fraude) | Código reutilizável: pipeline de dados (`dados.py`), métricas (`metricas.py`) e estilo dos gráficos (`graficos.py`). |
| [`tests/`](tests) | 15 testes com dados sintéticos: junção, limpeza, variáveis e métricas. |

### Resultados

| Achado | Número |
|---|---|
| Existe um segmento seguro | Doc 1 entregue e doc 2 não solicitado: 66% das compras, 1,6% de fraude |
| A combinação de documentos define o risco | Doc 1 ausente + doc 2 recusado: 36% de fraude (7× a média) |
| Valor e documentação se somam | Documento pendente acima de R$ 500: 43% de fraude; com documentação ok, a taxa fica abaixo de 8% em todas as faixas |
| O documento 3 também separa | 7,6% de fraude sem o documento, contra 2,9% com ele |
| Quatro scores anonimizados têm sinal, todos invertidos | Scores 6, 9, 10 e 4: AUC orientada de 0,62 a 0,68 (modelo atual: 0,73) |
| A ausência do score é informativa | Scores 4/10 nulos: 7,9% de fraude; scores 2/3 nulos: 6,4% |
| Sem sinal | Score 8 (AUC 0,50), dia da semana e risco cadastrado da categoria |
| O limiar do score não resolve sozinho | Precisão máxima de 32%; no corte 88, recall de 44% |

<p>
  <img src="reports/figures/07_poder_dos_scores.png" width="49%" alt="Poder de separação dos scores">
  <img src="reports/figures/08_limiar_score_modelo.png" width="49%" alt="Precisão e recall por limiar">
</p>

### Decisões de tratamento

- **Nulo do documento 2 não é dado faltante:** significa "não solicitado" e virou uma terceira categoria.
- **Scores nulos não foram imputados.** A ausência tem relação com fraude, então ela virou indicador. A imputação fica para a modelagem, calculada só no treino para evitar vazamento.
- **Valores extremos foram mantidos:** é nas compras de valor alto que está o prejuízo.
- **Países com menos de 1.000 compras viraram "Outros"**, porque taxa de grupo pequeno é instável.

### Python utilizado

- `merge` com `validate` (1:1 e muitos-para-um) e verificação do número de linhas após cada junção
- Tipos `Categorical` e exportação em Parquet
- `groupby` com `observed=True`, `pd.cut` em faixas e `unstack` para matrizes de taxa
- AUC calculada pela estatística de Mann-Whitney com `rank`, sem scikit-learn
- Correlação de Spearman, por causa das caudas longas dos scores
- Pacote em `src/`, testes com `pytest` e fixtures sintéticas, lint com Ruff e CI no GitHub Actions

---

## Como executar

Coloque os 6 CSVs em `data/raw/` (ver [`data/README.md`](data/README.md)).

**Etapa 1 (SQL):** requer o [DuckDB](https://duckdb.org/docs/installation/).

```bash
duckdb fraude.duckdb < sql/00_carregar_dados.sql
duckdb fraude.duckdb < sql/01_abt.sql
duckdb fraude.duckdb < sql/02_analises.sql

# gráficos 01 a 04 (opcional)
uv run --with duckdb python scripts/gerar_graficos.py fraude.duckdb
```

**Etapa 2 (Python):** requer o [uv](https://docs.astral.sh/uv/getting-started/installation/), que instala o Python 3.12 e as versões exatas do `uv.lock`.

```bash
uv sync                                    # cria o ambiente
uv run python -m deteccao_fraude.dados     # gera data/processed/base_analitica.parquet
uv run jupyter nbconvert --execute --to notebook --inplace notebooks/*.ipynb   # reexecuta os notebooks
```

**Qualidade do código** (o mesmo que o CI roda a cada push):

```bash
uv run ruff check && uv run ruff format --check
uv run pytest
```

## Dados

Os arquivos de dados não estão versionados porque são material do curso. A descrição de cada arquivo está em [`data/README.md`](data/README.md).

## Estrutura

```
sql/                    consultas da etapa 1
notebooks/              notebooks da etapa 2, numerados na ordem de execução
src/deteccao_fraude/    código reutilizável (pipeline de dados, métricas, gráficos)
tests/                  testes automatizados com dados sintéticos
scripts/                geração dos gráficos da etapa 1
data/
  raw/                  dados originais, nunca alterados (fora do repositório)
  processed/            dados gerados pelo código (fora do repositório)
reports/
  recomendacoes.md      recomendações para o time de risco
  figures/              gráficos
.github/workflows/      CI: lint e testes a cada push
pyproject.toml, uv.lock dependências com versões travadas
```

---

Gabriel Henrique Nasatto · [LinkedIn](https://www.linkedin.com/in/gabrielnasatto/)
