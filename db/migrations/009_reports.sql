CREATE MATERIALIZED VIEW daily_totals AS
 SELECT organization_id,local_day,count(*) AS orders,sum(price) AS amount
 FROM v_bookings WHERE status='completed' GROUP BY organization_id,local_day;
CREATE UNIQUE INDEX daily_key ON daily_totals(organization_id,local_day);

CREATE FUNCTION monthly_totals(org int,lo date,hi date)
RETURNS TABLE(month_start date,orders bigint,kopecks bigint,delta bigint,cumulative numeric)
LANGUAGE sql STABLE SET search_path=pg_catalog,pawly AS $$
WITH calendar AS (
 SELECT d::date AS m FROM generate_series(date_trunc('month',lo::timestamp),(hi-1)::timestamp,interval '1 month') d
 WHERE hi>lo
), totals AS (
 SELECT date_trunc('month',local_day::timestamp)::date AS m,
        sum(t.orders)::bigint AS n,sum(amount)::bigint AS value
 FROM daily_totals t WHERE organization_id=org AND local_day>=lo AND local_day<hi GROUP BY 1
), series AS (
 SELECT m,coalesce(n,0) AS n,coalesce(value,0) AS v FROM calendar LEFT JOIN totals USING(m)
)
SELECT m,n,v,v-lag(v) OVER w,sum(v) OVER w FROM series WINDOW w AS (ORDER BY m) ORDER BY m
$$;

CREATE FUNCTION refresh_totals() RETURNS void SECURITY DEFINER LANGUAGE plpgsql
 SET search_path=pg_catalog,pawly AS $$
BEGIN
 REFRESH MATERIALIZED VIEW pawly.daily_totals;
END $$;
REVOKE EXECUTE ON FUNCTION refresh_totals(),monthly_totals(int,date,date) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION refresh_totals(),monthly_totals(int,date,date) TO pawly_api;
GRANT SELECT ON daily_totals TO pawly_api;
