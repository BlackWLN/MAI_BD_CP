\getenv app_secret APP_PASSWORD
CREATE ROLE pawly_api LOGIN PASSWORD :'app_secret';
GRANT USAGE ON SCHEMA pawly TO pawly_api;
GRANT SELECT ON species,organizations,shifts TO pawly_api;
GRANT SELECT,INSERT,UPDATE,DELETE ON customers,pets,executors,services,executor_services,service_species TO pawly_api;
GRANT SELECT,INSERT ON booking_pets,booking_exclusions TO pawly_api;
GRANT SELECT,INSERT,UPDATE(status,executor_id,price,ends) ON bookings TO pawly_api;
GRANT USAGE ON SEQUENCE customers_id_seq,pets_id_seq,executors_id_seq,services_id_seq,bookings_id_seq TO pawly_api;
