import zipfile
import glob
import ijson
import json

ruta = glob.glob("data/raw/*.zip")[0]
with zipfile.ZipFile(ruta) as z:
    with z.open(z.infolist()[0]) as f:
        rec = next(ijson.items(f, "records.item.compiledRelease"))
with open("data/ejemplo.json", "w", encoding="utf-8") as out:
    json.dump(rec, out, ensure_ascii=False, indent=2, default=str)
print("Listo: data/ejemplo.json")