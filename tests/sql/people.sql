BEGIN;
DO $$
DECLARE uid int;
BEGIN
 INSERT INTO customers(name,email) VALUES('Тест','control@example.test') RETURNING id INTO uid;
 INSERT INTO species VALUES(-999,'Тестовый вид');
 INSERT INTO pets(name,species_id,customer_id) VALUES('Бим',-999,uid);
 BEGIN
  INSERT INTO customers(name,email) VALUES('Второй','control@example.test');
  RAISE EXCEPTION 'Дубль email';
 EXCEPTION WHEN unique_violation THEN NULL; END;
 BEGIN
  INSERT INTO pets(name,species_id,customer_id) VALUES('Бим',-999,-99999);
  RAISE EXCEPTION 'Неизвестный владелец';
 EXCEPTION WHEN foreign_key_violation THEN NULL; END;
END $$;
ROLLBACK;
