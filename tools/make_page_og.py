"""Automatic per-page Open Graph cards (1200x630 JPEG) for pages that only have a generic section image.

Design: "Faktakort" (chosen by the site owner on 25 December 2026). Dark canvas with a category accent colour,
Tenant Recipes mark, category pill, headline and a short "why it matters" line on the left; a structured fact card
on the right (Message Center ID and dates for news, CISA KEV / CVE facts for security, tool highlights, recipe,
guide, policy and code facts). Facts come from tools/og_facts.py. All content stays above the bottom 100 px,
which X covers with its title overlay.

Input:  .cache/og-pages.json, written by build_site.py (path, title, content-type kicker, accent, hash).
Output: assets/og/p/<slug>.jpg + assets/og/p/manifest.json (slug -> hash). Committed, so CI does not need Chrome.
Cached: a card is only rendered when its hash (title, kicker, accent, facts, template version) changed.
Exit code 3 = new cards were made, so build.py runs build_site.py again to wire them in. 0 = nothing to do.

Rendering: one headless Chrome process controlled over the DevTools protocol (CDP), reusing a single tab.
Set OG_CHROME_DEBUG=1 to print Chrome's stderr if rendering fails.
"""
import sys, os, json, html, shutil, subprocess, tempfile, pathlib, socket, struct, base64, time, urllib.request
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import site_config as C
import og_facts as F

LIST, OUT = ROOT / ".cache" / "og-pages.json", ROOT / "assets" / "og" / "p"
MAN = OUT / "manifest.json"
MARK = (ROOT / "assets" / "mark.svg").read_text()
DIST = ROOT / "dist"
E = lambda s: html.escape(str(s), quote=True)

