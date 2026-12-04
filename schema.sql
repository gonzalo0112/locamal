DROP TABLE IF EXISTS detalle_venta;
DROP TABLE IF EXISTS ventas;
DROP TABLE IF EXISTS subtipos_prenda;
DROP TABLE IF EXISTS tipos_prenda;
DROP TABLE IF EXISTS clientes;
DROP TABLE IF EXISTS usuarios;

CREATE TABLE usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    telefono TEXT,
    email TEXT,
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

CREATE TABLE tipos_prenda (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

CREATE TABLE subtipos_prenda (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo_prenda_id INTEGER NOT NULL REFERENCES tipos_prenda(id),
    nombre TEXT NOT NULL,
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    UNIQUE (tipo_prenda_id, nombre)
);

CREATE TABLE ventas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    forma_pago TEXT NOT NULL,
    total INTEGER NOT NULL CHECK (total >= 0)
);

CREATE TABLE detalle_venta (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    venta_id INTEGER NOT NULL REFERENCES ventas(id) ON DELETE CASCADE,
    tipo_prenda_id INTEGER NOT NULL REFERENCES tipos_prenda(id),
    subtipo_prenda_id INTEGER REFERENCES subtipos_prenda(id),
    descripcion TEXT,
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unitario INTEGER NOT NULL CHECK (precio_unitario >= 0)
);  

INSERT INTO tipos_prenda (nombre) VALUES ('Pollera'), ('Top'), ('Cubre bota');