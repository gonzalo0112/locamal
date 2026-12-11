import hmac, hashlib

SECRET_KEY = b"e357de96a89682561e2d531fe39bf8b2c83936b7943b17957f8708e41fa85bce"

def firmar(contenido):
    return hmac.new(SECRET_KEY, contenido, hashlib.sha256).hexdigest()

contenido = b"usuario_id=1"
firma = firmar(contenido)
print("Firma original:", firma)

# El servidor verifica una cookie que llega
def es_valida(contenido, firma_recibida):
    return hmac.compare_digest(firmar(contenido), firma_recibida)

print(es_valida(b"usuario_id=1", firma))   # ¿qué esperás?
print(es_valida(b"usuario_id=2", firma))   # ¿y acá? (alguien cambió el contenido)