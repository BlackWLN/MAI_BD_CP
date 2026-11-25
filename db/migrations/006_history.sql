CREATE TEMP TABLE original ON COMMIT DROP AS SELECT * FROM bookings;
ALTER TABLE bookings ADD COLUMN rematched_from_id int UNIQUE REFERENCES bookings,
 ADD CHECK(rematched_from_id IS DISTINCT FROM id);
DO $$
BEGIN
 IF EXISTS((SELECT * FROM original EXCEPT SELECT id,customer_id,executor_id,service_id,starts,ends,price,status FROM bookings)
    UNION ALL (SELECT id,customer_id,executor_id,service_id,starts,ends,price,status FROM bookings EXCEPT SELECT * FROM original))
 THEN RAISE EXCEPTION 'История изменилась'; END IF;
END $$;
CREATE TABLE audit_log(
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 happened_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 actor text NOT NULL DEFAULT session_user, entity text NOT NULL,
 operation text NOT NULL, before_data jsonb, after_data jsonb
);
CREATE FUNCTION capture_change() RETURNS trigger SECURITY DEFINER LANGUAGE plpgsql
 SET search_path=pg_catalog,pawly AS $$
BEGIN
 INSERT INTO audit_log(entity,operation,before_data,after_data)
 VALUES(TG_TABLE_NAME,TG_OP,to_jsonb(OLD),to_jsonb(NEW));
 RETURN NULL;
END $$;
REVOKE ALL ON FUNCTION capture_change() FROM PUBLIC;
CREATE TRIGGER log_order AFTER INSERT OR UPDATE OR DELETE ON bookings FOR EACH ROW EXECUTE FUNCTION capture_change();
CREATE TRIGGER log_tariff AFTER INSERT OR UPDATE OR DELETE ON executor_services FOR EACH ROW EXECUTE FUNCTION capture_change();
