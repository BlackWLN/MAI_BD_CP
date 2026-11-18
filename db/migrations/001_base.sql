REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA public;
ALTER DATABASE pawly SET search_path = pawly,public;
ALTER DATABASE pawly SET timezone = 'UTC';
