import http.server
import socketserver
import subprocess
import sys
from pathlib import Path

class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        translated = Path(super().translate_path(path))
        # Match production's clean URLs without changing the source filenames.
        if not translated.exists() and not translated.suffix:
            html_file = translated.with_suffix(".html")
            if html_file.is_file():
                return str(html_file)
        return str(translated)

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
