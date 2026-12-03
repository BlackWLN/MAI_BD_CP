-- 2. Животные в заказе
SELECT b.id,b.price,array_agg(p.name ORDER BY p.id)
FROM bookings b JOIN booking_pets bp ON bp.booking_id=b.id JOIN pets p ON p.id=bp.pet_id
WHERE b.customer_id=-1 GROUP BY b.id ORDER BY b.starts DESC LIMIT 20;
