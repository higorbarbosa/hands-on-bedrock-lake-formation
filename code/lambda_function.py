import json
import time

import boto3

athena = boto3.client("athena")
runtime = boto3.client("bedrock-runtime")
queries = {
    "restricted": "SELECT email, cpf FROM sales",
    "totals": "SELECT region, SUM(total_amount) AS total FROM sales GROUP BY region ORDER BY total DESC",
}


def lambda_handler(event, context):
    mode = event["test"]
    sql = queries["totals" if mode == "summary" else mode]
    query_id = athena.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": "datavault321"},
        WorkGroup="datavault321",
    )["QueryExecutionId"]
    result = {"test": mode, "queryId": query_id, "bedrockCalled": False}
    for _ in range(30):
        status = athena.get_query_execution(QueryExecutionId=query_id)["QueryExecution"]["Status"]
        if status["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)
    else:
        athena.stop_query_execution(QueryExecutionId=query_id)
        raise TimeoutError(query_id)

    result["state"] = status["State"]
    if result["state"] != "SUCCEEDED":
        result["reason"] = status.get("StateChangeReason", "Query stopped")
    elif mode == "restricted":
        result["warning"] = "Unexpected access. Review grants before continuing."
    else:
        rows = athena.get_query_results(QueryExecutionId=query_id)["ResultSet"]["Rows"]
        totals = [[c["VarCharValue"] for c in row["Data"]] for row in rows[1:]]
        result["totals"] = totals
        if mode == "summary":
            prompt = "Em português, responda em uma frase curta. Qual região liderou as vendas e por quantos reais superou a segunda? Use apenas estes pares [região, total]: " + json.dumps(totals)
            reply = runtime.converse(
                modelId="amazon.nova-lite-v1:0",
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"temperature": 0, "maxTokens": 300},
            )
            result.update(bedrockCalled=True, summary=reply["output"]["message"]["content"][0]["text"])
    print(json.dumps({k: result[k] for k in ("test", "queryId", "state", "bedrockCalled")}))
    return result
