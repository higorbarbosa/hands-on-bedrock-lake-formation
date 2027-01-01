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

- 📁 **iam/** · [lambda.json](iam/lambda.json) limita a função ao workgroup do lab, aos resultados, ao catálogo, aos logs e ao Nova Lite. O acesso às colunas será concedido separadamente.

## Passo a passo

Reserve cerca de uma hora. Planeje menos de US$ 1 para os testes pequenos em us-east-1 com exclusão no mesmo dia (estimativa de janeiro de 2027). Confira [Athena](https://aws.amazon.com/athena/pricing/), [Bedrock](https://aws.amazon.com/bedrock/pricing/) e [S3](https://aws.amazon.com/s3/pricing/). Há um mínimo por consulta e os arquivos de resultado continuam ocupando espaço até a exclusão.

O roteiro usa os formulários do console. Nesta execução, usei também o SDK no AWS CloudShell para provisionar os recursos, conferir as configurações e coletar os resultados. Você pode repetir os testes pela aba **Test**, como fizemos aqui. Os nomes dos campos estão em inglês.

### 1. Separar a origem dos resultados no S3

Em **S3 → General purpose buckets → Create bucket**, escolha a região do lab e use `datavault321-ACCOUNT_ID`, substituindo ACCOUNT_ID pelos 12 dígitos da conta. Mantenha ACLs desativadas, o bloqueio público completo e SSE-S3. Escolha **Create bucket**. Se usar outro nome, ajuste também a política da etapa 4.

![Os quatro controles de acesso público estão ativos.](images/01.png)

*Os quatro controles de acesso público estão ativos.*

No bucket, escolha **Create folder**, informe `source` e abra a pasta. Use **Upload → Add files** e envie apenas sales.csv. O Athena vai ler todos os arquivos desse prefixo. Por isso vamos guardar a saída em `results/`, fora dele.

![O CSV tem cinco pedidos e uma linha de cabeçalho.](images/02.png)

*O CSV tem cinco pedidos e uma linha de cabeçalho.*

### 2. Isolar as consultas do exercício

Abra **Athena** e expanda o menu lateral. Um workgroup reúne as configurações das consultas. Criar um exclusivo evita que resultados de outras equipes fiquem acessíveis à função.

![Localize Workgroups no menu do Athena.](images/03.png)

*Localize Workgroups no menu do Athena.*

Escolha **Workgroups → Create workgroup**. Digite `datavault321`, use Athena SQL e mantenha a versão automática do mecanismo.

![O código usa o nome exato do workgroup.](images/04.png)

*O código usa o nome exato do workgroup.*

Em **Query result configuration**, escolha **Customer managed**. A opção Athena managed deixaria o armazenamento a cargo do serviço. Aqui queremos inspecionar o destino no nosso bucket.

![Ao escolher Customer managed, aparece o campo para o caminho no S3.](images/05.png)

*Ao escolher Customer managed, aparece o campo para o caminho no S3.*

Informe `s3://datavault321-ACCOUNT_ID/results/`. Marque **Encrypt query results**, escolha SSE-S3 e ative **Override client-side settings** para que a configuração do grupo prevaleça. Salve. Use esse grupo apenas para os testes do DataVault. Quem puder ler os objetos de resultado poderá ler o conteúdo gravado ali.

![Verifique o prefixo results e a opção SSE_S3.](images/06.png)

*Verifique o prefixo results e a opção SSE_S3.*

### 3. Descrever os pedidos no catálogo

Em **AWS Glue → Data Catalog → Databases → Add database**, crie `datavault321`. Desmarque **Use only IAM access control for new tables in this database**. Se necessário, abra **Edit** antes de criar a tabela. Essa escolha vale para este banco. Preserve as configurações globais da conta.

![Confirme o banco antes de executar o SQL.](images/07.png)

*Confirme o banco antes de executar o SQL.*

Volte ao **Athena → Query editor**. Selecione o workgroup do lab, **AwsDataCatalog** e o banco recém-criado. Cole [create.sql](data/create.sql), ajuste o bucket e clique em **Run**. A tabela externa aponta para o arquivo. A propriedade skip.header.line.count evita tratar os títulos como um pedido.

![SUCCEEDED confirma a criação da tabela externa.](images/08.png)

*SUCCEEDED confirma a criação da tabela externa.*

Abra **Glue → Tables → sales → Schema** e procure email e cpf. Confirmar que essas colunas existem agora ajuda a interpretar a mensagem de erro mais adiante.

![O catálogo registra oito colunas, inclusive os campos restritos.](images/09.png)

*O catálogo registra oito colunas, inclusive os campos restritos.*

### 4. Criar a identidade da aplicação

Em **IAM → Roles → Create role**, escolha **AWS service → Lambda**. Avance sem anexar políticas amplas. Crie `DataVault321Lambda`. Abra o papel e escolha **Add permissions → Create inline policy → JSON**. Cole [lambda.json](iam/lambda.json), substitua todas as ocorrências de ACCOUNT_ID e salve como `DataVault321`.

O papel pode pedir credenciais ao Lake Formation por meio de `GetDataAccess`. Ele pode ler objetos em results, mas não em source. Conceder leitura direta do CSV abriria um caminho para acessar todas as colunas fora do Athena.

### 5. Limitar as colunas no Lake Formation

Abra **Lake Formation → Data lake locations → Register location**. Selecione somente o prefixo `source/`, escolha o papel vinculado ao serviço e registre sem habilitar o modo híbrido. Esse papel permite ao serviço acessar os arquivos. Já DataVault321Lambda representa quem faz a consulta.

![Data lake locations controla a origem e Data permissions reúne as concessões.](images/10.png)

*Data lake locations controla a origem e Data permissions reúne as concessões.*

Em **Data permissions**, filtre por datavault321 e sales. Se houver acesso amplo para `IAMAllowedPrincipals` nessa tabela ou no banco novo, peça ao administrador que o remova apenas nesses recursos de laboratório antes de continuar. Verifique também se a função não herda SELECT de todas as colunas.

Escolha **Grant → Data Catalog resources → Named Data Catalog resources**. Selecione o banco e deixe Tables vazio para a primeira concessão. Se o banco não aparecer, confira a região e use a identidade que o criou com autorização de concessão.

![A seleção por nome permite escolher apenas os recursos do exercício.](images/11.png)

*A seleção por nome permite escolher apenas os recursos do exercício.*

Em **Choose principals**, escolha o papel DataVault321Lambda. Em **Choose permissions**, marque **Describe**, deixe as permissões concedíveis desmarcadas e conclua em **Review → Grant**. Isso permite descobrir o banco sem delegar acesso a outras identidades.

![DESCRIBE se aplica ao banco datavault321.](images/12.png)

*DESCRIBE se aplica ao banco datavault321.*

Repita **Grant** para o mesmo banco, agora escolhendo a tabela sales e o mesmo papel. Marque **Select → Include columns** e escolha apenas `order_id`, `product`, `quantity`, `total_amount` e `region`. Revise e conceda. Uma lista de inclusão mantém novas colunas de fora até que você as autorize.

![Confira os cinco nomes. customer_name, email e cpf ficaram de fora.](images/13.png)

*Confira os cinco nomes. customer_name, email e cpf ficaram de fora.*

### 6. Preparar a função Lambda

Em **Lambda → Event Functions → Create Event Function** (ou **Functions → Create function**), escolha **Author from scratch**. Use `DataVault321`, Python 3.13 e x86_64.

![Confira o runtime antes de avançar.](images/14.png)

*Confira o runtime antes de avançar.*

Em **Custom settings**, ative **Custom execution role** e escolha DataVault321Lambda. Em versões anteriores, procure **Change default execution role → Use an existing role**. Se deixar o padrão, a função receberá outro papel sem as concessões que acabamos de configurar. Crie a função.

![Localize a opção de papel personalizado antes de concluir.](images/15.png)

*Localize a opção de papel personalizado antes de concluir.*

Na aba **Code**, abra lambda_function.py e substitua o exemplo pelo [código do repositório](code/lambda_function.py). Clique em **Deploy**. Veja no início do arquivo como o campo test seleciona uma das duas consultas SQL. A função só chama Converse quando o evento é summary e o Athena termina com sucesso.

![O editor da função mostra as duas consultas fixas.](images/16.png)

*O editor da função mostra as duas consultas fixas.*

Em **Configuration → General configuration → Edit**, use 256 MB de memória e 1 minuto de timeout. Salve. O Athena inicia a consulta e devolve um identificador. A função usa esse ID para acompanhar o processamento por até 30 verificações antes de desistir.

![O timeout precisa acomodar a consulta e a inferência.](images/17.png)

*O timeout precisa acomodar a consulta e a inferência.*

Confira em **Configuration → Permissions** se o papel é o da etapa 4. Se surgir erro ao iniciar a consulta, confirme também a região e o nome do workgroup.

![Configuração da função usada nos três testes.](images/18.png)

*Configuração da função usada nos três testes.*

### 7. O que acontece quando a aplicação pede o CPF?

![O caminho da consulta restrita.](architecture/2-pt.png)

*O caminho da consulta restrita.*

**1.** O evento restricted inicia a função. **2.** A AWS usa as permissões de DataVault321Lambda, mesmo se você estiver conectado como administrador. **3.** O Athena recebe `SELECT email, cpf FROM sales`. **4.** O Lake Formation limita o esquema visível para esse papel.

Na aba **Test**, selecione **Create new event** e **Synchronous**. Assim você recebe o resultado na própria tela. Não é necessário salvar o evento.

![A opção síncrona facilita a comparação dos retornos.](images/19.png)

*A opção síncrona facilita a comparação dos retornos.*

Em **Event JSON**, apague o exemplo e cole `{"test":"restricted"}`. Para este teste, o comportamento esperado é a consulta falhar.

![O evento escolhe a consulta que pede os dois campos restritos.](images/20.png)

*O evento escolhe a consulta que pede os dois campos restritos.*

Clique em **Test**. A faixa verde indica que a função executou seu código até o fim. Para saber se o Athena entregou dados, expanda **Details → Response**.

![O status da invocação e o da consulta são independentes.](images/21.png)

*O status da invocação e o da consulta são independentes.*

Procure `state: FAILED` e `bedrockCalled: false`. Aqui apareceu `COLUMN_NOT_FOUND` para cpf. Esse erro também pode indicar um nome incorreto. Compare com o esquema da etapa 3 e com as cinco colunas da etapa 5 antes de concluir que o filtro funcionou.

![A função devolveu o motivo da falha sem chamar o modelo.](images/22.png)

*A função devolveu o motivo da falha sem chamar o modelo.*

Copie o queryId e procure-o em **Athena → Query editor → Recent queries** no grupo datavault321. Se aparecer SUCCEEDED no teste restrito, pare, confira as permissões amplas e exclua eventuais resultados sensíveis antes de repetir o teste com dados fictícios.

![A consulta de controle pede email e cpf. Cada execução recebe um ID diferente.](images/23.png)

*A consulta de controle pede email e cpf. Cada execução recebe um ID diferente.*

### 8. Calcular o total por região

Agora troque o evento por `{"test":"totals"}` e clique em **Test**. Mantenha o mesmo papel. Assim conseguimos separar uma restrição de coluna de uma falha geral de acesso ao Athena.

![Altere apenas o valor de test.](images/24.png)

*Altere apenas o valor de test.*

Antes de abrir a resposta, some os dois pedidos do Sul. São R$ 900 e R$ 200. No Norte temos R$ 100 e R$ 900. Já o Sudeste tem um único pedido de R$ 50.

![A consulta retornou 1100, 1000 e 50 sem usar o Bedrock.](images/25.png)

*A consulta retornou 1100, 1000 e 50 sem usar o Bedrock.*

A consulta agrupa os pedidos por region e soma total_amount. Essa escolha do código é importante. O papel também pode consultar produtos individuais. A permissão por coluna, sozinha, não obriga a aplicação a agregar os dados.

![O próprio Athena executa SUM e GROUP BY.](images/26.png)

*O próprio Athena executa SUM e GROUP BY.*

### 9. Explicar o resultado com o Nova Lite

![Os números são calculados antes da chamada ao modelo.](architecture/3-pt.png)

*Os números são calculados antes da chamada ao modelo.*

**1.** A Lambda recebe summary. **2.** O Athena refaz a soma. **3.** A função monta a mensagem com os pares de região e valor. **4.** O Nova Lite recebe a pergunta e esses três pares. O modelo é gerenciado pelo Amazon Bedrock e não requer criar um endpoint dedicado.

Execute `{"test":"summary"}`. Compare o texto com a diferença entre 1100 e 1000. Se o modelo errar a margem, os números permitem identificar o erro. Para relatórios financeiros, calcule também a diferença no código quando ela precisar ser exata.

![O modelo respondeu em português que o Sul superou o Norte em R$ 100.](images/27.png)

*O modelo respondeu em português que o Sul superou o Norte em R$ 100.*

### 10. Conferir o histórico

Em **Lambda → Monitor → View CloudWatch logs**, abra o fluxo recente ou pesquise pelo queryId no grupo `/aws/lambda/DataVault321`. O código registra o teste, o ID, o estado do Athena e se a chamada ao modelo retornou. A captura reúne duas rodadas. Só summary apresenta True.

![Os IDs permitem ligar cada evento à consulta correspondente.](images/28.png)

*Os IDs permitem ligar cada evento à consulta correspondente.*

### 11. Limpar os recursos

1. Em **Lake Formation → Data permissions**, revogue SELECT da tabela e DESCRIBE do banco para o papel do exercício. Em **Data lake locations**, remova o registro de source. Se for o último local, o serviço pode pedir a exclusão do papel vinculado. Confirme com o administrador se ele é exclusivo do lab e aguarde o fim das sessões. Preserve papéis compartilhados.

2. Exclua DataVault321 em **Lambda** e seu grupo de logs em **CloudWatch**. Em **Glue**, exclua sales e depois o banco datavault321. Desfazer a tabela externa mantém o arquivo no S3.

3. Em **Athena → Workgroups**, remova apenas datavault321. Esvazie o bucket exclusivo do laboratório e exclua-o. Se não for repetir o exercício, remova a política e o papel da função. Se guardar o papel, revise os nomes dos recursos antes de reutilizá-lo.

![Verificação da função, banco, grupo de consultas, bucket e logs após a limpeza.](images/29.png)

*Verificação da função, banco, grupo de consultas, bucket e logs após a limpeza.*

## Dicas para o exame · AIP-C01

- Para liberar algumas colunas de uma tabela do Glue consultada pelo Athena, revise [Lake Formation e Athena](https://docs.aws.amazon.com/lake-formation/latest/dg/athena-lf.html). Separe a permissão para iniciar a consulta do acesso aos dados.

- Revise também quem pode ler os arquivos de origem e de saída. O filtro do catálogo não protege um CSV aberto diretamente no S3.

## Resumo e conclusão

A equipe conseguiu responder à pergunta comercial usando duas colunas. A evidência mais útil foi comparar duas consultas com o mesmo papel. O CPF existia no arquivo, mas a consulta restrita falhou enquanto a soma funcionou. O último teste mostrou onde entra a IA e como conferir a resposta com os dados originais.

Em uma próxima versão, eu reduziria a concessão às duas colunas usadas pelo relatório. Para equipes que só podem ver totais, publicaria uma tabela já agregada e limitaria o papel a ela. Assim, até uma mudança futura no SQL teria um alcance menor.
