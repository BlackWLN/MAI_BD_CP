BEGIN;
UPDATE executor_services SET price=65000 WHERE service_id=-1 AND executor_id=-1;
DO $$
BEGIN
 ASSERT (SELECT price FROM bookings WHERE id=-1)=50000;
 ASSERT (SELECT count(*) FROM booking_pets WHERE booking_id=-1)=2;
END $$;
ROLLBACK;
