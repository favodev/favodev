"""Arma la sección de proyectos del README de perfil.

Muestra los repos públicos del usuario que tengan un topic showcase-<categoría>:
  showcase-mcp, showcase-mobile, showcase-web, showcase-desktop, showcase-devops, showcase-experiment
(cualquier otro sufijo, o solo "showcase", va a "More" y su tarjeta no lleva etiqueta).

Cada proyecto es una tarjeta: ícono, etiqueta de categoría, nombre, versión y la descripción del repo.
El diseño se adapta a cuántos haya:
  1 a 15     -> todas las tarjetas a la vista bajo "Projects"
  16 o más   -> carpetas por categoría; una categoría con menos de 3 proyectos va a "More"

Uso:  GITHUB_TOKEN=... python scripts/build_projects.py <usuario> <carpeta assets> <README.md>

De cada repo se toma: nombre para mostrar (el primer título del README, o el alt de su banner),
la primera frase de la descripción, el último release, el lenguaje y el ícono (assets/icon.png,
.github/icon.png, icon.png, assets/logo.png o logo.png). Sin ícono se dibuja un monograma.
Si Pillow está instalado el ícono se achica a 144 px; sin Pillow solo se usan íconos chicos.
"""
import base64
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from svgkit import Fonts, esc, fam  # noqa: E402

USER, ASSETS, README = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
SUBDIR = "projects"
RAW = f"https://raw.githubusercontent.com/{USER}/{USER}/main/{ASSETS.name}/{SUBDIR}"
# topic -> (carpeta, etiqueta de la tarjeta)
TOPICS = {"mcp": ("MCP servers", "MCP"), "mobile": ("Mobile apps", "Mobile"), "web": ("Web & desktop", "Web"),
          "desktop": ("Web & desktop", "Desktop"), "devops": ("DevOps & tools", "DevOps"), "experiment": ("Experiments", "Lab")}
MORE = "More"
FOLDERS = ["MCP servers", "Mobile apps", "Web & desktop", "DevOps & tools", "Experiments", MORE]
FLAT_MAX, MIN_FOLDER = 15, 3
ICON_PATHS = ["assets/icon.png", ".github/icon.png", "icon.png", "assets/logo.png", "logo.png"]
START, END = "<!-- projects:start -->", "<!-- projects:end -->"
NOW = datetime.now(timezone.utc)

MINT = "#3df2b0"
GLOW = ["#6e6ade", "#14b8a6", "#f2555a", "#ff8a3d", "#4c7dff", "#a35ee0", "#ffc53d", "#34c27a", "#1fa2ff", "#e0559f"]
SHEEN = ".sh{animation:sh 9s ease-in-out infinite both}@keyframes sh{0%{transform:translateX(0) skewX(-20deg)}12%,100%{transform:translateX(DXpx) skewX(-20deg)}}"
PULSE = (".nw{animation:nw 2.2s ease-out infinite;transform-box:fill-box;transform-origin:center}"
         "@keyframes nw{0%{opacity:.7;transform:scale(1)}80%,100%{opacity:0;transform:scale(2.4)}}")


# ------------------------------------------------------------------ datos
def gql(query, variables=None):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json", "User-Agent": "profile-readme-builder"},
    )
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]


REPOS = """query($login: String!, $after: String) {
  user(login: $login) {
    repositories(first: 100, after: $after, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name url description isArchived createdAt stargazerCount
        primaryLanguage { name color }
        repositoryTopics(first: 30) { nodes { topic { name } } }
        latestRelease { tagName publishedAt }
      }
    }
  }
}"""


def showcased():
    out, after = [], None
    while True:
        page = gql(REPOS, {"login": USER, "after": after})["user"]["repositories"]
        for r in page["nodes"]:
            topics = [t["topic"]["name"] for t in r["repositoryTopics"]["nodes"]]
            tags = [t for t in topics if t == "showcase" or t.startswith("showcase-")]
            if tags and not r["isArchived"] and r["name"] != USER:
                r["cat"], r["label"] = TOPICS.get(tags[0].removeprefix("showcase").lstrip("-"), (MORE, ""))
                out.append(r)
        if not page["pageInfo"]["hasNextPage"]:
            return out
        after = page["pageInfo"]["endCursor"]


