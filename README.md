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
- autenticação simulada no Streamlit, com estado de sessão, perfis fictícios e tela de login alinhada ao protótipo visual.
- pipeline inicial em `src/data_pilot/data.py` para leitura, validação e padronização dos status;
- testes focados do pipeline de dados.
- funções reutilizáveis de métricas em `src/data_pilot/metrics.py` e testes de negócio.
- Dashboard administrativo com filtros, cards e gráficos baseado nas métricas reais.

Ainda não implementado:

- camada de chat;
- validação completa da aplicação ponta a ponta.

O contrato analítico foi definido para orientar a implementação. O painel, o chat e a validação ponta a ponta ainda estão pendentes; o denominador da taxa de cancelamento foi confirmado como todos os pedidos.

### Checkpoint atual — login simulado

O login simulado foi implementado usando dados fictícios em `data/mock_users.json` e estado de sessão do Streamlit. A tela segue a composição do protótipo: fundo em gradiente, cartão central, marca `DP`, campos de acesso, botão principal e aviso de ambiente simulado. O usuário não escolhe o perfil na tela: após a autenticação, o perfil e suas permissões são obtidos da credencial válida e controlam a navegação do shell interno. Esse mecanismo é apenas didático e não representa autenticação de produção.

O checkpoint validado inclui:

1. estudar `st.session_state`;
2. implementar o login simulado;
3. validar credencial inválida, credencial válida, perfil associado e saída da sessão.

O shell interno do administrador foi iniciado com sidebar, cabeçalho, perfil, logout e navegação para as três áreas do protótipo. A tela de login também recebeu correção visual de largura e espaçamento para desktop e mobile. Dashboard, métricas, chat e o conteúdo da análise cruzada continuam pendentes; nenhuma métrica fictícia foi inserida.

### Checkpoint atual — pipeline inicial de dados

`src/data_pilot/data.py` lê `data/processed/sales_clean.csv` com a convenção `;`/`,` e valida as 17 colunas do contrato. O carregamento preserva o status recebido em `status_pedido_original`, normaliza os status conhecidos e classifica valores nulos, vazios ou não reconhecidos como `status_desconhecido`, sem remover pedidos ou convertê-los em cancelamento. A validação local carregou 113.425 linhas e 99.441 pedidos distintos do artefato publicado.

### Checkpoint atual — métricas reutilizáveis

`src/data_pilot/metrics.py` fornece receita de itens, frete e total, pedidos e clientes distintos, ticket médio, pedidos indisponíveis, taxa de cancelamento, distribuição por status, receita mensal e um resumo para os cards do dashboard. O recorte padrão é `entregue`; o cancelamento usa todos os pedidos no denominador e somente `cancelado` no numerador. Os testes focados e a suíte completa atual têm 11 testes aprovados.

### Checkpoint atual — Dashboard administrativo

O Dashboard foi conectado ao shell interno e reproduz a estrutura principal do protótipo: filtros de status e categoria, cards de receita composta, pedidos, ticket médio e exceções, indicadores complementares de receita de itens/frete e clientes, gráfico de receita mensal e distribuição de pedidos por status. Os valores vêm de `data.py` e `metrics.py`; não são números fixos do protótipo. A jornada administrativa, a troca para `Todos os status` e os dois gráficos são cobertas por regressão Streamlit.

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

Os arquivos brutos e o `sales.csv` de rastreabilidade permanecem fora do versionamento. Para permitir a execução imediata e a reprodutibilidade da aplicação, somente o `data/processed/sales_clean.csv` será publicado. A procedência e as transformações estão documentadas em [`data/LICENSE.md`](data/LICENSE.md).

### Reprodutibilidade da base publicada

O `sales_clean.csv` é uma adaptação derivada dos cinco arquivos originais listados acima. Para reproduzir o processo completo:

