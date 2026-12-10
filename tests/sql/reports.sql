BEGIN;
SELECT refresh_totals();
DO $$
BEGIN
 ASSERT (SELECT pct FROM executor_load(-1,'2026-01-05','2026-01-06') WHERE executor_id=-1)=25;
 ASSERT (SELECT kopecks FROM monthly_totals(-1,'2026-01-01','2026-02-01'))=50000;
 ASSERT (SELECT orders FROM monthly_totals(-1,'2026-02-01','2026-03-01'))=0;
 ASSERT (SELECT count(*) FROM v_offers WHERE service_id=-1)=2;
 ASSERT (SELECT delta IS NULL AND cumulative=50000
         FROM monthly_totals(-1,'2026-01-01','2026-03-01') WHERE month_start='2026-01-01');
 ASSERT (SELECT delta=-50000 AND cumulative=50000 AND kopecks=0
         FROM monthly_totals(-1,'2026-01-01','2026-03-01') WHERE month_start='2026-02-01');
 ASSERT (SELECT orders FROM monthly_totals(-1,'2026-01-01','2026-01-05'))=0;
 ASSERT (SELECT orders FROM monthly_totals(-1,'2026-01-05','2026-01-06'))=1;
 ASSERT NOT EXISTS (SELECT FROM monthly_totals(-1,'2026-01-05','2026-01-05'));
 UPDATE bookings SET price=55000 WHERE id=-1;
 ASSERT (SELECT kopecks FROM monthly_totals(-1,'2026-01-01','2026-02-01'))=50000;
 PERFORM refresh_totals();
 ASSERT (SELECT kopecks FROM monthly_totals(-1,'2026-01-01','2026-02-01'))=55000;
END $$;
ROLLBACK;
