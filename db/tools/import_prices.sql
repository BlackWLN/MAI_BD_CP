BEGIN;
CREATE TEMP TABLE raw(line int GENERATED ALWAYS AS IDENTITY,e text,s text,p text) ON COMMIT DROP;
\copy raw(e,s,p) FROM PSTDIN WITH (FORMAT csv, HEADER true)
CREATE TEMP TABLE validated ON COMMIT DROP AS
WITH parsed AS (
 SELECT line, CASE WHEN pg_input_is_valid(e,'integer') THEN e::int END AS eid,
              CASE WHEN pg_input_is_valid(s,'integer') THEN s::int END AS sid,
              CASE WHEN pg_input_is_valid(p,'integer') THEN p::int END AS price FROM raw
)
SELECT line,eid,sid,parsed.price,
 CASE WHEN eid IS NULL OR sid IS NULL OR parsed.price IS NULL THEN 'Некорректное целое число'
      WHEN parsed.price<0 THEN 'Отрицательная цена'
      WHEN t.executor_id IS NULL THEN 'Тариф не найден'
      WHEN count(*) OVER(PARTITION BY eid,sid)>1 THEN 'Повтор пары' END AS error
FROM parsed LEFT JOIN executor_services t ON t.executor_id=eid AND t.service_id=sid;
SELECT line+1 AS csv_row,error FROM validated WHERE error IS NOT NULL ORDER BY line;
UPDATE executor_services t SET price=c.price FROM validated c
WHERE c.error IS NULL AND t.executor_id=c.eid AND t.service_id=c.sid AND t.price<>c.price;
COMMIT;