def details(repos):
    """README y qué ruta de ícono existe, para todos los repos en pocas consultas."""
    info = {}
    for i in range(0, len(repos), 20):
        parts = []
        for k, r in enumerate(repos[i:i + 20]):
            icons = " ".join(f'i{n}: object(expression: {json.dumps("HEAD:" + p)}) {{ ... on Blob {{ byteSize }} }}' for n, p in enumerate(ICON_PATHS))
            parts.append(f'r{k}: repository(owner: $login, name: {json.dumps(r["name"])}) {{'
                         ' readme: object(expression: "HEAD:README.md") { ... on Blob { text } }'
                         f' {icons} }}')
        data = gql("query($login: String!) {" + " ".join(parts) + "}", {"login": USER})
        for k, r in enumerate(repos[i:i + 20]):
            info[r["name"]] = data[f"r{k}"]
    return info


def plain(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    return re.sub(r"<[^>]+>|[*_`]", "", s).strip()


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def display_name(repo, readme):
    """Primer título del README; si no hay, el alt del banner cuando se parece al nombre del repo."""
    m = re.search(r"^#\s+(.+)$", readme, re.M) or re.search(r"<h1[^>]*>(.*?)</h1>", readme, re.S | re.I)
    if m and 0 < len(plain(m.group(1))) <= 24:
        return plain(m.group(1))
    for alt in re.findall(r'<img[^>]*\salt="([^"]+)"', readme) + re.findall(r"!\[([^\]]+)\]", readme):
        cand = re.split(r"\s*[:|–—]\s*| - ", alt)[0].strip()
        if 0 < len(cand) <= 24 and norm(cand) and (norm(cand) in norm(repo) or norm(repo) in norm(cand)):
            return cand
    return repo


def icon_data(repo, extra):
    path = next((p for n, p in enumerate(ICON_PATHS) if extra.get(f"i{n}")), None)
    if not path:
        return None
    try:
        raw = urllib.request.urlopen(urllib.request.Request(
            f"https://raw.githubusercontent.com/{USER}/{repo}/HEAD/{path}", headers={"User-Agent": "profile-readme-builder"}), timeout=30).read()
    except OSError as e:
        print(f"  {repo}: no se pudo bajar {path} ({e}), va con monograma")
        return None
    try:
        from PIL import Image
    except ImportError:
        if len(raw) > 60_000:
            print(f"  {repo}: {path} pesa {len(raw)//1024} KB y no hay Pillow para achicarlo, va con monograma")
            return None
        return "data:image/png;base64," + base64.b64encode(raw).decode()
    try:
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        im.thumbnail((144, 144), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "PNG", optimize=True)
    except Exception as e:  # imagen dañada o en un formato raro: mejor un monograma que romper el perfil
        print(f"  {repo}: {path} no se pudo leer ({e}), va con monograma")
        return None
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def when(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def load():
    repos = showcased()
    extra = details(repos) if repos else {}
    projects = []
    for r in repos:
        x = extra[r["name"]]
        readme = (x.get("readme") or {}).get("text") or ""
        rel = r["latestRelease"]
        lang = r["primaryLanguage"] or {}
        projects.append({
            "repo": r["name"], "url": r["url"], "cat": r["cat"], "label": r["label"], "title": display_name(r["name"], readme),
            "tag": re.split(r"(?<=[.!?])\s", (r["description"] or "").strip(), maxsplit=1)[0],
            "lang": lang.get("name") or "", "lang_color": lang.get("color") or "#8b949e",
            "release": rel["tagName"] if rel else None, "date": when(rel["publishedAt"] if rel else r["createdAt"]),
            "icon": icon_data(r["name"], x),
        })
    projects.sort(key=lambda p: p["date"], reverse=True)
    return projects


# ------------------------------------------------------------------ dibujo
def theme(dark):
    return dict(page="#0d1117" if dark else "#ffffff", tile="#11161d" if dark else "#f6f8fa", line="#262d36" if dark else "#d8dee4",
                ink="#e6edf3" if dark else "#1f2328", mut="#8b949e" if dark else "#59636e", soft="#21262d" if dark else "#eaeef2")


def clip(s, n):
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def wrap(text, n, lines=2):
    """Corta el texto en líneas de hasta n caracteres; si sobra, la última termina en …."""
    out, cur = [], ""
    for w in text.split():
        if not cur or len(cur) + 1 + len(w) <= n:
            cur = f"{cur} {w}".strip()
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = clip(out[-1] + " …", n) if len(out[-1]) + 2 <= n else clip(out[-1] + "  ", n)
    return out


class Svg:
    """Un SVG con sus fuentes, su CSS y los íconos de proyecto que usa (cada uno se incrusta una sola vez)."""
    def __init__(self):
        self.F, self.css, self.icons = Fonts(), [], {}

    def icon(self, p, uid, x, y, s, sheen=None):
        r = s * 0.225
        out = f'<defs><clipPath id="{uid}c"><rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{r:.1f}"/></clipPath>'
        if not p["icon"]:
            glow = GLOW[int(hashlib.md5(p["repo"].encode()).hexdigest(), 16) % len(GLOW)]
            out += (f'<linearGradient id="{uid}g" x1="0" y1="0" x2=".9" y2="1"><stop offset="0" stop-color="#2a3142"/><stop offset="1" stop-color="#10141c"/></linearGradient>'
                    f'<radialGradient id="{uid}r" cx=".9" cy="1" r="1"><stop offset="0" stop-color="{glow}" stop-opacity=".85"/><stop offset=".65" stop-color="{glow}" stop-opacity="0"/></radialGradient>'
                    f'<linearGradient id="{uid}h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>')
        if sheen is not None:
            out += f'<linearGradient id="{uid}s" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".4"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        out += f'</defs><g clip-path="url(#{uid}c)">'
        if p["icon"]:
            sym = "ic" + str(len(self.icons)) if p["repo"] not in self.icons else self.icons[p["repo"]][0]
            self.icons[p["repo"]] = (sym, p["icon"])
            out += f'<use href="#{sym}" x="{x}" y="{y}" width="{s}" height="{s}"/>'
        else:
            letter = (re.findall(r"[A-Za-z0-9]", p["title"]) or ["?"])[0].upper()
            out += (f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="url(#{uid}g)"/><rect x="{x}" y="{y}" width="{s}" height="{s}" fill="url(#{uid}r)"/>'
                    f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="url(#{uid}h)"/>'
                    f'<text x="{x+s/2}" y="{y+s*0.69:.1f}" text-anchor="middle" fill="#ffffff" style="{fam("Geist",600)};font-size:{s*0.5:.1f}px">{self.F.t(letter,"Geist",600)}</text>')
        if sheen is not None:
            out += f'<rect class="sh" style="animation-delay:{sheen:.2f}s" x="{x-s}" y="{y-8}" width="{s*0.5:.0f}" height="{s+16}" fill="url(#{uid}s)"/>'
        return out + f'</g><rect x="{x+.5}" y="{y+.5}" width="{s-1}" height="{s-1}" rx="{r:.1f}" fill="none" stroke="#ffffff" stroke-opacity=".14"/>'

    def save(self, path, w, h, body, title):
        syms = "".join(f'<symbol id="{sym}" viewBox="0 0 144 144"><image href="{uri}" width="144" height="144"/></symbol>' for sym, uri in self.icons.values())
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
               f'<title>{esc(title)}</title><style>{self.F.css()}{"".join(self.css)}</style>'
               + (f"<defs>{syms}</defs>" if syms else "") + f"{body}</svg>")
        path.write_text(svg, encoding="utf-8")


def is_new(p):
    return bool(p["release"]) and NOW - p["date"] < timedelta(days=30)


def tile(p, i, dark, out):
    """Tarjeta de proyecto: ícono, etiqueta de categoría, nombre, versión y dos líneas de descripción."""
    g, c = Svg(), theme(dark)
    F = g.F
    W, H = 202, 144  # 3 px libres arriba y abajo para separar las filas
    g.css += [SHEEN.replace("DX", "110"), PULSE]
    o = [f'<rect x=".5" y="3.5" width="{W-1}" height="{H-7}" rx="14" fill="{c["tile"]}" stroke="{c["line"]}"/>',
         g.icon(p, "t", 16, 18, 44, sheen=0.4 + i * 0.08)]
    if is_new(p):
        o.append(f'<circle class="nw" cx="58" cy="20" r="6.5" fill="{MINT}"/>'
                 f'<circle cx="58" cy="20" r="6.5" fill="{MINT}" stroke="{c["page"]}" stroke-width="2.5"/>')
    if p["label"]:
        fill, ink = ("#388bfd", "#58a6ff") if dark else ("#0969da", "#0969da")
        lw = len(p["label"]) * 6.3 + 18
        o.append(f'<rect x="{W-16-lw:.1f}" y="20" width="{lw:.1f}" height="21" rx="10.5" fill="{fill}" fill-opacity="{.16 if dark else .1}" '
                 f'stroke="{fill}" stroke-opacity="{.45 if dark else .3}"/>'
                 f'<text x="{W-16-lw/2:.1f}" y="34.5" text-anchor="middle" fill="{ink}" style="{fam("Geist Mono",400)};font-size:10.5px">{F.t(p["label"],"Geist Mono",400)}</text>')
    o.append(f'<text x="16" y="88" fill="{c["ink"]}" style="{fam("Geist",600)};font-size:14.5px">{F.t(clip(p["title"], 17),"Geist",600)}</text>')
    meta = clip(p["release"] or p["lang"] or "", 10)
    if meta:
        mw = len(meta) * 5.9 + 10
        o.append(f'<circle cx="{W-16-mw+3:.1f}" cy="83.5" r="3" fill="{p["lang_color"]}"/>'
                 f'<text x="{W-16-mw+10:.1f}" y="87" fill="{c["mut"]}" style="{fam("Geist Mono",400)};font-size:9.5px">{F.t(meta,"Geist Mono",400)}</text>')
    for k, line in enumerate(wrap(p["tag"], 31)):
        o.append(f'<text x="16" y="{108+k*15}" fill="{c["mut"]}" style="{fam("Geist",400)};font-size:11.5px">{F.t(line,"Geist",400)}</text>')
    g.save(out / f'tile-{p["repo"]}-{"dark" if dark else "light"}.svg', W, H, "".join(o), f'{p["title"]}: {p["tag"]}')


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def header(name, items, dark, out, minis=True):
    """Cabecera de carpeta: nombre, cuántos tiene y sus íconos en miniatura (se ven con la carpeta cerrada)."""
    g, c = Svg(), theme(dark)
    F = g.F
    W, H = (800 if minis else 840), 34  # la de carpeta deja sitio al triángulo del <summary>
    tw = len(name) * 8.2 + 12
    o = [f'<text x="2" y="22" fill="{c["ink"]}" style="{fam("Geist",600)};font-size:15px">{F.t(name,"Geist",600)}</text>'
         f'<rect x="{tw:.0f}" y="8" width="26" height="18" rx="9" fill="{c["soft"]}"/>'
         f'<text x="{tw+13:.0f}" y="21" text-anchor="middle" fill="{c["mut"]}" style="{fam("Geist Mono",400)};font-size:10.5px">{F.t(str(len(items)),"Geist Mono",400)}</text>']
    n = min(len(items), 12) if minis else 0
    more = len(items) - n if minis else 0
    x = W - 4 - (34 if more else 0) - n * 22
    o.append(f'<path d="M{tw+38:.0f} 17H{x-10:.0f}" stroke="{c["line"]}"/>')
    for k, p in enumerate(items[:n]):
        o.append(g.icon(p, f"m{k}", x + k * 22, 7, 20))
    if more:
        o.append(f'<text x="{W-4}" y="21" text-anchor="end" fill="{c["mut"]}" style="{fam("Geist Mono",400)};font-size:10.5px">{F.t(f"+{more}","Geist Mono",400)}</text>')
    g.save(out / f'head-{slug(name)}-{"dark" if dark else "light"}.svg', W, H, "".join(o), f"{name}: {len(items)} projects")


# ------------------------------------------------------------------ README
def pic(base, alt, width, extra=""):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{RAW}/{base}-dark.svg">'
            f'<img alt="{esc(alt)}" src="{RAW}/{base}-light.svg" width="{width}"{extra}></picture>')


