{{ config(materialized='incremental', unique_key='order_item_id') }}

SELECT 
    *,
    current_timestamp() AS processed_at
FROM 
    {{ source('databricks_bronze', 'order_items') }}
{# The watermark is the latest source update already loaded. Late rows at or below it are skipped. #}
{% if is_incremental() %}
    WHERE updated_timestamp > (
        SELECT COALESCE(MAX(updated_timestamp), '1900-01-01') 
        FROM {{ this }}
    )
{% endif %}
