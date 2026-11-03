import http.server
import socketserver
import subprocess
import sys
from pathlib import Path

class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def log_message(self, format, *args):
        pass

PORT = 5000
ROOT = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(ROOT / "generate_seo.py"), "--sitemap-only"], check=True)
with socketserver.TCPServer(("0.0.0.0", PORT), NoCacheHandler) as httpd:
    print(f"Serving on port {PORT}")
    httpd.serve_forever()
