# Hands-on | Controle de acesso por coluna com AWS Lake Formation, Athena e Amazon Bedrock

[English](README.md) · **DataVault** · AIP-C01 · Skill 3.2.1

Para preparar o relatório semanal, a equipe comercial quer saber qual região vendeu mais e por quanto superou a segunda colocada. A planilha de pedidos tem tudo o que precisamos para responder, inclusive informações que não deveriam sair do sistema de vendas, como o CPF e o e-mail de cada cliente.

Se basta somar as vendas por região, por que dar ao assistente acesso à ficha de cada cliente? Vamos restringir a consulta antes de montar o prompt e testar essa proteção com o mesmo papel que a aplicação usa.

## Conhecendo o DataVault

O DataVault é uma função do AWS Lambda que você executa na aba **Test**. Primeiro, vamos tentar ler duas colunas restritas. Depois vamos calcular os totais no Amazon Athena. Só na terceira execução o Amazon Nova Lite entra em cena para explicar os números em português.

## Como o Athena consulta os dados

![Da origem dos pedidos à consulta SQL.](architecture/1-pt.png)

*Da origem dos pedidos à consulta SQL.*

**1.** O Amazon S3 guarda o CSV. **2.** O AWS Glue Data Catalog descreve as colunas e o caminho do arquivo. **3.** O Lake Formation controla quais colunas o papel pode consultar. **4.** O Athena usa essas permissões para ler os dados no S3. O arquivo continua no bucket.

## Antes de começar

- [ ] Use uma conta de laboratório em **US East (N. Virginia)**, `us-east-1`, com acesso ao Nova Lite, Lambda, IAM, S3, Athena, Glue e permissões para registrar locais e conceder acesso no Lake Formation.

- [ ] Baixe [sales.csv](data/sales.csv). Os cinco pedidos são fictícios. Use somente esses dados.

## O que há no repositório

Você pode abrir cada arquivo no GitHub e copiar o conteúdo pelo botão **Copy raw file**. Não precisa instalar nada.

- 📁 **data/** · [create.sql](data/create.sql) descreve o CSV para o Athena. Troque YOUR-BUCKET pelo nome do seu bucket.

- 📁 **code/** · [lambda_function.py](code/lambda_function.py) contém duas consultas fixas e a chamada ao Bedrock.

- 📁 **tests/** · [restricted](tests/restricted.json), [totals](tests/totals.json) e [summary](tests/summary.json) são os eventos de teste da função.
