"""Piezas comunes para dibujar los SVG del perfil: escape de texto y fuentes de Google Fonts incrustadas como subset."""
import base64
import re
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
_font_cache = {}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def font_face(family, weight, text, alias):
    """Descarga de Google Fonts solo los glifos de `text` y devuelve un @font-face base64."""
    chars = "".join(sorted(set(text + " ")))
    key = (family, weight, chars)
    if key not in _font_cache:
        q = urllib.parse.urlencode({"family": f"{family}:wght@{weight}", "text": chars})
        req = urllib.request.Request(f"https://fonts.googleapis.com/css2?{q}", headers={"User-Agent": UA})
        css = urllib.request.urlopen(req, timeout=30).read().decode()
        url = re.search(r"url\((https://[^)]+)\)", css).group(1)
        data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30).read()
        _font_cache[key] = base64.b64encode(data).decode()
    return (f"@font-face{{font-family:'{alias}';font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{_font_cache[key]}) format('woff2');}}")


class Fonts:
    """Acumula el texto usado por cada fuente para pedir un subset exacto."""
    def __init__(self):
        self.used = {}

    def t(self, s, fam, w):
        self.used.setdefault((fam, w), []).append(s)
        return esc(s)

    def css(self):
        out = []
        for (fam, w), texts in self.used.items():
            alias = fam.replace(" ", "") + str(w)
            out.append(font_face(fam, w, "".join(texts), alias))
        return "".join(out)


def fam(f, w):
    alias = f.replace(" ", "") + str(w)
    fallback = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" if "Mono" in f else "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
    return f"font-family:'{alias}',{fallback};font-weight:{w}"