# kind -> (accent, secondary accent)
PALETTE = {
    "news": ("#38bdf8", "#6366f1"),
    "security": ("#fb3b4e", "#f59e0b"),
    "tool": ("#2dd4bf", "#10b981"),
    "recipe": ("#a78bfa", "#6366f1"),
    "guide": ("#a78bfa", "#6366f1"),
    "policy": ("#fbbf24", "#64748b"),
    "code": ("#fbbf24", "#64748b"),
    "roadmap": ("#60a5fa", "#2dd4bf"),
    "site": ("#60a5fa", "#2dd4bf"),
}

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1200px;height:630px;overflow:hidden}
body{position:relative;font-family:Inter,'Noto Sans',system-ui,sans-serif;-webkit-font-smoothing:antialiased;background:#050b1c;color:#fff}
.logo{display:flex;align-items:center;gap:14px;font-size:30px;font-weight:800;letter-spacing:-.3px}
.mk{width:46px;height:46px}.mk svg{width:100%;height:100%;display:block}
.mono{font-family:'JetBrains Mono','Roboto Mono',monospace}
.bg{position:absolute;inset:0}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:40px 40px;
-webkit-mask-image:radial-gradient(ellipse at 30% 40%,#000 30%,transparent 80%)}
.glow{position:absolute;width:760px;height:760px;border-radius:50%;right:-260px;top:-300px}
.glow2{position:absolute;width:520px;height:520px;border-radius:50%;left:-240px;bottom:-300px}
.edge{position:absolute;left:0;top:0;bottom:0;width:10px}
.left{position:absolute;left:64px;top:48px;width:640px;height:472px;display:flex;flex-direction:column}
.pill{align-self:flex-start;margin-top:40px;display:inline-flex;align-items:center;gap:10px;font-size:21px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;padding:8px 20px;border-radius:999px;max-width:640px;white-space:nowrap;overflow:hidden}
.pill i{flex:none;width:11px;height:11px;border-radius:50%;display:inline-block}
h1{margin-top:20px;font-weight:800;letter-spacing:-1.4px;line-height:1.06;overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:5}
.why{margin-top:auto;font-size:26px;font-weight:600;line-height:1.3;color:#dbe6ff;display:flex;gap:14px;align-items:stretch;max-height:104px;overflow:hidden}
.why .arr{flex:none;width:8px;border-radius:4px;margin:4px 0}
.why div{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}
.fact{position:absolute;right:52px;top:48px;width:404px;height:472px;border-radius:26px;background:linear-gradient(160deg,rgba(255,255,255,.10),rgba(255,255,255,.035));border:1.5px solid rgba(255,255,255,.16);
box-shadow:0 30px 70px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.18);padding:26px 28px;display:flex;flex-direction:column;overflow:hidden}
.fact .top{height:6px;border-radius:3px;position:absolute;left:28px;right:28px;top:0;transform:translateY(-3px)}
.fl{font-size:17px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#9fb3dc}
.big{font-weight:800;letter-spacing:-1px;line-height:1}
.row{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:13px 0;border-top:1px solid rgba(255,255,255,.12)}
.row .k{font-size:20px;color:#b9c8ea;font-weight:600;white-space:nowrap}
.row .v{font-size:22px;font-weight:800;color:#fff;text-align:right}
.chip{display:inline-flex;align-items:center;gap:8px;padding:6px 14px;border-radius:999px;font-size:20px;font-weight:800;white-space:nowrap;max-width:100%;overflow:hidden}
.chk{display:flex;align-items:center;gap:14px;padding:12px 16px;border-radius:14px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.10);font-size:22px;font-weight:700;line-height:1.2}
.chk span.t{overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2}
.ic{flex:none;width:34px;height:34px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:900}
.bottom{margin-top:auto}
"""


def logo():
    return '<div class="logo"><span class="mk">' + MARK + '</span><div>Tenant<span style="color:#9fd0ff">Recipes</span></div></div>'


def title_size(t):
    n = len(t)
    if n <= 32:
        return 62
    if n <= 52:
        return 54
    if n <= 80:
        return 48
    if n <= 110:
        return 41
    return 35


def pill_html(accent, text):
    size = 21 if len(text) <= 34 else 18
    return ('<div class="pill" style="font-size:%dpx;background:%s26;border:2px solid %s;color:#fff">'
            '<i style="background:%s;box-shadow:0 0 14px %s"></i>%s</div>') % (size, accent, accent, accent, accent, E(text))


def chip(text, fg, bg, border=None, size=20):
    b = "border:1.5px solid %s;" % border if border else ""
    return '<span class="chip" style="background:%s;color:%s;%sfont-size:%dpx">%s</span>' % (bg, fg, b, size, E(text))


def row(k, v="", chip_html=""):
    right = chip_html if chip_html else '<span class="v">%s</span>' % E(v)
    return '<div class="row"><span class="k">%s</span>%s</div>' % (E(k), right)


def big_date(label, date, accent):
    parts = date.split(" ")
    if len(parts) == 3:
        dm = E(parts[0] + " " + parts[1].upper())
        yr = E(parts[2])
    else:
        dm, yr = E(date), ""
    size = 62 if len(dm) <= 7 else 56
    return ('<div class="fl" style="margin-top:24px">%s</div><div style="display:flex;align-items:baseline;gap:12px;margin-top:6px">'
            '<div class="big" style="font-size:%dpx;color:%s">%s</div><div class="big" style="font-size:38px;color:#cfe9ff">%s</div></div>') % (
        E(label), size, accent, dm, yr)


def check_item(text, accent, sym="&#10003;"):
    return ('<div class="chk"><span class="ic" style="background:%s2e;color:%s;border:1.5px solid %s">%s</span>'
            '<span class="t">%s</span></div>') % (accent, accent, accent, sym, E(text))


def fact_open(a, a2):
    return '<div class="fact"><div class="top" style="background:linear-gradient(90deg,%s,%s)"></div>' % (a, a2)


def panel_news(f, a, a2):
    h = fact_open(a, a2)
    if f.get("mc"):
        h += '<div class="fl">Message Center</div><div class="big mono" style="font-size:58px;margin-top:8px">%s</div>' % E(f["mc"])
    else:
        h += '<div class="fl">News</div><div class="big" style="font-size:44px;margin-top:10px;line-height:1.1">%s</div>' % E(f.get("category") or "Microsoft 365")
    rows = ""
    if f.get("effective"):
        h += big_date(f.get("effective_label") or "Effective", f["effective"], a)
        if f.get("published"):
            rows += row("Published", f["published"])
        if f.get("category") and f.get("mc"):
            rows += row("Category", f["category"])
    else:
        h += '<div style="margin-top:26px"></div>'
        if f.get("published"):
            h += '<div class="fl">Published</div><div class="big" style="font-size:46px;margin-top:8px;color:%s">%s</div>' % (a, E(f["published"]))
        if f.get("category") and f.get("mc"):
            rows += row("Category", f["category"])
    if rows:
        h += '<div class="bottom">' + rows + "</div>"
    return h + "</div>"


def panel_security(f, a, a2):
    h = fact_open(a, a2)
    badges = ""
    if f.get("kev"):
        badges += '<span class="chip" style="background:%s;color:#fff;font-size:24px;padding:8px 18px;letter-spacing:.06em">CISA KEV</span>' % a
    elif f.get("severity"):
        badges += chip(f["severity"] + " severity", "#fff", a, size=22)
    if f.get("exploited"):
        badges += chip("Exploited", "#fcd34d", "#f59e0b26", "#f59e0b", 22)
    elif f.get("type") == "hardening":
        badges += chip("Hardening", "#fde68a", "#f59e0b26", "#f59e0b", 22)
    h += '<div style="display:flex;align-items:center;justify-content:space-between;gap:10px">%s</div>' % badges
    cves = f.get("cves") or []
    if cves:
        size = 37 if len(cves[0]) <= 16 else 32
        h += '<div class="big mono" style="font-size:%dpx;margin-top:24px;letter-spacing:-1.5px">%s</div>' % (size, E(cves[0]))
        if len(cves) > 1:
            h += '<div style="font-size:21px;color:#c9d3ea;margin-top:8px;font-weight:600">+%d more CVE%s</div>' % (len(cves) - 1, "s" if len(cves) > 2 else "")
    elif f.get("product") or f.get("vendor"):
        h += '<div class="big" style="font-size:36px;margin-top:24px;line-height:1.1">%s</div>' % E(f.get("product") or f.get("vendor"))
    if f.get("product") and cves:
        prod = f["product"]
        psize = 21 if len(prod) <= 70 else 18
        h += ('<div style="font-size:%dpx;color:#c9d3ea;margin-top:8px;font-weight:600;line-height:1.25;display:-webkit-box;'
              '-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden">%s</div>') % (psize, E(prod))
    rows = ""
    if f.get("kev"):
        if f.get("kev_added"):
            rows += row("Added to KEV", f["kev_added"])
        if f.get("kev_due"):
            rows += row("KEV due date", "", '<span class="v" style="color:#fca5a5">%s</span>' % E(f["kev_due"]))
    else:
        if f.get("vendor"):
            rows += row("Vendor", f["vendor"][:22])
        if f.get("severity") and not f.get("kev"):
            rows += row("Severity", f["severity"])
    if f.get("fixed"):
        rows += row("Fixed in", "", chip(f["fixed"], "#86efac", "#22c55e2b", "#22c55e", 19))
    if rows:
        h += '<div class="bottom">' + rows + "</div>"
    return h + "</div>"


def panel_tool(f, a, a2, kicker):
    h = fact_open(a, a2)
    if f.get("browser"):
        label, sub = "100% IN YOUR BROWSER", "Runs locally. Nothing is sent."
    elif f.get("tool_kind") == "method":
        label, sub = "ADMIN METHOD", ""
    elif f.get("vendor") or f.get("cost"):
        label, sub = "TOOL REVIEW", ""
    elif kicker in ("Tools",):
        label, sub = "TOOLS", ""
    else:
        label, sub = "FREE TOOL", ""
    fg = "#04221d" if f.get("browser") else "#fff"
    bg = a if f.get("browser") else a + "33"
    h += '<span class="chip" style="align-self:flex-start;background:%s;color:%s;font-size:22px;padding:8px 18px;letter-spacing:.06em;%s">%s</span>' % (
        bg, fg, "" if f.get("browser") else "border:1.5px solid %s" % a, label)
    if sub:
        h += '<div style="font-size:21px;color:#c9d3ea;margin-top:12px;font-weight:600">%s</div>' % E(sub)
    items = f.get("items") or []
    if items:
        h += '<div style="display:flex;flex-direction:column;gap:12px;margin-top:22px">' + "".join(check_item(x, a) for x in items) + "</div>"
    rows = ""
    if f.get("category"):
        rows += row("Category", "", chip(f["category"][:24], "#fff", "#ffffff14", "#ffffff44", 19))
    if f.get("cost"):
        rows += row("Cost", _cap(f["cost"])[:24])
    if f.get("license"):
        rows += row("License", f["license"][:22])
    elif f.get("vendor"):
        rows += row("Maker", f["vendor"][:22])
    if rows:
        h += '<div class="bottom">' + rows + "</div>"
    return h + "</div>"


def _cap(s):
    return s[:1].upper() + s[1:] if s else s


def panel_recipe(f, a, a2):
    h = fact_open(a, a2)
    h += '<span class="chip" style="align-self:flex-start;background:%s;color:#1b1033;font-size:22px;padding:8px 18px;letter-spacing:.06em">RECIPE</span>' % a
    if f.get("category"):
        h += '<div class="big" style="font-size:36px;margin-top:18px;line-height:1.12">%s</div>' % E(f["category"])
    items = []
    if f.get("steps"):
        items.append("%d steps with sources" % f["steps"] if f["steps"] != 1 else "1 step with sources")
    if f.get("pitfalls"):
        items.append("%d pitfalls to avoid" % f["pitfalls"] if f["pitfalls"] != 1 else "1 pitfall to avoid")
    items.append("Fact-checked, sources linked")
    h += '<div style="display:flex;flex-direction:column;gap:12px;margin-top:22px">' + "".join(check_item(x, a) for x in items[:3]) + "</div>"
    if f.get("time"):
        h += '<div class="bottom">' + row("Implementation", f["time"]) + "</div>"
    return h + "</div>"


def panel_guide(f, a, a2, kicker):
    h = fact_open(a, a2)
    h += '<span class="chip" style="align-self:flex-start;background:%s;color:#1b1033;font-size:22px;padding:8px 18px;letter-spacing:.06em">GUIDE</span>' % a
    tier = f.get("tier") or ("Guide overview" if kicker == "Guides" else "Step-by-step guide")
    h += '<div class="big" style="font-size:40px;margin-top:18px;line-height:1.12">%s</div>' % E(tier)
    items = ["Exact steps and pitfalls", "Linked to official sources", "Fact-checked"]
    h += '<div style="display:flex;flex-direction:column;gap:12px;margin-top:24px">' + "".join(check_item(x, a) for x in items) + "</div>"
    if f.get("updated"):
        h += '<div class="bottom">' + row("Last updated", f["updated"]) + "</div>"
    return h + "</div>"


def panel_policy(f, a, a2, kicker):
    h = fact_open(a, a2)
    h += '<span class="chip" style="align-self:flex-start;background:%s;color:#2a1d02;font-size:22px;padding:8px 18px;letter-spacing:.06em">POLICIES</span>' % a
    h += '<div class="big" style="font-size:40px;margin-top:18px;line-height:1.12">%s</div>' % E(f.get("type") or "Policy templates")
    items = ["Editable Word and Markdown"] if f.get("type") else ["Editable templates"]
    for fw in f.get("frameworks") or []:
        items.append("Mapped to " + fw)
    if len(items) < 3:
        items.append("Placeholders for your organisation")
    h += '<div style="display:flex;flex-direction:column;gap:12px;margin-top:24px">' + "".join(check_item(x, a) for x in items[:3]) + "</div>"
    if f.get("review"):
        h += '<div class="bottom">' + row("Review", f["review"]) + "</div>"
    return h + "</div>"


def panel_code(f, a, a2, kicker):
    h = fact_open(a, a2)
    h += '<span class="chip" style="align-self:flex-start;background:%s;color:#2a1d02;font-size:22px;padding:8px 18px;letter-spacing:.06em">CODE LIBRARY</span>' % a
    lang = f.get("lang") or "Scripts and queries"
    h += '<div class="big mono" style="font-size:46px;margin-top:18px;line-height:1.1">%s</div>' % E(lang)
    tags = f.get("tags") or []
    if tags:
        h += '<div style="display:flex;flex-direction:column;gap:12px;margin-top:24px">' + "".join(check_item(t, a, "#") for t in tags[:3]) + "</div>"
    h += '<div class="bottom">' + row("Copy-ready", "", chip("Review before use", "#fff", "#ffffff14", "#ffffff44", 18)) + "</div>"
    return h + "</div>"


def panel_site(f, a, a2, kicker, title):
    h = fact_open(a, a2)
    label = "ROADMAP" if f.get("kind") == "roadmap" else (kicker or "Tenant Recipes").upper()
    h += '<span class="chip" style="align-self:flex-start;background:%s;color:#04122a;font-size:22px;padding:8px 18px;letter-spacing:.06em">%s</span>' % (a, E(label[:22]))
    if f.get("kind") == "roadmap":
        h += '<div class="big" style="font-size:40px;margin-top:18px;line-height:1.12">Upcoming Microsoft 365 changes</div>'
        items = ["Filter by product and type", "Effective dates", "Links to articles and sources"]
    else:
        h += '<div class="big" style="font-size:40px;margin-top:18px;line-height:1.12">Tenant Recipes</div>'
        items = ["Fact-checked", "Sources linked", "For Microsoft 365 admins"]
    h += '<div style="display:flex;flex-direction:column;gap:12px;margin-top:24px">' + "".join(check_item(x, a) for x in items) + "</div>"
    return h + "</div>"


def pill_text(s, f):
    k = s["kicker"]
    kind = f.get("kind")
    if kind == "news" and f.get("category") and "Ignite" not in k:
        return "News · " + f["category"]
    if kind == "security" and f.get("vendor"):
        return "Security · " + f["vendor"]
    if kind == "tool" and not s["path"].endswith("tools/index.html") and k in ("Tool", "Tools"):
        if f.get("browser"):
            return "Tool · Runs in your browser"
        if f.get("category"):
            return "Tool · " + f["category"]
    if kind == "code" and f.get("lang") and k == "Code":
        return "Code · " + f["lang"]
    if kind == "policy" and f.get("type"):
        return "Policy · " + f["type"]
    if kind == "guide" and f.get("tier"):
        return f["tier"]
    if kind == "roadmap":
        return "Roadmap & deadlines"
    return k


def card(s):
    f = F.facts_for(s["path"], DIST)
    kind = f.get("kind", "site")
    a, a2 = PALETTE.get(kind, PALETTE["site"])
    if s.get("theme") == "ignite":
        a, a2 = "#f472b6", "#fb923c"
    kicker = s["kicker"]
    if kind == "news":
        panel = panel_news(f, a, a2)
    elif kind == "security":
        panel = panel_security(f, a, a2)
    elif kind == "tool":
        panel = panel_tool(f, a, a2, kicker)
    elif kind == "recipe":
        panel = panel_recipe(f, a, a2)
    elif kind == "guide":
        panel = panel_guide(f, a, a2, kicker)
    elif kind == "policy":
        panel = panel_policy(f, a, a2, kicker)
    elif kind == "code":
        panel = panel_code(f, a, a2, kicker)
    else:
        panel = panel_site(f, a, a2, kicker, s["title"])
    title = s["title"]
    why = f.get("why") or ""
    left = ('<div class="left">%s%s<h1 style="font-size:%dpx">%s</h1>%s</div>') % (
        logo(), pill_html(a, pill_text(s, f)), title_size(title), E(title),
        ('<div class="why"><span class="arr" style="background:%s"></span><div>%s</div></div>' % (a, E(why))) if why else "")
    bg = ('<div class="bg"><div class="glow" style="background:radial-gradient(circle,%s66,transparent 62%%)"></div>'
          '<div class="glow2" style="background:radial-gradient(circle,%s33,transparent 65%%)"></div><div class="grid"></div>'
          '<div class="edge" style="background:linear-gradient(180deg,%s,%s)"></div></div>') % (a, a2, a, a2)
    return '<!doctype html><html><head><meta charset="utf-8"><style>' + CSS + "</style></head><body>" + bg + left + panel + "</body></html>"


# ---------------------------------------------------------------- headless Chrome over CDP
def chrome():
    for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(c):
            return shutil.which(c)


class WS:
    """Minimal WebSocket client (client-to-server text frames) for the local DevTools protocol."""

    def __init__(self, url):
        u = urlparse(url)
        self.s = socket.create_connection((u.hostname, u.port), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        req = ("GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n") % (u.path, u.hostname, u.port, key)
        self.s.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.s.recv(4096)
            if not chunk:
                raise IOError("websocket handshake failed")
            buf += chunk
        if b" 101 " not in buf.split(b"\r\n", 1)[0]:
            raise IOError("websocket upgrade refused")
        self.buf = buf.split(b"\r\n\r\n", 1)[1]

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise IOError("websocket closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, text):
        data = text.encode()
        mask = os.urandom(4)
        n = len(data)
        hdr = bytes([0x81])
        if n < 126:
            hdr += bytes([0x80 | n])
        elif n < 65536:
            hdr += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            hdr += bytes([0x80 | 127]) + struct.pack(">Q", n)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.s.sendall(hdr + mask + masked)

    def recv(self):
        msg = b""
        while True:
            b1, b2 = self._read(2)
            fin, op, n = b1 & 0x80, b1 & 0x0F, b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            if b2 & 0x80:
                mask = self._read(4)
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(self._read(n)))
            else:
                payload = self._read(n)
            if op == 0x9:  # ping
                continue
            if op == 0x8:
                raise IOError("websocket closed by peer")
            msg += payload
            if fin:
                return msg.decode()

    def close(self):
        try:
            self.s.close()
        except Exception:
            pass


class Renderer:
    def __init__(self, ch, workdir):
        self.workdir = pathlib.Path(workdir)
        self.profile = self.workdir / "chrome-profile"
        port_sock = socket.socket()
        port_sock.bind(("127.0.0.1", 0))
        self.port = port_sock.getsockname()[1]
        port_sock.close()
        err = None if os.environ.get("OG_CHROME_DEBUG") else subprocess.DEVNULL
        env = dict(os.environ)
        self.proc = subprocess.Popen([ch, "--headless=old", "--no-sandbox", "--disable-gpu", "--disable-extensions",
                                      "--hide-scrollbars", "--no-first-run", "--user-data-dir=%s" % self.profile,
                                      "--remote-debugging-port=%d" % self.port, "about:blank"],
                                     env=env, stdout=subprocess.DEVNULL, stderr=err)
        self.ws = None
        self.mid = 0
        base = "http://127.0.0.1:%d" % self.port
        target = None
        for _ in range(120):
            try:
                req = urllib.request.Request(base + "/json/new?about:blank", method="PUT")
                target = json.loads(urllib.request.urlopen(req, timeout=5).read())
                break
            except Exception:
                if self.proc.poll() is not None:
                    break
                time.sleep(0.25)
        if not target:
            self.close()
            raise RuntimeError("headless Chrome did not start")
        self.ws = WS(target["webSocketDebuggerUrl"])
        self.call("Page.enable")
        self.call("Emulation.setDeviceMetricsOverride", {"width": 1200, "height": 630, "deviceScaleFactor": 2, "mobile": False})

    def call(self, method, params=None):
        self.mid += 1
        mid = self.mid
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError("%s: %s" % (method, msg["error"]))
                return msg.get("result", {})

    def shoot(self, html_path, png_path):
        self.call("Page.navigate", {"url": pathlib.Path(html_path).resolve().as_uri()})
        deadline = time.time() + 20
        while time.time() < deadline:
            r = self.call("Runtime.evaluate", {"expression": "document.readyState", "returnByValue": True})
            if r.get("result", {}).get("value") == "complete":
                break
            time.sleep(0.05)
        self.call("Runtime.evaluate", {"expression": "document.fonts.ready.then(() => 1)", "awaitPromise": True, "returnByValue": True})
        r = self.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True,
                                                 "clip": {"x": 0, "y": 0, "width": 1200, "height": 630, "scale": 2}})
        pathlib.Path(png_path).write_bytes(base64.b64decode(r["data"]))

    def close(self):
        if self.ws:
            self.ws.close()
        try:
            self.proc.terminate()
            self.proc.wait(timeout=15)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


def render_all(ch, todo):
    from PIL import Image
    made = []
    with tempfile.TemporaryDirectory() as td:
        r = Renderer(ch, td)
        try:
            for s in todo:
                src = pathlib.Path(td) / (s["slug"] + ".html")
                png = pathlib.Path(td) / (s["slug"] + ".png")
                src.write_text(card(s))
                r.shoot(src, png)
                im = Image.open(png).convert("RGB")
                if im.size != (1200, 630):
                    im = im.resize((1200, 630), Image.LANCZOS)
                im.save(OUT / (s["slug"] + ".jpg"), "JPEG", quality=86, optimize=True, progressive=True)
                made.append(s)
        finally:
            r.close()
    return made


def main():
    if not LIST.exists():
        print("make_page_og: no .cache/og-pages.json (run build_site.py first)"); return 0
    pages = json.loads(LIST.read_text())
    man = json.loads(MAN.read_text()) if MAN.exists() else {}
    todo = [s for s in pages if man.get(s["slug"]) != s["hash"] or not (OUT / (s["slug"] + ".jpg")).exists()]
    ch = chrome()
    try:
        import PIL  # noqa: F401
    except ImportError:
        ch = None
    if todo and not ch:
        print("WARNING: %d OG cards missing or stale but no Chrome/Pillow; those pages keep the generic image" % len(todo)); todo = []
    OUT.mkdir(parents=True, exist_ok=True)
    made = 0
    failed = 0
    if todo:
        t0 = time.time()
        try:
            done = render_all(ch, todo)
            for s in done:
                man[s["slug"]] = s["hash"]
            made = len(done)
        except Exception as ex:
            failed = 1
            print("WARNING: OG rendering failed (%s); pages without a fresh card keep the generic image" % ex)
        dt = time.time() - t0
    else:
        dt = 0
    if made:
        MAN.write_text(json.dumps(dict(sorted(man.items())), indent=1) + "\n")
    print("OG cards: %d pages, %d rendered, %d cached%s" % (len(pages), made, len(pages) - made,
                                                         (" in %.1f s" % dt) if todo else ""))
    if failed:
        return 0
    return 3 if made else 0


if __name__ == "__main__":
    sys.exit(main())
