"""Inserta datos.json en plantilla.html y produce index.html (un solo archivo autocontenido)."""
import json, pathlib
aqui = pathlib.Path(__file__).parent
datos = json.loads((aqui / "datos.json").read_text(encoding="utf-8"))
html = (aqui / "plantilla.html").read_text(encoding="utf-8")
assert html.count("__DATOS__") == 1
(aqui / "index.html").write_text(html.replace("__DATOS__", json.dumps(datos, ensure_ascii=False, separators=(",", ":"))), encoding="utf-8")
print("index.html", (aqui / "index.html").stat().st_size // 1024, "KB")
