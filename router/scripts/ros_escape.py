"""Convierte un .rsc en UTF-8 al formato que acepta RouterOS: bytes no ASCII (emojis, tildes) -> \\XX.

Uso: python ros_escape.py entrada_utf8.rsc salida.rsc
"""
import sys

BARRA = chr(92)

datos = open(sys.argv[1], "rb").read()
salida = "".join(chr(b) if b < 128 else BARRA + format(b, "02X") for b in datos)
open(sys.argv[2], "w", newline="\n").write(salida)
