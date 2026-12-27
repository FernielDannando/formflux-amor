"""Build a private/offline WebGL viewer from FormFlux's original rose geometry."""
from pathlib import Path
import base64
import json
import numpy as np
from episodes.rose import Rose

LANGUAGES = [
    ("Español", "Te amo"), ("English", "I love you"),
    ("Français", "Je t’aime"), ("Italiano", "Ti amo"),
    ("Português", "Eu te amo"), ("Deutsch", "Ich liebe dich"),
    ("Nederlands", "Ik hou van jou"), ("Svenska", "Jag älskar dig"),
    ("Norsk", "Jeg elsker deg"), ("Dansk", "Jeg elsker dig"),
    ("Suomi", "Rakastan sinua"), ("Íslenska", "Ég elska þig"),
    ("Polski", "Kocham cię"), ("Čeština", "Miluji tě"),
    ("Slovenčina", "Ľúbim ťa"), ("Română", "Te iubesc"),
    ("Magyar", "Szeretlek"), ("Hrvatski", "Volim te"),
    ("Türkçe", "Seni seviyorum"), ("Ελληνικά", "Σ’ αγαπώ"),
    ("Русский", "Я тебя люблю"), ("Українська", "Я тебе кохаю"),
    ("Български", "Обичам те"), ("Gaeilge", "Tá grá agam duit"),
    ("Cymraeg", "Rwy’n dy garu di"), ("Euskara", "Maite zaitut"),
    ("Català", "T’estimo"), ("Galego", "Quérote"),
    ("Esperanto", "Mi amas vin"), ("العربية", "أحبك"),
    ("עברית", "אני אוהב אותך"), ("हिन्दी", "मैं तुमसे प्यार करता हूँ"),
    ("বাংলা", "আমি তোমাকে ভালোবাসি"), ("اردو", "میں تم سے محبت کرتا ہوں"),
    ("中文", "我爱你"), ("日本語", "愛してる"),
    ("한국어", "사랑해"), ("Tiếng Việt", "Anh yêu em"),
    ("ไทย", "ผมรักคุณ"), ("Bahasa Indonesia", "Aku cinta kamu"),
    ("Filipino", "Mahal kita"), ("Kiswahili", "Nakupenda"),
]

def encode(array, dtype):
    return base64.b64encode(np.asarray(array, dtype=dtype).tobytes()).decode("ascii")

def mesh():
    parts = Rose().pose(12.0)
    assert parts["petals"].shape[0] == len(LANGUAGES) == 42
    vertices, indices, metadata = [], [], []
    offset = 0
    for part, sheets in parts.items():
        for i, grid in enumerate(sheets):
            u, v = grid.shape[:2]
            # Smooth normals on the same curved sheets used by the animation.
            du = np.gradient(grid, axis=0)
            dv = np.gradient(grid, axis=1)
            n = np.cross(du, dv)
            n = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-8)
            uv = np.stack(np.meshgrid(np.linspace(0, 1, u), np.linspace(0, 1, v), indexing="ij"), axis=-1)
            layer = i if part == "petals" else 42
            vertices.append(np.column_stack([grid.reshape(-1, 3), n.reshape(-1, 3), uv.reshape(-1, 2), np.full(u*v, layer)]))
            a = (offset + np.arange(u-1)[:, None]*v + np.arange(v-1)[None, :]).ravel()
            b = a + v
            indices.append(np.stack([a, b, a+1, b, b+1, a+1], axis=1).ravel())
            if part == "petals":
                mid = grid[u//2, v//2]
                normal = n[u//2, v//2]
                if np.dot(normal, mid - np.array([0, 0.3, 0])) < 0:
                    normal = -normal
                metadata.append({"language": LANGUAGES[i][0], "phrase": LANGUAGES[i][1],
                                 "center": np.mean(grid.reshape(-1,3), axis=0).tolist(),
                                 "normal": normal.tolist()})
            offset += u*v
    verts = np.concatenate(vertices)
    inds = np.concatenate(indices)
    assert np.isfinite(verts).all() and inds.max() < len(verts)
    return {"vertices": encode(verts, "<f4"), "indices": encode(inds, "<u4"), "petals": metadata,
            "vertexCount": len(verts), "triangleCount": len(inds)//3}

def main():
    root = Path(__file__).resolve().parent
    template = (root / "rosa_interactiva_template.html").read_text(encoding="utf-8")
    assert template.count("__ROSE_DATA__") == 1
    license_text = (root / "LICENSE").read_text(encoding="utf-8").replace("--", "- -")
    page = template.replace("__ROSE_DATA__", json.dumps(mesh(), ensure_ascii=True, separators=(",", ":")))
    page = page.replace("__ORIGINAL_LICENSE__", license_text)
    dest = root / "out" / "rosa_interactiva.html"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(page, encoding="utf-8")
    print(f"Visor creado: {dest} ({dest.stat().st_size:,} bytes)")

if __name__ == "__main__":
    main()
