from PIL import Image, ImageChops

img = Image.open("logo.png").convert("RGB")
fondo = Image.new("RGB", img.size, (255, 255, 255))
caja = ImageChops.difference(img, fondo).getbbox()   # zona que no es blanca
img.crop(caja).save("static/img/logo.png")