BEGIN;
DO $$
DECLARE n bigint;
BEGIN
 SELECT count(*) INTO n FROM audit_log;
 BEGIN
   INSERT INTO executor_services VALUES (-3,-1,50000,120);
   UPDATE executor_services SET price=60000 WHERE executor_id=-3 AND service_id=-1;
   DELETE FROM executor_services WHERE executor_id=-3 AND service_id=-1;
   UPDATE bookings SET price=price+1 WHERE id=-1;
   ASSERT (SELECT count(*) FROM audit_log)=n+4;
   RAISE SQLSTATE 'P1234';
 EXCEPTION WHEN SQLSTATE 'P1234' THEN NULL; END;
 ASSERT (SELECT count(*) FROM audit_log)=n;
 ASSERT (SELECT count(*) FROM bookings WHERE id<0 AND rematched_from_id IS NULL)=3;
END $$;
ROLLBACK;
