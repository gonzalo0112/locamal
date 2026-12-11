import sqlite3
from datetime import date
from pathlib import Path

base = Path(__file__).parent
destino = base / "backups"
destino.mkdir(exist_ok=True)

origen = sqlite3.connect(base / "instance" / "locamal.sqlite")
copia = sqlite3.connect(destino / f"locamal-{date.today()}.sqlite")
origen.backup(copia)        # copia consistente, aunque la app esté en uso
copia.close()
origen.close()
print("Backup listo.")

for viejo in sorted(destino.glob("locamal-*.sqlite"))[:-30]:
    viejo.unlink()