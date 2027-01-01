CREATE EXTERNAL TABLE datavault321.sales (
  order_id int, customer_name string, email string, cpf string,
  product string, quantity int, total_amount int, region string
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 's3://YOUR-BUCKET/source/'
TBLPROPERTIES ('skip.header.line.count'='1');
