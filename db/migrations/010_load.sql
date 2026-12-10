CREATE FUNCTION executor_load(org int,lo date,hi date)
RETURNS TABLE(executor_id int,name text,hours numeric,busy numeric,pct numeric,place bigint)
LANGUAGE sql STABLE SET search_path=pg_catalog,pawly AS $$
WITH boundary AS (
 SELECT tstzrange(lo::timestamp AT TIME ZONE 'Europe/Moscow',hi::timestamp AT TIME ZONE 'Europe/Moscow','[)') AS period
), staff AS (
 SELECT id,name FROM executors WHERE organization_id=org
), work AS (
 SELECT e.id,tstzrange(s.starts,s.ends,'[)')*period AS part
 FROM staff e JOIN shifts s ON s.executor_id=e.id CROSS JOIN boundary
 WHERE tstzrange(s.starts,s.ends,'[)') && period
), used AS (
 SELECT w.id,w.part*tstzrange(b.starts,b.ends,'[)') AS part
 FROM work w JOIN bookings b ON b.executor_id=w.id AND b.status IN ('confirmed','completed')
 AND tstzrange(b.starts,b.ends,'[)') && w.part
), totals AS (
 SELECT e.id,e.name,coalesce(w.avail,0) AS available,coalesce(u.taken,0) AS booked
 FROM staff e LEFT JOIN (SELECT id,sum(extract(epoch FROM upper(part)-lower(part))) AS avail FROM work GROUP BY id) w USING(id)
 LEFT JOIN (SELECT id,sum(extract(epoch FROM upper(part)-lower(part))) AS taken FROM used GROUP BY id) u USING(id)
), ratios AS (
 SELECT *,100*booked/nullif(available,0) AS load FROM totals
)
SELECT id,name,round(available/3600,2),round(booked/3600,2),round(load,2),
 rank() OVER(ORDER BY load DESC NULLS LAST)
FROM ratios ORDER BY load DESC NULLS LAST,id
$$;

REVOKE EXECUTE ON FUNCTION executor_load(int,date,date) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION executor_load(int,date,date) TO pawly_api;