def dock(items):
    return "<p>\n" + "\n".join(f'<a href="{p["url"]}" title="{esc(p["title"] + ": " + p["tag"] if p["tag"] else p["title"])}">{pic("tile-" + p["repo"], p["title"], 202)}</a>'
                               for p in items) + "\n</p>"


def build(projects, out):
    if not projects:
        return ""
    newest = projects[0]
    blocks = []
    for dark in (True, False):
        for i, p in enumerate(projects):
            tile(p, i % 12, dark, out)
    if len(projects) <= FLAT_MAX:
        for dark in (True, False):
            header("Projects", projects, dark, out, minis=False)
        blocks.append(pic("head-projects", f"Projects: {len(projects)}", "100%"))
        blocks.append(dock(projects))
        return "\n\n".join(blocks)
    groups = {}
    for p in projects:
        groups.setdefault(p["cat"], []).append(p)
    for name, items in list(groups.items()):
        if name != MORE and len(items) < MIN_FOLDER:
            groups.setdefault(MORE, []).extend(groups.pop(name))
    order = [n for n in FOLDERS if n in groups]
    for name in order:
        items = sorted(groups[name], key=lambda p: p["date"], reverse=True)
        for dark in (True, False):
            header(name, items, dark, out)
        opened = " open" if newest in items else ""  # se abre la carpeta del proyecto más nuevo
        summary = pic("head-" + slug(name), f"{name}: {len(items)}", "94%", ' align="absmiddle"')
        blocks.append(f"<details{opened}><summary>{summary}</summary>\n{dock(items)}\n</details>")
    return "\n\n".join(blocks)


