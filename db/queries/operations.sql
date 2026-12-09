-- 1. Предложения для собак
SELECT v.* FROM v_offers v JOIN service_species s USING(service_id)
WHERE s.species_id=-1 ORDER BY price,executor_id LIMIT 20;
-- 2. Животные в заказе
SELECT b.id,b.price,array_agg(p.name ORDER BY p.id)
FROM bookings b JOIN booking_pets bp ON bp.booking_id=b.id JOIN pets p ON p.id=bp.pet_id
WHERE b.customer_id=-1 GROUP BY b.id ORDER BY b.starts DESC LIMIT 20;
-- 3. Открытые заказы, помещающиеся в смену кандидата
WITH candidates AS (
 SELECT b.id,b.starts,b.starts+make_interval(mins=>t.minutes) AS finish,t.executor_id
 FROM bookings b JOIN executor_services t USING(service_id)
 WHERE b.status='searching' AND t.executor_id=-2
)
SELECT c.* FROM candidates c
WHERE EXISTS(SELECT FROM shifts WHERE executor_id=c.executor_id AND starts<=c.starts AND ends>=c.finish)
 AND NOT EXISTS(SELECT FROM booking_exclusions WHERE booking_id=c.id AND executor_id=c.executor_id)
 AND NOT EXISTS(SELECT FROM bookings WHERE executor_id=c.executor_id AND status<>'cancelled'
                AND starts<c.finish AND ends>c.starts);
-- 4. Исполнители без выполненных заказов
SELECT e.id,e.name FROM executors e LEFT JOIN v_bookings b
 ON e.id=b.executor_id AND b.status='completed' AND local_day BETWEEN '2026-01-01' AND '2026-01-31'
WHERE b.id IS NULL;
-- 5. Отмены среди закрытых заявок без смены исполнителя
SELECT service_id,round(100.0*count(*) FILTER(WHERE status='cancelled')/count(*),2) AS cancel_pct
FROM bookings b WHERE status IN ('completed','cancelled')
AND NOT EXISTS(SELECT FROM bookings n WHERE n.rematched_from_id=b.id)
GROUP BY service_id HAVING count(*)>=3;
-- 6. Повторные подборы по организациям
SELECT b.organization_id,count(*) FROM v_bookings b
WHERE EXISTS(SELECT FROM bookings n WHERE n.rematched_from_id=b.id) GROUP BY b.organization_id;
