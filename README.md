# Hands-on | Column-level access with AWS Lake Formation, Athena and Amazon Bedrock

[Português](README.pt-BR.md) · **DataVault** · AIP-C01 · Skill 3.2.1

For their weekly report, the sales team wants to know which region led in sales and by how much. The order file has everything needed to answer that question. It also contains information that should stay in the sales system, including customer email addresses and Brazilian tax IDs (CPF).

If regional totals are enough, why give the assistant access to customer records? We’ll restrict what the application can query before it builds a prompt, then test that boundary using its own execution role.

## Meet DataVault

DataVault is an AWS Lambda function you run from the **Test** tab. First we’ll try to read two restricted columns. Then we’ll calculate sales totals in Amazon Athena. Only the third run calls Amazon Nova Lite to explain those numbers in Portuguese.

## How Athena reads the data

![From the order file to the SQL query.](architecture/1-en.png)

*From the order file to the SQL query.*

**1.** Amazon S3 stores the CSV. **2.** The AWS Glue Data Catalog describes its columns and location. **3.** Lake Formation controls which columns the role can query. **4.** Athena uses those permissions to read data from S3. The file stays in the bucket.

## Before you start

- [ ] Use a sandbox account in **US East (N. Virginia)**, `us-east-1`, with access to Nova Lite, Lambda, IAM, S3, Athena, Glue and permission to register locations and grant access in Lake Formation.

- [ ] Download [sales.csv](data/sales.csv). All five orders are fictional. Use only this dataset.

## What’s in the repository

Open each file on GitHub and use **Copy raw file**. You won’t need to install anything.

