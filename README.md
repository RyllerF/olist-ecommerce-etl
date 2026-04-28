# ETL — Brazilian E-Commerce Public Dataset by Olist

Pipeline ETL construído em Python para processar o dataset público de e-commerce da Olist, disponível no [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

O projeto transforma 9 arquivos CSV brutos em um banco de dados analítico SQLite estruturado em camadas **Raw → Staging → Mart**, pronto para consultas SQL e análises de negócio.

---

## Arquitetura do pipeline

```
python src/pipeline.py
         │
         ├── 1. Extract   → lê os 9 CSVs brutos
         ├── 2. Staging   → limpeza, tipagem e deduplicação
         ├── 3. Mart      → dimensões e tabela fato analítica
         ├── 4. Load      → grava no SQLite + cria índices
         └── 5. Validate  → 11 checks automáticos de qualidade
```

### Tabelas geradas em `data/olist_etl.db`

| Tabela | Tipo | Linhas |
|---|---|---|
| `fct_sales` | Fato principal | ~112.650 |
| `dim_customers` | Dimensão clientes | ~99.441 |
| `dim_products` | Dimensão produtos | ~32.951 |
| `dim_sellers` | Dimensão vendedores | ~3.095 |
| `orders`, `order_items`, `payments`, `reviews`, ... | Staging | — |

### Métricas calculadas em `fct_sales`

- `item_total_value` — preço + frete por item
- `delivery_days` — dias entre compra e entrega
- `estimated_days` — prazo estimado em dias
- `on_time_delivery` — flag: entregue dentro do prazo
- `purchase_year_month` — coluna de calendário para análise temporal
- `review_score` — nota média do pedido

---

## Estrutura do projeto

```
├── src/
│   ├── config.py       # caminhos e parâmetros centralizados
│   ├── extract.py      # leitura dos CSVs
│   ├── transform.py    # staging e construção do mart
│   ├── load.py         # carga no SQLite
│   ├── validate.py     # checks de qualidade de dados
│   └── pipeline.py     # orquestrador (ponto de entrada)
├── data/               # banco SQLite gerado (não versionado)
├── logs/               # logs de execução (não versionados)
├── notebooks/
│   └── eda_olist.ipynb # análise exploratória completa
└── requirements.txt
```

---

## Análise Exploratória (EDA)

Com o banco gerado pelo pipeline, o notebook [`notebooks/eda_olist.ipynb`](notebooks/eda_olist.ipynb) responde 6 perguntas de negócio com visualizações:

| # | Análise | Pergunta respondida |
|---|---|---|
| 1 | Visão geral | Qual o volume e perfil geral dos pedidos? |
| 2 | Faturamento | Como evoluiu a receita mês a mês? |
| 3 | Logística | Quais estados têm pior desempenho de entrega? |
| 4 | Categorias | Quais categorias lideram em receita e volume? |
| 5 | Satisfação | Tempo de entrega impacta a nota do cliente? |
| 6 | Pareto | Quantos vendedores concentram 80% do faturamento? |

---

## Como executar

### 1. Pré-requisitos

- Python 3.10+
- Dataset do Olist extraído na pasta `archive (1)/`  
  Download: [kaggle.com/datasets/olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

### 3. Rodar o pipeline

```bash
python src/pipeline.py
```

O banco `data/olist_etl.db` será gerado automaticamente. O pipeline é **idempotente** — pode ser executado múltiplas vezes sem duplicar dados.

---

## Resultado esperado

```
PIPELINE FINALIZADO em ~25s
Checks: 11 passaram | 0 falharam

Faturamento total:        R$ 13.591.643,70
Taxa de entrega no prazo: 92.1%
Pedidos únicos:           98.666
```

---

## Tecnologias utilizadas

| Tecnologia | Uso |
|---|---|
| Python 3.13 | linguagem principal |
| pandas | manipulação e transformação dos dados |
| SQLAlchemy | abstração do banco de dados |
| SQLite | banco analítico local |
| loguru | logging estruturado com rotação de arquivo |

---

## Dataset

- **Fonte:** [Olist Brazilian E-Commerce — Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
- **Período:** 2016–2018
- **Tabelas originais:** 9 CSVs (~100k pedidos)
- **Licença:** CC BY-NC-SA 4.0
