BEGIN;
SET LOCAL search_path=pawly,public;
SELECT pg_advisory_xact_lock(751031);
-- Отрицательные ключи зарезервированы за контрольным набором.
INSERT INTO customers VALUES (-1,'Анна','anna@example.test'),(-2,'Илья','ilya@example.test') ON CONFLICT DO NOTHING;
INSERT INTO species VALUES (-1,'Собака'),(-2,'Кошка') ON CONFLICT DO NOTHING;
INSERT INTO pets VALUES (-1,-1,-1,'Рекс'),(-2,-1,-1,'Луна'),(-3,-2,-2,'Мята') ON CONFLICT DO NOTHING;
INSERT INTO organizations VALUES (-1,'Лапки'),(-2,'Друг') ON CONFLICT DO NOTHING;
INSERT INTO executors VALUES (-1,-1,'Мария'),(-2,-1,'Алексей'),(-3,-2,'Вера') ON CONFLICT DO NOTHING;
INSERT INTO services VALUES (-1,'Выгул'),(-2,'Груминг') ON CONFLICT DO NOTHING;
INSERT INTO service_species VALUES (-1,-1),(-2,-1),(-2,-2) ON CONFLICT DO NOTHING;
INSERT INTO executor_services VALUES (-1,-1,50000,120),(-2,-1,60000,120),(-2,-2,150000,60),(-3,-2,170000,60) ON CONFLICT DO NOTHING;
INSERT INTO shifts SELECT e,d,d+interval '8 hours' FROM generate_series(-3,-1) e
 CROSS JOIN generate_series(timestamptz '2026-01-05 09:00+03',timestamptz '2026-01-05 09:00+03',interval '1 day') d ON CONFLICT DO NOTHING;
INSERT INTO shifts SELECT e,d,d+interval '8 hours' FROM generate_series(-3,-1) e
 CROSS JOIN generate_series(((now() AT TIME ZONE 'Europe/Moscow')::date + time '09:00') AT TIME ZONE 'Europe/Moscow',
 now()+interval '31 days', interval '24 hours') d ON CONFLICT DO NOTHING;
INSERT INTO bookings(id,customer_id,executor_id,service_id,starts,ends,price,status) VALUES
 (-1,-1,-1,-1,'2026-01-05 09:00+03','2026-01-05 11:00+03',50000,'completed'),
 (-2,-2,-2,-2,'2026-01-05 10:00+03','2026-01-05 11:00+03',150000,'cancelled'),
 (-3,-1,NULL,-1,'2026-01-05 12:00+03','2026-01-05 14:00+03',50000,'searching')
 ON CONFLICT DO NOTHING;
INSERT INTO booking_pets VALUES (-1,-1),(-1,-2),(-2,-3),(-3,-1) ON CONFLICT DO NOTHING;
COMMIT;
