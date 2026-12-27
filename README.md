# Data Pilot — análise de vendas

Aplicação de estudo do bootcamp [Santander — Dados com Python e IA, da DIO](https://www.dio.me/). Ela permite explorar vendas da Olist em um dashboard, em uma análise cruzada interativa e em uma conversa em português. **O Python calcula todos os números; o modelo de linguagem escolhe a consulta e explica o resultado.** A interface usa Streamlit e Plotly, e a conversa usa o OpenRouter.

![Dashboard com indicadores e receita mensal](docs/images/dashboard.png)

## Executar localmente

É necessário ter [Python compatível com `pyproject.toml`](pyproject.toml) e [UV](https://docs.astral.sh/uv/) instalados. Na raiz do projeto:

```bash
uv sync
uv run streamlit run app.py
```

Abra o endereço local informado pelo Streamlit. O arquivo `data/processed/sales_clean.csv` já acompanha o repositório para que a aplicação possa carregar a base operacional. O login usa perfis e credenciais fictícios definidos em `data/mock_users.json`: consulte esse arquivo localmente, sem usar credenciais pessoais. Os perfis controlam quais áreas aparecem na navegação; o acesso não é uma autenticação de produção.

Após entrar, use **Dashboard** para acompanhar os indicadores, **Análise cruzada** para investigar dimensões e métricas e **Conversa com os dados** para fazer perguntas em português. O Dashboard e a Análise cruzada funcionam sem chave; a conversa e a interpretação da análise precisam da configuração abaixo.

| Usuário | Dashboard | Análise cruzada | Conversa e interpretação |
| --- | :---: | :---: | :---: |
| `admin` | sim | sim | sim |
| `analista` | sim | sim | não |
| `consulta` | sim | não | não |

### Configurar o OpenRouter

1. Crie uma chave em [openrouter.ai/keys](https://openrouter.ai/keys).
2. Copie o modelo de configuração: `cp .env.example .env`.
3. No `.env`, preencha `OPENROUTER_API_KEY`, sem aspas nem espaços, e reinicie a aplicação.

`OPENROUTER_MODEL` vem com `openrouter/free`, que seleciona um modelo gratuito compatível com ferramentas. Modelos gratuitos têm limites de uso e podem falhar; é possível indicar outro modelo que aceite ferramentas. O `.env` é ignorado pelo Git e não deve ser publicado.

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

![Análise cruzada com matriz e heatmap](docs/images/analise-cruzada.png)

## Conversa com os dados

A pergunta é enviada ao modelo com a descrição das ferramentas. Ele indica qual executar; a aplicação valida os argumentos, calcula o resultado com as mesmas funções do dashboard e o devolve para o modelo explicar. Cada resposta tem a seção **Consultas realizadas**, com a ferramenta, os argumentos e o resultado. Se nenhuma ferramenta foi usada, a tela avisa.

![Conversa com o ranking de categorias por itens, receita e cancelamento](docs/images/conversa.png)

| Ferramenta | O que retorna | Filtros |
| --- | --- | --- |
| `consultar_receita` | Receita dos itens, do frete e total | status, categoria |
| `consultar_pedidos` | Pedidos distintos | status, categoria |
| `consultar_ticket_medio` | Receita total por pedido distinto | status, categoria |
| `consultar_clientes` | Clientes distintos | status, categoria |
| `consultar_receita_mensal` | Receita total por mês de compra | status, categoria |
| `consultar_taxa_cancelamento` | Cancelados sobre todos os pedidos da base | nenhum |
| `consultar_pedidos_por_status` | Pedidos distintos em cada status | nenhum |
| `consultar_ranking_categorias` | Categorias ordenadas por itens, receita sem frete, preço médio por item, pedidos ou taxa de cancelamento | critério, status, limite |

Sem status informado, o recorte é **Entregue**. No ranking por taxa de cancelamento, entram todos os status e somente categorias com pelo menos 100 pedidos; itens sem categoria informada ficam fora de qualquer ranking.

Exemplos: “Qual foi a receita total?”, “Compare o ticket médio de telefonia e brinquedos” e “Qual categoria mais vendeu?”.

São enviados ao OpenRouter a pergunta, as mensagens recentes da conversa, o período e as categorias da base e os resultados agregados. Linhas de pedidos e identificadores da base não são enviados. Não informe dados pessoais nas perguntas.

**Limites:** não há consultas por estado, cidade, produto ou vendedor, nem previsões. O modelo é instruído a informar quando não pode responder, mas pode errar: confira os números em **Consultas realizadas**.

## Melhoria escolhida: análise cruzada com interpretação

Além do painel e da conversa, o projeto inclui a análise cruzada descrita acima e o botão **Interpretar com IA**, disponível para o perfil `admin`. O Python prepara o valor geral, os destaques e as participações do recorte; o modelo recebe essa tabela agregada e escreve uma leitura dos padrões, sem calcular valores nem afirmar causas.

Tabelas por categoria ou status são limitadas às 15 maiores linhas, e as colunas, a 10; a tela avisa quando há redução. **Dados enviados** mostra o conteúdo exato, e a interpretação é descartada quando a análise muda.

## Base de dados e procedência

A fonte é o [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Os dados publicados para a aplicação são uma adaptação dos arquivos de pedidos, itens, clientes, produtos e tradução de categorias. A página da fonte informa licença [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/); o uso declarado aqui é de estudo e portfólio, sem exploração comercial. A atribuição, as transformações e as condições de redistribuição estão em [`data/LICENSE.md`](data/LICENSE.md). Os arquivos brutos não são distribuídos neste repositório.

Para reconstruir a base a partir da fonte, baixe no Kaggle os arquivos `olist_orders_dataset.csv`, `olist_order_items_dataset.csv`, `olist_customers_dataset.csv`, `olist_products_dataset.csv` e `product_category_name_translation.csv` e coloque-os em `data/raw/`. Execute, em ordem, `notebooks/01_exploracao_olist.ipynb` (gera o `sales.csv` de rastreabilidade) e `notebooks/02_analise_status_metricas_olist.ipynb` (gera a base operacional `sales_clean.csv` e tabelas auxiliares). Inicie o JupyterLab com `uv run jupyter lab`. Os notebooks registram a transformação; a geração a partir dos arquivos brutos ainda reside neles, não em um comando de pipeline independente.

A base preserva pedidos sem itens nas junções exploratórias. O arquivo operacional mantém os campos selecionados e padroniza os status; `src/data_pilot/data.py` lê e valida esse CSV e remove linhas idênticas, se houver, enquanto `src/data_pilot/metrics.py` concentra as métricas do dashboard, da análise cruzada e da conversa. Valores ausentes ou não reconhecidos de status são classificados como `status_desconhecido`, sem serem convertidos em cancelamentos.

## Organização e verificação

- `app.py`: entrada do Streamlit;
- `src/data_pilot/data.py`: leitura e validação da base operacional;
- `src/data_pilot/metrics.py`: filtros, indicadores, ranking e matriz analítica;
- `src/data_pilot/chat.py`: ferramentas e comunicação com o OpenRouter;
- `src/data_pilot/interpretation.py`: resumo e interpretação da análise cruzada;
- `src/data_pilot/ui/`: login, navegação, dashboard, análise cruzada e conversa;
- `notebooks/`: exploração e preparo da base;
- `tests/`: testes de dados, métricas e interface.

Para verificar o ambiente e rodar os testes automatizados:

```bash
bash scripts/check_env.sh
uv run pytest -q
```

Os testes incluem interações de interface pela API de teste do Streamlit. O OpenRouter é simulado nos testes, que não consomem a chave nem avaliam a qualidade das respostas de um modelo real. Não inclua arquivos de ambiente, chaves ou dados brutos no versionamento.
