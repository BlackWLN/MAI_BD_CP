BEGIN;
DO $$
BEGIN
 BEGIN
   INSERT INTO booking_pets VALUES(-1,-3);
   RAISE EXCEPTION 'Чужой питомец принят';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
   UPDATE pets SET customer_id=-2 WHERE id=-1;
   RAISE EXCEPTION 'Владелец изменён';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
   INSERT INTO booking_exclusions VALUES(-1,-1);
   RAISE EXCEPTION 'Исполнитель уже назначен';
 EXCEPTION WHEN check_violation THEN NULL; END;
 INSERT INTO booking_exclusions VALUES(-3,-2);
 BEGIN
   UPDATE bookings SET executor_id=-2,status='confirmed' WHERE id=-3;
   RAISE EXCEPTION 'Исключённый исполнитель принят';
 EXCEPTION WHEN check_violation THEN NULL; END;
 UPDATE bookings SET executor_id=-1,status='confirmed', starts='2026-01-05 11:00+03' WHERE id=-3;
 BEGIN
   UPDATE bookings SET starts='2026-01-05 10:30+03' WHERE id=-3;
   RAISE EXCEPTION 'Конфликт не обнаружен';
 EXCEPTION WHEN exclusion_violation THEN NULL; END;
 UPDATE bookings SET status='cancelled' WHERE id=-1;
 UPDATE bookings SET starts='2026-01-05 10:30+03' WHERE id=-3;
END $$;
ROLLBACK;
