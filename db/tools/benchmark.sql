-- Только на отдельном нагрузочном стенде. Три замера и прогрев для каждого плана.
SELECT version(),count(*) AS rows FROM bookings;
ANALYZE bookings;
BEGIN;
PREPARE history AS SELECT id,status,starts FROM bookings WHERE customer_id=7 ORDER BY starts DESC LIMIT 20;
PREPARE upcoming AS SELECT id,starts FROM bookings WHERE executor_id=18 AND status='confirmed'
 AND starts>='2024-03-01 00:00+03' ORDER BY starts LIMIT 10;
\echo before history
EXPLAIN (ANALYZE, BUFFERS) EXECUTE history;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE history;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE history;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE history;
\echo before upcoming
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
CREATE INDEX bench_history ON bookings(customer_id,starts DESC);
CREATE INDEX bench_upcoming ON bookings(executor_id,starts) WHERE status='confirmed';
\echo after history
EXPLAIN (ANALYZE, BUFFERS) EXECUTE history;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE history;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE history;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE history;
\echo after upcoming
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE upcoming;
DEALLOCATE ALL;
ROLLBACK;
