ALTER TABLE bookings ADD CONSTRAINT no_double_booking EXCLUDE USING gist
 (executor_id WITH =, tstzrange(starts,ends,'[)') WITH &&)
 WHERE (executor_id IS NOT NULL AND status <> 'cancelled');

DO $$
BEGIN
 IF EXISTS(SELECT FROM booking_pets bp JOIN bookings b ON b.id=bp.booking_id
           JOIN pets p ON p.id=bp.pet_id WHERE p.customer_id<>b.customer_id)
 OR EXISTS(SELECT FROM bookings b JOIN booking_exclusions x
           ON x.booking_id=b.id AND x.executor_id=b.executor_id) THEN
   RAISE EXCEPTION 'Проверьте владельцев и исключения до обновления';
 END IF;
END $$;

CREATE FUNCTION fixed_owner() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.customer_id<>NEW.customer_id THEN
  RAISE EXCEPTION 'Смена владельца запрещена' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER pet_owner BEFORE UPDATE OF customer_id ON pets FOR EACH ROW EXECUTE FUNCTION fixed_owner();
CREATE TRIGGER order_owner BEFORE UPDATE OF customer_id ON bookings FOR EACH ROW EXECUTE FUNCTION fixed_owner();

CREATE FUNCTION validate_pet() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT FROM pets p JOIN bookings b USING(customer_id)
     WHERE b.id=NEW.booking_id AND p.id=NEW.pet_id) THEN
    RAISE EXCEPTION 'Питомец другого клиента' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER only_own_pets BEFORE INSERT OR UPDATE ON booking_pets FOR EACH ROW EXECUTE FUNCTION validate_pet();

CREATE FUNCTION validate_assignment() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE assigned int;
BEGIN
 IF TG_TABLE_NAME='bookings' THEN
   IF NOT EXISTS(SELECT FROM booking_exclusions WHERE booking_id=NEW.id AND executor_id=NEW.executor_id)
   THEN RETURN NEW; END IF;
 ELSE
   SELECT executor_id INTO assigned FROM bookings WHERE id=NEW.booking_id FOR UPDATE;
   IF assigned IS DISTINCT FROM NEW.executor_id THEN RETURN NEW; END IF;
 END IF;
 RAISE EXCEPTION 'Исполнитель исключён' USING ERRCODE='23514';
END $$;
CREATE TRIGGER allowed_executor BEFORE INSERT OR UPDATE OF executor_id ON bookings
 FOR EACH ROW EXECUTE FUNCTION validate_assignment();
CREATE TRIGGER allowed_exclusion BEFORE INSERT OR UPDATE ON booking_exclusions
 FOR EACH ROW EXECUTE FUNCTION validate_assignment();
