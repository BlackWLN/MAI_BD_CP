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
