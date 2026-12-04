import sqlite3
from pathlib import Path

ruta = Path(__file__).parent / "instance" / "locamal.sqlite"
c = sqlite3.connect(ruta)
c.execute("PRAGMA foreign_keys = ON")

existe = c.execute(
    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='subtipos_prenda'"
).fetchone()
if existe and c.execute("SELECT COUNT(*) FROM subtipos_prenda").fetchone()[0] > 0:
    raise SystemExit("subtipos_prenda ya tiene datos: no se toca.")

c.execute("DROP TABLE IF EXISTS subtipos_prenda")
c.execute("""CREATE TABLE subtipos_prenda (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo_prenda_id INTEGER NOT NULL REFERENCES tipos_prenda(id),
    padre_id INTEGER REFERENCES subtipos_prenda(id),
    nombre TEXT NOT NULL,
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
)""")
c.execute("""CREATE UNIQUE INDEX ux_subtipo_nombre
    ON subtipos_prenda (tipo_prenda_id, COALESCE(padre_id, 0), nombre)""")
c.commit()
print("Tabla subtipos_prenda creada.")