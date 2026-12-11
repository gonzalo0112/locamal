import sqlite3
from pathlib import Path

c = sqlite3.connect(Path(__file__).parent / "instance" / "locamal.sqlite")
c.row_factory = sqlite3.Row
print([dict(f) for f in c.execute("SELECT * FROM ventas")])
print([dict(f) for f in c.execute("SELECT * FROM detalle_venta")])