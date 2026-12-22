# Análise de Vendas com Python

Projeto de estudo desenvolvido como parte do bootcamp **Santander — Dados com Python e IA**, da [DIO](https://www.dio.me/).

O objetivo é construir uma aplicação para exploração e análise de dados de vendas, utilizando Python, pandas, Streamlit e Plotly. O projeto está em desenvolvimento e esta documentação registra somente o estado efetivamente existente nesta fase.

## Estado atual

Concluído nesta fase:

- estrutura inicial do projeto Python;
- configuração do ambiente com UV;
- obtenção local dos arquivos da base pública Brazilian E-Commerce, da Olist;
- exploração dos pedidos, itens, clientes, produtos, categorias e status;
- análise dos relacionamentos entre as tabelas;
- preservação dos pedidos sem itens durante a junção exploratória;
- definição do contrato analítico preliminar para granularidade, categorias, status e receitas;
- geração local preliminar de `data/processed/sales.csv` pelo notebook.

Ainda não implementado:

- pipeline reutilizável em `src/data_pilot/data.py`;
- funções de métricas em `src/data_pilot/metrics.py`;
- painel Streamlit;
- camada de chat;
- testes automatizados;
- validação completa da aplicação ponta a ponta.

O contrato analítico foi definido para orientar a implementação. O pipeline reutilizável, os testes e a confirmação do denominador da taxa de cancelamento ainda estão pendentes.

## Fonte dos dados

A base utilizada nesta etapa é o [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), disponibilizado no Kaggle.

O download deve ser realizado diretamente na página oficial da fonte. Os arquivos brutos devem ser extraídos localmente em `data/raw/`, sem serem versionados neste repositório.

Arquivos utilizados pelo notebook:

- `olist_orders_dataset.csv` — pedidos, clientes, status e datas;
- `olist_order_items_dataset.csv` — itens, produtos, preços e fretes;
- `olist_customers_dataset.csv` — identificação do cliente;
- `olist_products_dataset.csv` — produtos e categorias;
- `product_category_name_translation.csv` — tradução das categorias.

Os demais arquivos disponíveis no dataset não são necessários para a exploração atual.

### Licença e atribuição

A página do Kaggle informa a licença [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Antes de qualquer redistribuição de dados, a licença e a versão utilizada devem ser reconferidas na fonte oficial.

Este projeto deve manter a atribuição à Olist, o link da fonte, o link da licença e a indicação das transformações realizadas. A finalidade registrada para este projeto é estudo e portfólio, sem exploração comercial.

Os arquivos brutos e o `sales.csv` derivado permanecem fora do versionamento nesta fase. O repositório publica o código, o notebook e a documentação necessários para reproduzir a geração local da base de estudos.

## Ambiente

O projeto utiliza [UV](https://docs.astral.sh/uv/) para gerenciar o ambiente e as dependências.

Para sincronizar o ambiente:

```bash
uv sync
```

Para verificar o ambiente e a importação do pacote:

```bash
bash scripts/check_env.sh
```

Para executar a coleta de testes:

```bash
uv run pytest --collect-only -q
```

Nesta fase, a coleta informa que ainda não existem testes implementados.

## Contrato analítico definido

- A base principal será mantida em uma linha por item.
- Métricas de pedidos usarão `order_id` distinto; métricas de clientes usarão `customer_unique_id` distinto.
- O filtro de categoria exibirá somente os itens da categoria selecionada, mesmo quando o pedido possuir itens de outras categorias.
- Somente `delivered` representa venda concluída.
- Somente `canceled` representa cancelamento confirmado.
- `unavailable` será tratado como exceção operacional própria.
- `created`, `approved`, `processing`, `invoiced` e `shipped` serão analisados como etapas do fluxo da venda.
- Serão calculadas separadamente a receita de itens (`price`), a receita de frete (`freight_value`) e a receita composta (`price + freight_value`).

Essas regras foram definidas como contrato de produto, mas ainda precisam ser implementadas no pipeline e cobertas por testes.

## Escopo do painel previsto

O painel será uma interface visual mínima e interativa, não apenas uma tela decorativa para o chat. O escopo planejado inclui:

- cards de receita de itens, frete e receita composta;
- pedidos distintos, clientes distintos e ticket médio;
- métrica própria para pedidos `unavailable`;
- filtro de categoria aplicado somente aos itens da categoria selecionada;
- filtro de status com seleção única, inicialmente em `delivered`;
- gráfico mensal da receita composta;
- distribuição dos pedidos por status.

O dashboard e o chat serão interfaces separadas e utilizarão as mesmas funções de métricas em Python. O painel ainda não foi implementado; esta seção registra o escopo aprovado para a próxima etapa.

## Estrutura atual

```text
Projeto_Final/
├── data/
│   ├── raw/                  arquivos originais locais
│   └── processed/            artefatos derivados locais
├── notebooks/
│   ├── 01_exploracao_olist.ipynb
│   └── 02_analise_status_metricas_olist.ipynb
├── scripts/
│   └── check_env.sh
├── src/
│   └── data_pilot/
│       └── __init__.py
├── tests/
├── .env.example
├── pyproject.toml
└── uv.lock
```

## Notebook exploratório

O notebook `notebooks/01_exploracao_olist.ipynb` registra a investigação da base e contém as análises realizadas nesta etapa, incluindo:

- inventário dos arquivos;
- status dos pedidos;
- cobertura dos relacionamentos;
- pedidos sem itens;
- categorias ausentes ou sem tradução;
- período dos pedidos;
- preços, fretes e categorias;
- proposta de contrato para `sales.csv`;
- criação exploratória do dataset unificado;
- geração preliminar do arquivo derivado.

A lógica de negócio ainda será extraída do notebook para módulos Python reutilizáveis, evitando duplicação entre análise, painel e chat.

O notebook `notebooks/02_analise_status_metricas_olist.ipynb` foi criado para analisar exclusivamente o `data/processed/sales.csv` gerado pelo notebook 01. Ele organiza, célula a célula, as orientações Markdown e as células de implementação da validação dos status, das três receitas, do filtro por categoria, da exceção `unavailable`, da composição dos pedidos e das alternativas para a taxa de cancelamento. As células de código permanecem vazias para serem implementadas durante o estudo.

### Como reproduzir a base de estudos nesta fase

1. Baixe o dataset diretamente do [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
2. Extraia os arquivos em `data/raw/`.
3. Confirme que os cinco arquivos listados na seção [Fonte dos dados](#fonte-dos-dados) estão presentes.
4. Sincronize o ambiente:

   ```bash
   uv sync
   ```

5. Abra o notebook com o ambiente do projeto:

   ```bash
   uv run jupyter lab
   ```

6. Execute as células do notebook `01_exploracao_olist.ipynb` em ordem para gerar o `sales.csv` preliminar.
7. Abra e execute as células do notebook `02_analise_status_metricas_olist.ipynb` em ordem para analisar o arquivo gerado.

Na etapa atual, o notebook parte dos pedidos, realiza junções à esquerda com itens, clientes, produtos e tradução de categorias, preserva pedidos sem itens e grava uma versão preliminar em `data/processed/sales.csv` usando `;` como separador e vírgula como separador decimal.

Esse procedimento ainda é exploratório. A geração oficial e reproduzível será transferida posteriormente para `src/data_pilot/data.py`, após a aprovação do contrato do `sales.csv`.

### Evidências observadas nesta fase

Na execução registrada do notebook e na conferência local dos arquivos foram observados:

- 99.441 pedidos distintos;
- 112.650 linhas de itens;
- 164 pedidos cancelados sem linha de item;
- 99.441 pedidos preservados no dataset unificado;
- 775 linhas sem item no `sales.csv` preliminar.

Esses números documentam a exploração atual. Eles não representam ainda métricas finais da aplicação.

## Próximas etapas

1. confirmar o denominador da taxa de cancelamento;
2. continuar a validação exploratória das regras no notebook;
3. implementar o pipeline reutilizável;
4. criar os testes de dados e métricas;
5. implementar o painel mínimo interativo conforme o escopo definido;
6. implementar o chat e suas ferramentas;
7. validar a consistência entre as diferentes interfaces;
8. atualizar esta documentação com instruções de execução comprovadas;
9. avaliar a publicação dos dados derivados conforme a licença aplicável.

## Observação sobre o estágio do projeto

Este repositório ainda não representa uma aplicação final pronta para entrega. Os resultados registrados até aqui correspondem à configuração do ambiente e à exploração local da base. Cada etapa futura será documentada somente após sua implementação e validação correspondente.
