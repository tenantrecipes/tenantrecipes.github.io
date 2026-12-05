# Local demo server: serves the built site (../m365ai/dist) on :8788 and injects the chat widget into every HTML page.
import http.server, os, functools
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "m365ai", "dist"))
W = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "widget"))
TAG = b'<link rel="stylesheet" href="/__chat/tr-chat.css"><script src="/__chat/tr-chat.js" data-endpoint="http://localhost:8787" data-sitekey="1x00000000000000000000AA" defer></script></body>'
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        p = self.path.split("?")[0]
        if p.startswith("/__chat/"):
            f = os.path.join(W, os.path.basename(p))
        else:
            f = os.path.join(ROOT, p.lstrip("/"))
            if os.path.isdir(f): f = os.path.join(f, "index.html")
        if not os.path.isfile(f): return self.send_error(404)
        data = open(f, "rb").read()
        if f.endswith(".html"):
            data = data.replace(b"</body>", TAG, 1)
            # CSP change the production site needs too (with https://chat.tenantrecipes.com instead of localhost):
            data = data.replace(b"script-src 'self';", b"script-src 'self' https://challenges.cloudflare.com;")
            data = data.replace(b"connect-src 'self'", b"connect-src 'self' http://localhost:8787")
            data = data.replace(b"frame-src 'none'", b"frame-src https://challenges.cloudflare.com")
            data = data.replace(b"; upgrade-insecure-requests", b"")
        ct = "text/html" if f.endswith(".html") else self.guess_type(f)
        self.send_response(200); self.send_header("content-type", ct); self.send_header("content-length", str(len(data))); self.end_headers(); self.wfile.write(data)
http.server.ThreadingHTTPServer(("127.0.0.1", 8788), H).serve_forever()
