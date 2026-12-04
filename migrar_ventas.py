import sqlite3
from pathlib import Path

ruta = Path(__file__).parent / "instance" / "locamal.sqlite"
c = sqlite3.connect(ruta)
c.execute("PRAGMA foreign_keys = ON")

columnas = [f[1] for f in c.execute("PRAGMA table_info(detalle_venta)")]
if "subtipo_prenda_id" in columnas:
    raise SystemExit("Ya está migrada.")

c.execute("ALTER TABLE detalle_venta "
          "ADD COLUMN subtipo_prenda_id INTEGER REFERENCES subtipos_prenda(id)")
c.commit()
print("Columna subtipo_prenda_id agregada.")