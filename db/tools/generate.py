"""Generate repeatable history on a dedicated, seeded Compose project."""

import os
import sys
import psycopg

size = int(sys.argv[1])
if size not in (1200, 100000):
    raise SystemExit("Expected 1200 or 100000")
with psycopg.connect(user="postgres", password=os.environ["OWNER_PASSWORD"]) as c:
    c.execute("SELECT pg_advisory_xact_lock(751031)")
    count = c.execute("SELECT count(*) FROM bookings WHERE id>0").fetchone()[0]
    if count:
        if (
            count == size
            and c.execute(
                "SELECT count(*) FROM customers WHERE email LIKE 'sample-%@example.test'"
            ).fetchone()[0]
            == 500
        ):
            print("Already generated", count)
            sys.exit(0)
        raise SystemExit("Use a fresh dedicated database")
    c.execute("""
    INSERT INTO customers(name,email)
    SELECT 'Клиент '||i,'sample-'||i||'@example.test' FROM generate_series(1,500) i;
    INSERT INTO pets(customer_id,species_id,name)
    SELECT id,-1,(ARRAY['Рэй','Луна','Джек','Сэм'])[1+id%4] FROM customers WHERE id>0;
    INSERT INTO executors(organization_id,name)
    SELECT CASE WHEN i%4=0 THEN -2 ELSE -1 END,'Мастер '||i FROM generate_series(1,60) i;
    INSERT INTO executor_services
    SELECT id,CASE WHEN id%3=0 THEN -1 ELSE -2 END,50000+id%10*5000,60 FROM executors WHERE id>0;
    CREATE TEMP TABLE staff ON COMMIT DROP AS SELECT row_number() OVER(ORDER BY executor_id)-1 AS k,*
        FROM executor_services WHERE executor_id>0;
    CREATE TEMP TABLE clients ON COMMIT DROP AS SELECT row_number() OVER(ORDER BY id)-1 AS k,*
        FROM pets WHERE id>0;
    """)
    c.execute("SELECT set_config('pawly.n',%s,true)", (str(size),))
    c.execute("""
    CREATE TEMP TABLE slots ON COMMIT DROP AS
      SELECT i,t.executor_id,t.service_id,t.price,p.customer_id,p.id AS pet_id,
        timestamptz '2024-01-01 09:00+03' +
          CASE WHEN current_setting('pawly.n')::int=1200 THEN (i/60)*7
               ELSE i/480+2*((i/480)/5) END * interval '24 hours' AS shift_start
      FROM generate_series(0,current_setting('pawly.n')::int-1) i
      JOIN staff t ON t.k=i%60
      JOIN clients p ON p.k=CASE WHEN i%5=0 THEN i%31 ELSE (i*37+i/60)%500 END;
    INSERT INTO shifts SELECT DISTINCT executor_id,shift_start,shift_start+interval '8 hours' FROM slots;
    WITH added AS (
      INSERT INTO bookings(customer_id,executor_id,service_id,starts,ends,price,status)
      SELECT customer_id,executor_id,service_id,
          shift_start+((i/60)%8)*interval '1 hour',shift_start+((i/60)%8+1)*interval '1 hour',
          price-CASE WHEN i<600 THEN 5000 ELSE 0 END,
          CASE WHEN i%11=0 THEN 'cancelled' WHEN i%29=0 THEN 'confirmed' ELSE 'completed' END
      FROM slots ORDER BY i RETURNING id,customer_id
    ) INSERT INTO booking_pets SELECT a.id,p.id FROM added a JOIN clients p USING(customer_id);
    ANALYZE bookings;
    """)
    if c.execute("SELECT to_regclass('pawly.daily_totals')").fetchone()[0]:
        c.execute("REFRESH MATERIALIZED VIEW daily_totals")
    print(
        c.execute(
            "SELECT status,count(*) FROM bookings GROUP BY status ORDER BY status"
        ).fetchall()
    )
