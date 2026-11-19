# Модель данных

Идентификаторы неизменяемы, внешние ключи используют ON UPDATE NO ACTION. Клиента с питомцами удалять нельзя. Имя владельца определяется его id либо уникальным email. У питомца id определяет владельца, вид и кличку. Вид вынесен в справочник. У исполнителя id определяет организацию и имя.

```mermaid
erDiagram
 customers ||--o{ pets : owns
 species ||--o{ pets : classifies
 organizations ||--o{ executors : employs
```
