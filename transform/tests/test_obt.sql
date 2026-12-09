-- Report missing identifiers after enrichment. Repeated, non-null order_item_id values pass this check.
{{ config(severity='warn') }}

SELECT 1 
FROM 
    {{ ref('silver_b_obt') }} AS obt
WHERE 
    obt.order_id IS NULL
OR
    obt.product_id IS NULL
OR
    obt.employee_id IS NULL
OR
    obt.store_id IS NULL
OR
    obt.order_item_id IS NULL
OR
    obt.customer_id IS NULL
