-- Только на отдельном нагрузочном стенде. Три замера и прогрев для каждого плана.
SELECT version(),count(*) AS rows FROM bookings;
ANALYZE bookings;
BEGIN;
PREPARE history AS SELECT id,status,starts FROM bookings WHERE customer_id=7 ORDER BY starts DESC LIMIT 20;
PREPARE upcoming AS SELECT id,starts FROM bookings WHERE executor_id=18 AND status='confirmed'
 AND starts>='2024-03-01 00:00+03' ORDER BY starts LIMIT 10;
PREPARE revenue AS SELECT e.organization_id,count(*),sum(price) FROM bookings b
 JOIN executors e ON e.id=b.executor_id WHERE status='completed'
 AND starts>='2024-03-01 00:00+03' AND starts<'2024-03-08 00:00+03' GROUP BY e.organization_id;
PREPARE updates AS UPDATE bookings SET price=price+1 WHERE id BETWEEN 100 AND 1099;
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
\echo before revenue
EXPLAIN (ANALYZE, BUFFERS) EXECUTE revenue;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE revenue;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE revenue;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE revenue;
\echo before updates
SAVEPOINT sample;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE updates;
ROLLBACK TO sample;
SAVEPOINT sample;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE updates;
ROLLBACK TO sample;
SAVEPOINT sample;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE updates;
ROLLBACK TO sample;
SAVEPOINT sample;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE updates;
ROLLBACK TO sample;
CREATE INDEX bench_history ON bookings(customer_id,starts DESC);
CREATE INDEX bench_upcoming ON bookings(executor_id,starts) WHERE status='confirmed';
CREATE INDEX bench_revenue ON bookings(starts) INCLUDE(executor_id,price) WHERE status='completed';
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
\echo after revenue
EXPLAIN (ANALYZE, BUFFERS) EXECUTE revenue;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE revenue;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE revenue;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE revenue;
\echo after updates
SAVEPOINT sample;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE updates;
ROLLBACK TO sample;
SAVEPOINT sample;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE updates;
ROLLBACK TO sample;
SAVEPOINT sample;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE updates;
ROLLBACK TO sample;
SAVEPOINT sample;
EXPLAIN (ANALYZE, BUFFERS) EXECUTE updates;
ROLLBACK TO sample;
DEALLOCATE ALL;
ROLLBACK;
