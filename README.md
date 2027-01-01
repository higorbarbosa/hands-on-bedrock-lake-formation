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
