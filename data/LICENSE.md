# Procedência e licença dos dados

## Fonte original

O projeto utiliza o conjunto **Brazilian E-Commerce Public Dataset by Olist**, disponibilizado no Kaggle:

https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

A página da fonte identifica a Olist como fornecedora do conjunto. A licença informada na auditoria do projeto foi **CC BY-NC-SA 4.0**:

https://creativecommons.org/licenses/by-nc-sa/4.0/

O texto legal da licença está disponível em:

https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en

## Arquivos de origem utilizados

A transformação utiliza estes cinco arquivos da fonte:

- `olist_orders_dataset.csv`;
- `olist_order_items_dataset.csv`;
- `olist_customers_dataset.csv`;
- `olist_products_dataset.csv`;
- `product_category_name_translation.csv`.

Os arquivos brutos não são distribuídos neste repositório. Eles devem ser baixados diretamente da fonte oficial e armazenados localmente em `data/raw/`.

## Arquivo publicado

O único arquivo de dados versionado para execução da aplicação é:

```text
data/processed/sales_clean.csv
```

Esse arquivo é uma adaptação derivada dos dados originais. Ele contém somente as colunas selecionadas para a aplicação, com nomes padronizados em português e status traduzidos.

O arquivo `data/processed/sales.csv` é mantido localmente para rastreabilidade e análise completa, mas não é versionado. As tabelas de de/para e estatísticas também permanecem locais.

## Transformações realizadas

A preparação registrada nos notebooks:

1. lê os cinco arquivos de origem;
2. relaciona pedidos, itens, clientes, produtos e categorias;
3. preserva pedidos sem itens por meio de junções à esquerda;
4. mantém a granularidade principal por item;
5. preserva as colunas originais em `sales.csv`;
6. deriva partes da data de compra;
7. calcula valor do item e valor do item com frete;
8. traduz status e normaliza nomes de categorias;
9. gera tabelas auxiliares de de/para e estatísticas;
10. seleciona somente as colunas operacionais para `sales_clean.csv`.

As colunas de quantidade derivada e as estimativas baseadas no menor preço são análises exploratórias. Elas não são campos originais da fonte e não substituem os valores originais para cálculo oficial de receita.

Ao carregar o arquivo, a aplicação também remove linhas idênticas, se houver. A versão publicada não contém linhas repetidas.

## Uso na conversa e na interpretação

Os recursos que usam o OpenRouter enviam somente resultados agregados e nomes de categorias. As linhas do arquivo e seus identificadores não são enviados.

## Finalidade

O uso declarado deste projeto é estudo e portfólio, sem exploração comercial. A licença e as condições da fonte devem ser reconferidas antes de qualquer atualização ou redistribuição futura do dataset publicado. Este arquivo é uma documentação de procedência e não constitui parecer jurídico.

## Atribuição e alterações

Ao redistribuir o `sales_clean.csv`, manter:

- atribuição à Olist;
- link da fonte original;
- link da licença;
- indicação de que o arquivo é uma adaptação;
- descrição das transformações realizadas;
- informação de que os arquivos brutos não foram incluídos.
