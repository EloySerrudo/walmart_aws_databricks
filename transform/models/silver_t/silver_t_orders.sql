{{ config(materialized='incremental', unique_key='order_id') }}
-- unique key is for the upserts

SELECT
    *,
    CURRENT_TIMESTAMP() AS processed_at
FROM
    {{ source('databricks_bronze', 'orders') }}
{% if is_incremental() %}
    WHERE updated_timestamp > (
        SELECT COALESCE(MAX(updated_timestamp), '1900-01-01')
        FROM {{ this }}
    )
{% endif %}
