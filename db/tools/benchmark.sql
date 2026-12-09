-- Только на отдельном нагрузочном стенде. Три замера и прогрев для каждого плана.
SELECT version(),count(*) AS rows FROM bookings;
ANALYZE bookings;
BEGIN;
PREPARE upcoming AS SELECT id,starts FROM bookings WHERE executor_id=18 AND status='confirmed'
 AND starts>='2024-03-01 00:00+03' ORDER BY starts LIMIT 10;
\echo before upcoming
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
CREATE INDEX bench_upcoming ON bookings(executor_id,starts) WHERE status='confirmed';
\echo after upcoming
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
DEALLOCATE ALL;
ROLLBACK;
