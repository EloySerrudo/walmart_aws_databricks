SELECT order_id, customer_id, order_status
FROM {{ ref('silver_b_obt') }}
LIMIT 10;