BEGIN;
DO $$
BEGIN
 INSERT INTO organizations VALUES(-999,'Тестовый салон');
 INSERT INTO executors VALUES(-999,-999,'Первый'),(-998,-999,'Второй');
 INSERT INTO services VALUES(-999,'Учебная услуга');
 INSERT INTO executor_services VALUES(-999,-999,10000,60),(-998,-999,20000,60);
 BEGIN
  INSERT INTO executor_services VALUES(-999,-999,20000,60);
  RAISE EXCEPTION 'Дубль тарифа';
 EXCEPTION WHEN unique_violation THEN NULL; END;
 BEGIN
  UPDATE executor_services SET price=-10 WHERE service_id=-999;
  RAISE EXCEPTION 'Отрицательная цена';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
  INSERT INTO shifts VALUES(-999,now(),now());
  RAISE EXCEPTION 'Пустая смена';
 EXCEPTION WHEN check_violation THEN NULL; END;
END $$;
ROLLBACK;
