CREATE VIEW v_bookings AS
SELECT b.*,e.organization_id,(starts AT TIME ZONE 'Europe/Moscow')::date AS local_day
FROM bookings b LEFT JOIN executors e ON e.id=b.executor_id;

CREATE VIEW v_offers AS
SELECT t.*,s.name AS service,e.name AS executor,o.name AS organization
FROM executor_services t JOIN services s ON t.service_id=s.id
JOIN executors e ON t.executor_id=e.id JOIN organizations o ON o.id=e.organization_id;
GRANT SELECT ON v_bookings,v_offers TO pawly_api;
CREATE INDEX booking_pets_pet ON booking_pets(pet_id);
CREATE INDEX booking_order_history ON bookings(customer_id);
