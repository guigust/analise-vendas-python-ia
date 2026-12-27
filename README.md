# Data Pilot — análise de vendas

Aplicação de estudo do bootcamp [Santander — Dados com Python e IA, da DIO](https://www.dio.me/). Ela permite explorar vendas da Olist em um dashboard e em uma análise cruzada interativa. Os indicadores são calculados em Python sobre a base operacional; a interface usa Streamlit e Plotly.

## Executar localmente

É necessário ter [Python compatível com `pyproject.toml`](pyproject.toml) e [UV](https://docs.astral.sh/uv/) instalados. Na raiz do projeto:

```bash
uv sync
uv run streamlit run app.py
```

Abra o endereço local informado pelo Streamlit. O arquivo `data/processed/sales_clean.csv` já acompanha o repositório para que a aplicação possa carregar a base operacional. O login usa perfis e credenciais fictícios definidos em `data/mock_users.json`: consulte esse arquivo localmente, sem usar credenciais pessoais. Os perfis controlam quais áreas aparecem na navegação; o acesso não é uma autenticação de produção.

Após entrar, use **Dashboard** para acompanhar os indicadores ou **Análise cruzada** para investigar dimensões e métricas. A entrada **Conversa com os dados** aparece para perfis autorizados, mas exibe apenas uma área reservada, sem conversa funcional nem chamadas ao OpenRouter.

## Dashboard

O dashboard começa no status **Entregue**. Escolha um ou mais status e categorias e clique em **Aplicar filtros**. A opção de todos os status ou categorias permite examinar o conjunto inteiro daquela dimensão. Os cards exibem receita composta, pedidos, ticket médio, pedidos indisponíveis, receita dos itens, receita do frete e clientes distintos. Abaixo, há receita mensal e distribuição de pedidos por status.

A receita composta soma valor do item e frete. Pedidos e clientes usam contagem de identificadores distintos no recorte; ticket médio divide a receita composta pela quantidade de pedidos distintos. Somente o status **Entregue** é tratado como venda concluída. Outros status permitem análise operacional, sem serem apresentados como vendas concluídas. A função de taxa de cancelamento conta somente pedidos cancelados no numerador e todos os pedidos distintos da base no denominador, inclusive os de status desconhecido.

## Análise cruzada

Escolha **Linhas**, **Colunas**, **Métrica** e, se quiser, uma **Visualização adicional**, depois clique em **Gerar análise**. As dimensões disponíveis são Categoria, Status, Mês, Ano e Hora da compra; as métricas são Pedidos distintos, Receita composta, Itens, Clientes distintos e Ticket médio. Os cards desta tela identificam a configuração e o recorte, enquanto os valores numéricos aparecem na matriz, no heatmap e no gráfico escolhido.

- **Simples** analisa a base completa. **Detalhada** permite selecionar valores de Categoria, Status, Mês, Ano e Hora da compra. Uma seleção vazia em um desses filtros significa **Todos**; os filtros preenchidos são combinados antes da agregação. Se não houver registros, a tela informa que o recorte está vazio.
- **Total da linha** em Colunas agrupa somente pela dimensão escolhida em Linhas. A matriz traz uma coluna Total; o gráfico mostra os valores de cada categoria, sem transformar essa opção em uma série de dados.
- A matriz recalcula os totais por linha a partir dos registros filtrados, em vez de somar contagens distintas ou médias das células. O heatmap usa as células desse mesmo recorte, e o gráfico adicional usa os valores da matriz sem a coluna de totais quando há uma segunda dimensão.
- Nas opções de barras, Categoria e Status ficam no eixo vertical e são ordenados pelo total da linha, do maior para o menor. O gráfico cresce com o número de linhas e pode ter rolagem; a matriz não é truncada. Dimensões temporais permanecem no eixo horizontal. A visualização de linha também está disponível.
- Em **Valores no gráfico adicional**, escolha **Valor absoluto** ou **Percentual**. O percentual de cada célula usa como denominador a soma das células mostradas no gráfico, não o total individual de cada linha. O valor absoluto permanece no hover, enquanto matriz e heatmap permanecem absolutos. Se a soma exibida for zero, o gráfico indica 0% e informa a ausência de denominador positivo.
- Para **Ticket médio**, a opção percentual não é oferecida: somar médias não define uma participação útil. Pedidos e clientes podem aparecer em mais de uma categoria; por isso, nesses casos os percentuais representam participação nos valores exibidos, não uma partição de entidades únicas.

Rótulos das barras podem ser ocultados quando faltam espaço ou há várias séries em tela pequena; os valores continuam acessíveis no gráfico interativo. No celular, barras com **Total da linha** mantêm os rótulos.

## Base de dados e procedência

A fonte é o [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Os dados publicados para a aplicação são uma adaptação dos arquivos de pedidos, itens, clientes, produtos e tradução de categorias. A página da fonte informa licença [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/); o uso declarado aqui é de estudo e portfólio, sem exploração comercial. A atribuição, as transformações e as condições de redistribuição estão em [`data/LICENSE.md`](data/LICENSE.md). Os arquivos brutos não são distribuídos neste repositório.

Para reconstruir a base a partir da fonte, baixe no Kaggle os arquivos `olist_orders_dataset.csv`, `olist_order_items_dataset.csv`, `olist_customers_dataset.csv`, `olist_products_dataset.csv` e `product_category_name_translation.csv` e coloque-os em `data/raw/`. Execute, em ordem, `notebooks/01_exploracao_olist.ipynb` (gera o `sales.csv` de rastreabilidade) e `notebooks/02_analise_status_metricas_olist.ipynb` (gera a base operacional `sales_clean.csv` e tabelas auxiliares). Inicie o JupyterLab com `uv run jupyter lab`. Os notebooks registram a transformação; a geração a partir dos arquivos brutos ainda reside neles, não em um comando de pipeline independente.

A base preserva pedidos sem itens nas junções exploratórias. O arquivo operacional mantém os campos selecionados e padroniza os status; `src/data_pilot/data.py` lê e valida esse CSV, enquanto `src/data_pilot/metrics.py` concentra as métricas do dashboard e da análise cruzada. Valores ausentes ou não reconhecidos de status são classificados como `status_desconhecido`, sem serem convertidos em cancelamentos.

## Organização e verificação

- `app.py`: entrada do Streamlit;
- `src/data_pilot/data.py`: leitura e validação da base operacional;
- `src/data_pilot/metrics.py`: filtros, indicadores e matriz analítica;
- `src/data_pilot/ui/`: login, navegação, dashboard e análise cruzada;
- `notebooks/`: exploração e preparo da base;
- `tests/`: testes de dados, métricas e interface.

Para verificar o ambiente e rodar os testes automatizados:

```bash
bash scripts/check_env.sh
uv run pytest -q
```

Os testes incluem interações de interface pela API de teste do Streamlit. Eles não substituem uma avaliação ponta a ponta de todas as jornadas em um navegador nem uma validação da área de conversa. Não inclua arquivos de ambiente, chaves ou dados brutos no versionamento.