def versioned(text):
    """Le pone a cada imagen propia del README una marca con su contenido (?v=...), para que el navegador no muestre una copia vieja."""
    base = f"https://raw.githubusercontent.com/{USER}/{USER}/main/{ASSETS.name}/"

    def mark(m):
        f = ASSETS / m[1]
        return f"{base}{m[1]}?v={hashlib.sha256(f.read_bytes()).hexdigest()[:8]}" if f.is_file() else base + m[1]
    return re.sub(re.escape(base) + r"([\w./-]+)(?:\?v=\w+)?", mark, text)


def main():
    projects = load()
    for p in projects:
        print(f'  {p["repo"]} -> "{p["title"]}" [{p["cat"]}] {p["release"] or "sin release"} ícono={"sí" if p["icon"] else "monograma"}')
    tmp = Path(tempfile.mkdtemp())
    section = build(projects, tmp)
    # solo al final se reemplaza la carpeta y el README, así un error a mitad no deja nada a medias
    dest = ASSETS / SUBDIR
    if dest.exists():
        shutil.rmtree(dest)
    if projects:
        shutil.copytree(tmp, dest)
    text = README.read_text(encoding="utf-8")
    new = f"{START}\n\n{section}\n\n{END}" if section else f"{START}\n{END}"
    if START in text and END in text:
        text = text[:text.index(START)] + new + text[text.index(END) + len(END):]
    else:
        text = text.rstrip("\n") + "\n\n" + new + "\n"
    README.write_text(versioned(text), encoding="utf-8", newline="\n")
    print(f"{len(projects)} proyecto(s) en el README")


if __name__ == "__main__":
    main()