1. Baixe a versão utilizada diretamente do [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
2. Extraia os arquivos em `data/raw/`.
3. Execute o notebook `01_exploracao_olist.ipynb` para reconstruir o `sales.csv` de rastreabilidade.
4. Execute o notebook `02_analise_status_metricas_olist.ipynb` para aplicar o de/para, gerar as estatísticas e reconstruir o `sales_clean.csv`.
5. Compare o arquivo regenerado com o `sales_clean.csv` publicado, considerando a versão dos arquivos de origem e as transformações documentadas.

O arquivo publicado permite rodar a aplicação sem baixar os dados brutos; os notebooks permitem auditar o caminho de transformação ponto a ponto.

### Colunas derivadas do `sales.csv`

As colunas originais são preservadas. O notebook também gera colunas adicionais para análise:

- `sale_day`, `sale_month`, `sale_year` e `sale_hour`: partes derivadas de `order_purchase_timestamp`;
- `item_value`: cópia numérica de `price`;
- `item_value_with_freight`: `price + freight_value`;
- `quantity_derived_in_order`: contagem de repetições exatas do mesmo pedido, produto, vendedor, preço e frete;
- `reference_min_price_product_seller`: menor preço observado para o produto e vendedor;
- `price_ratio_to_reference_min`: razão entre o preço observado e essa referência;
- `quantity_estimated_by_min_price`: estimativa exploratória quando a razão se aproxima de um múltiplo inteiro;
- `purchase_value_original` e `purchase_value_original_with_freight`: valores oficiais derivados dos campos originais;
- `purchase_value_estimated_by_min_price` e `purchase_value_difference_estimate`: comparação exploratória com a hipótese do preço mínimo.

`quantity_derived_in_order` e `quantity_estimated_by_min_price` não são campos originais da Olist. Eles são hipóteses analíticas e não substituem `price`, `freight_value` ou a receita oficial. A quantidade estimada pelo preço mínimo não deve ser usada automaticamente para decisões de negócio.

### Dataset limpo para a aplicação

O arquivo `data/processed/sales_clean.csv` é a versão destinada ao uso da aplicação e será o único arquivo de dados versionado. Ele contém somente as colunas selecionadas para o produto, com nomes padronizados em português, status traduzidos e sem os campos exploratórios de preço mínimo.

O `sales.csv` continua sendo a base de rastreabilidade completa. As tabelas auxiliares geradas nesta etapa são:

- `data/processed/column_mapping.csv` — de/para das colunas;
- `data/processed/value_mapping.csv` — de/para dos status e categorias;
- `data/processed/column_statistics.csv` — estatísticas por coluna;
- `data/processed/aggregated_statistics.csv` — estatísticas agregadas por status, categoria e período.

As tabelas auxiliares permanecem como artefatos locais conforme o `.gitignore`; somente `sales_clean.csv` é publicado para permitir a execução reprodutível da aplicação.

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
- Todo pedido permanece no denominador da taxa de cancelamento; status não reconhecido será classificado como `status_desconhecido` e não será convertido em cancelamento.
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
│   ├── processed/
│   │   └── sales_clean.csv   base derivada publicada para a aplicação
│   └── LICENSE.md            procedência, licença e transformações dos dados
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

O notebook `notebooks/02_analise_status_metricas_olist.ipynb` analisa exclusivamente o `data/processed/sales.csv` gerado pelo notebook 01. Ele organiza, célula a célula, as orientações Markdown e as implementações da validação dos status, das três receitas, do filtro por categoria, da exceção `unavailable`, da composição dos pedidos e das alternativas para a taxa de cancelamento. O arquivo atual contém 35 células, 17 células de código executadas e outputs persistidos; ele é material de análise e estudo, não o pipeline oficial da aplicação.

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

Esse procedimento ainda é exploratório. A geração oficial e reproduzível será transferida posteriormente para `src/data_pilot/data.py`.

### Evidências observadas nesta fase

Na execução registrada do notebook e na conferência local dos arquivos foram observados:

- 99.441 pedidos distintos;
- 112.650 linhas de itens;
- 164 pedidos cancelados sem linha de item;
- 99.441 pedidos preservados no dataset unificado;
- 775 linhas sem item no `sales.csv` preliminar.
- 17.313 linhas pertencentes a grupos com repetição exata no mesmo pedido;
- maior quantidade derivada por repetição: 20;
- 81.699 linhas com estimativa baseada em múltiplo do menor preço;
- 78.866 dessas estimativas com diferença de até R$ 0,01 em relação ao valor original calculado.

Esses números documentam a exploração atual. Eles não representam ainda métricas finais da aplicação.

## Próximas etapas

1. transformar a preparação do `sales_clean.csv` em código reutilizável em `src/data_pilot/data.py`;
2. criar as funções principais de métricas em `src/data_pilot/metrics.py`, inicialmente sobre pedidos `delivered`;
3. confirmar o denominador da taxa de cancelamento e cobrir as métricas com testes;
4. implementar o painel mínimo interativo com Streamlit e Plotly;
5. implementar o chat via OpenRouter;
6. descrever e executar as ferramentas de métricas pelo modelo;
7. escolher e implementar uma melhoria adicional;
8. validar a consistência entre painel e chat;
9. atualizar esta documentação com instruções de execução comprovadas;
10. reconfirmar a licença e a procedência antes de futuras atualizações do dataset publicado.

## Observação sobre o estágio do projeto

Este repositório ainda não representa uma aplicação final pronta para entrega. Os resultados registrados até aqui correspondem à configuração do ambiente e à exploração local da base. Cada etapa futura será documentada somente após sua implementação e validação correspondente.
