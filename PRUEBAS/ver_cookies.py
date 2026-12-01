import base64

valor = "eyJ1c3VhcmlvX2lkIjoxfQ.awyQUg.P2rCNK_ISDAI9de_eSCZuNIMTWk"
payload = valor.split(".")[0]
payload += "=" * (-len(payload) % 4)   # restaura el relleno que se quitó
print(base64.urlsafe_b64decode(payload))