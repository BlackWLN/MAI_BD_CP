# Модель данных

Идентификаторы неизменяемы, внешние ключи используют ON UPDATE NO ACTION. Клиента с питомцами удалять нельзя. Имя владельца определяется его id либо уникальным email. У питомца id определяет владельца, вид и кличку. Вид вынесен в справочник. У исполнителя id определяет организацию и имя.

```mermaid
erDiagram
 customers ||--o{ pets : owns
 species ||--o{ pets : classifies
 organizations ||--o{ executors : employs
 executors ||--o{ shifts : works
 executors ||--o{ executor_services : offers
 services ||--o{ executor_services : priced
 services ||--o{ service_species : supports
 species ||--o{ service_species : available
```

Цена и длительность зависят от всей пары исполнитель–услуга. В таблице совместимости нет неключевых атрибутов. Окончание смены определяется парой исполнитель–начало. При удалении услуги исчезают только зависимые записи совместимости. Действующие тарифы защищают услугу от удаления.

```mermaid
erDiagram
 customers ||--o{ bookings : orders
 executors o|--o{ bookings : performs
 services ||--o{ bookings : requested
 bookings ||--o{ booking_pets : includes
 pets ||--o{ booking_pets : attends
 bookings ||--o{ booking_exclusions : excludes
 executors ||--o{ booking_exclusions : skipped
```

ID заказа определяет заказчика, исполнителя, услугу, интервал, цену на момент записи и статус. Тариф может измениться, поэтому историческая цена относится к заказу. Связи с питомцами и исключения определяются парой ключей. Это устраняет частичные и транзитивные зависимости в основных отношениях (3НФ). Каскадное удаление применяется к связям, не имеющим смысла отдельно от заказа.

В bookings уникальная ссылка rematched_from_id задаёт связь 0..1 к 0..1 между попытками. Для старых заказов она пуста. Аудит хранит снимки заказов и тарифов с ключами внутри JSONB и именем роли соединения. Контакты в этих двух отношениях отсутствуют. Журнал не связан FK с удаляемыми записями.