- 📁 **data/** · [create.sql](data/create.sql) describes the CSV for Athena. Replace YOUR-BUCKET with your bucket name.

- 📁 **code/** · [lambda_function.py](code/lambda_function.py) contains two fixed queries and the Bedrock call.

- 📁 **tests/** · [restricted](tests/restricted.json), [totals](tests/totals.json) and [summary](tests/summary.json) are the function’s test events.

- 📁 **iam/** · [lambda.json](iam/lambda.json) limits the function to the lab workgroup, results, catalog, logs and Nova Lite. You’ll grant column access separately.

## Walkthrough

Allow about an hour. Budget under US$1 for these small tests in us-east-1 with same-day cleanup (January 2027 estimate). Check [Athena](https://aws.amazon.com/athena/pricing/), [Bedrock](https://aws.amazon.com/bedrock/pricing/) and [S3](https://aws.amazon.com/s3/pricing/). Queries have a billing minimum and result files occupy storage until deleted.

The walkthrough uses console forms. For this run I also used the SDK in AWS CloudShell to provision resources, check settings and collect evidence. You can repeat the tests from the **Test** tab as we did here. Field names follow the English console.

### 1. Separate source files from query results in S3

In **S3 → General purpose buckets → Create bucket**, select the lab region and enter `datavault321-ACCOUNT_ID`, replacing ACCOUNT_ID with your 12-digit account ID. Keep ACLs disabled, all public access blocked and SSE-S3 enabled. Choose **Create bucket**. If you use a different name, also update the policy in step 4.

![All four public access controls are on.](images/01.png)

*All four public access controls are on.*

In the bucket, choose **Create folder**, enter `source` and open the folder. Use **Upload → Add files** and upload only sales.csv. Athena reads files under that prefix, so we’ll keep output in a separate `results/` prefix.

![The CSV has five orders and one header row.](images/02.png)

*The CSV has five orders and one header row.*

### 2. Isolate the lab queries

Open **Athena** and expand the navigation menu. A workgroup groups query settings. A dedicated one keeps other teams’ results out of the function’s workspace.

![Find Workgroups in the Athena menu.](images/03.png)

*Find Workgroups in the Athena menu.*

Choose **Workgroups → Create workgroup**. Enter `datavault321`, select Athena SQL and leave automatic engine selection enabled.

![The code uses this exact workgroup name.](images/04.png)

*The code uses this exact workgroup name.*

Under **Query result configuration**, select **Customer managed**. Athena managed would let the service handle storage. Here we want to inspect the destination in our own bucket.

![Customer managed reveals the S3 location field.](images/05.png)

*Customer managed reveals the S3 location field.*

Enter `s3://datavault321-ACCOUNT_ID/results/`. Check **Encrypt query results**, choose SSE-S3 and enable **Override client-side settings** so the group settings take precedence. Save. Use this group only for DataVault tests. Anyone who can read the result objects can read their contents.

![Verify the results prefix and SSE_S3 setting.](images/06.png)

*Verify the results prefix and SSE_S3 setting.*

### 3. Catalog the orders

In **AWS Glue → Data Catalog → Databases → Add database**, create `datavault321`. Clear **Use only IAM access control for new tables in this database**. If needed, open **Edit** before creating the table. This setting applies to this database. Leave account-wide defaults alone.

![Confirm the database before running SQL.](images/07.png)

*Confirm the database before running SQL.*

Return to **Athena → Query editor**. Select the lab workgroup, **AwsDataCatalog** and your new database. Paste [create.sql](data/create.sql), update the bucket and choose **Run**. The external table points to the file. The skip.header.line.count property skips the header row.

![SUCCEEDED confirms creation of the external table.](images/08.png)

*SUCCEEDED confirms creation of the external table.*

Open **Glue → Tables → sales → Schema** and locate email and cpf. Knowing that both columns exist helps explain the error you’ll see later.

![The catalog lists eight columns, including the restricted fields.](images/09.png)

*The catalog lists eight columns, including the restricted fields.*

### 4. Create the application identity

In **IAM → Roles → Create role**, select **AWS service → Lambda**. Continue without attaching broad policies. Create `DataVault321Lambda`. Open the role and choose **Add permissions → Create inline policy → JSON**. Paste [lambda.json](iam/lambda.json), replace every ACCOUNT_ID and save as `DataVault321`.

The role can request credentials through Lake Formation’s `GetDataAccess`. It can read result objects but has no direct read permission on source. Direct CSV access would expose every column outside Athena.

### 5. Limit columns in Lake Formation

Open **Lake Formation → Data lake locations → Register location**. Select only the `source/` prefix, choose the service-linked role and register without hybrid access mode. That role lets the service access files. DataVault321Lambda represents the caller running the query.

![Data lake locations manages the source and Data permissions lists grants.](images/10.png)

*Data lake locations manages the source and Data permissions lists grants.*

Under **Data permissions**, filter for datavault321 and sales. If `IAMAllowedPrincipals` has broad access on this table or the new database, ask the administrator to revoke it only on those lab resources before continuing. Also check that the function has no inherited full-table SELECT.

Choose **Grant → Data Catalog resources → Named Data Catalog resources**. Select the database and leave Tables empty for the first grant. If the database is missing, check the region and use its creator with grant permissions.

![Named resources let you target only the lab objects.](images/11.png)

*Named resources let you target only the lab objects.*

In **Choose principals**, select DataVault321Lambda. In **Choose permissions**, check **Describe**, leave grantable permissions unchecked and finish with **Review → Grant**. The role can discover the database without delegating access.

![DESCRIBE applies to the datavault321 database.](images/12.png)

*DESCRIBE applies to the datavault321 database.*

Repeat **Grant** for the same database, this time selecting sales and the same role. Choose **Select → Include columns** and select only `order_id`, `product`, `quantity`, `total_amount` and `region`. Review and grant. An inclusion list keeps new columns out until explicitly approved.

![Check the five names. customer_name, email and cpf are absent.](images/13.png)

*Check the five names. customer_name, email and cpf are absent.*

### 6. Set up the Lambda function

In **Lambda → Event Functions → Create Event Function** (or **Functions → Create function**), select **Author from scratch**. Enter `DataVault321`, Python 3.13 and x86_64.

![Check the runtime before continuing.](images/14.png)

*Check the runtime before continuing.*

Under **Custom settings**, turn on **Custom execution role** and choose DataVault321Lambda. Older consoles use **Change default execution role → Use an existing role**. With the default setting, Lambda would create a different role without our grants. Create the function.

![Locate the custom role setting before submitting.](images/15.png)

*Locate the custom role setting before submitting.*

In **Code**, open lambda_function.py and replace the example with the [repository code](code/lambda_function.py). Choose **Deploy**. At the top of the file, test selects one of two SQL statements. The function calls Converse only for summary after Athena succeeds.

![The function editor shows the two predefined queries.](images/16.png)

*The function editor shows the two predefined queries.*

Under **Configuration → General configuration → Edit**, set memory to 256 MB and timeout to one minute. Save. Athena starts a query and returns an ID. The function uses it to poll for completion up to 30 times.

![The timeout covers both the query and inference.](images/17.png)

*The timeout covers both the query and inference.*

Under **Configuration → Permissions**, check that the role matches step 4. If the query fails to start, also check the region and workgroup name.

![Function configuration used across all three tests.](images/18.png)

*Function configuration used across all three tests.*

### 7. What happens when the application asks for a tax ID?

![The restricted query path.](architecture/2-en.png)

*The restricted query path.*

**1.** The restricted event starts the function. **2.** AWS uses DataVault321Lambda permissions even if you signed in as an administrator. **3.** Athena receives `SELECT email, cpf FROM sales`. **4.** Lake Formation limits the schema visible to this role.

On the **Test** tab, select **Create new event** and **Synchronous** to see the response on screen. You can run the event without saving it.

![Synchronous invocation makes responses easy to compare.](images/19.png)

*Synchronous invocation makes responses easy to compare.*

Replace the **Event JSON** sample with `{"test":"restricted"}`. In this test we expect the query to fail.

![This event selects the query requesting the two restricted fields.](images/20.png)

*This event selects the query requesting the two restricted fields.*

Choose **Test**. The green banner says that the function ran to completion. To see whether Athena returned data, expand **Details → Response**.

![Invocation status and query status are independent.](images/21.png)

*Invocation status and query status are independent.*

Look for `state: FAILED` and `bedrockCalled: false`. We saw `COLUMN_NOT_FOUND` for cpf. A typo can cause the same error. Compare the schema in step 3 with the five granted columns in step 5 before concluding the filter worked.

![The function returned the failure reason without calling the model.](images/22.png)

*The function returned the failure reason without calling the model.*

Copy queryId and look it up in **Athena → Query editor → Recent queries** under datavault321. If the restricted query succeeds, stop, review broad grants and remove any sensitive results before repeating with synthetic data.

![The control query requests email and cpf. Each run has its own ID.](images/23.png)

*The control query requests email and cpf. Each run has its own ID.*

### 8. Calculate regional totals

Now change the event to `{"test":"totals"}` and choose **Test**. Keep the same role. This separates column restrictions from a general Athena access failure.

![Change only the test value.](images/24.png)

*Change only the test value.*

Before opening the response, add the two orders from Sul, R$900 and R$200. Norte has R$100 and R$900. Sudeste has one R$50 order.

![The query returned 1100, 1000 and 50 without calling Bedrock.](images/25.png)

*The query returned 1100, 1000 and 50 without calling Bedrock.*

The query groups orders by region and sums total_amount. This is an application choice. The role can also query individual products. Column permissions alone do not enforce aggregation.

![Athena performs SUM and GROUP BY.](images/26.png)

*Athena performs SUM and GROUP BY.*

### 9. Explain the result with Nova Lite

![The numbers are calculated before the model call.](architecture/3-en.png)

*The numbers are calculated before the model call.*

**1.** Lambda receives summary. **2.** Athena recomputes the totals. **3.** The function builds a message from region and value pairs. **4.** Nova Lite receives the question and those three pairs. Amazon Bedrock manages the model, so you don’t deploy a dedicated endpoint.

Run `{"test":"summary"}`. Compare the text with the difference between 1100 and 1000. You can spot an incorrect margin using the numbers. For financial reports, compute the difference in code as well if it must be exact.

![The Portuguese response says Sul led Norte by R$100.](images/27.png)

*The Portuguese response says Sul led Norte by R$100.*

### 10. Check the logs

In **Lambda → Monitor → View CloudWatch logs**, open the recent stream or search for queryId in `/aws/lambda/DataVault321`. The code logs the test, ID, Athena status and whether the model call returned. The screenshot groups two runs. Only summary shows True.

![IDs connect each event to its query.](images/28.png)

*IDs connect each event to its query.*

### 11. Clean up

1. In **Lake Formation → Data permissions**, revoke table SELECT and database DESCRIBE for the lab role. Deregister source under **Data lake locations**. For the last location, the service may require deleting its linked role. Confirm with the administrator that it belongs exclusively to the lab and wait for active sessions to expire. Preserve shared roles.

2. Delete DataVault321 in **Lambda** and its log group in **CloudWatch**. In **Glue**, delete sales and then the datavault321 database. Removing the external table leaves the file in S3.

3. In **Athena → Workgroups**, remove only datavault321. Empty and delete the dedicated lab bucket. If you won’t repeat the lab, remove the function policy and role. If keeping the role, review resource names before reuse.

![Post-cleanup checks for the function, database, workgroup, bucket and logs.](images/29.png)

*Post-cleanup checks for the function, database, workgroup, bucket and logs.*

## Exam tips · AIP-C01

- For selective access to columns in a Glue table queried through Athena, review [Lake Formation and Athena](https://docs.aws.amazon.com/lake-formation/latest/dg/athena-lf.html). Distinguish permission to start a query from access to the data.

- Check who can read source and result objects. Catalog filtering does not protect a CSV accessed directly through S3.

## Summary and conclusion

The team answered the business question using two columns. The most useful evidence came from comparing two queries under the same role. The tax ID existed in the file, yet the restricted query failed while aggregation worked. The last test showed where AI enters the workflow and how to check its answer against the original numbers.

For a follow-up, I’d narrow the grant to the two columns used by the report. For teams allowed to see only totals, I’d publish a pre-aggregated table and grant access only to that table. That would also limit the impact of future SQL changes.
