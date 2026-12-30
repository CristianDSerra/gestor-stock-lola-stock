CREATE TABLE IF NOT EXISTS proveedores (
    id          INTEGER      PRIMARY KEY,
    nombre      VARCHAR(100) NOT NULL,
    direccion   VARCHAR(150) NOT NULL DEFAULT '',
    email       VARCHAR(120) NOT NULL DEFAULT '',
    telefono    VARCHAR(40)  NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS proveedores_nombre_unico ON proveedores (lower(nombre));

CREATE TABLE IF NOT EXISTS productos (
    id                 INTEGER       PRIMARY KEY,
    nombre             VARCHAR(120)  NOT NULL,
    cantidad           NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (cantidad >= 0),
    alerta             NUMERIC(12,2)                    CHECK (alerta >= 0),
    precio             NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (precio >= 0),
    proveedor_id       INTEGER REFERENCES proveedores (id) ON UPDATE CASCADE ON DELETE RESTRICT,
    ultima_reposicion  DATE          NOT NULL DEFAULT CURRENT_DATE
);
