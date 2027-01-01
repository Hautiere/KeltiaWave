"""Serve the portal with a same-origin proxy for the local corpus API."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class PortalHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent), **kwargs)

    def do_GET(self):
        if not self.path.startswith('/api/'):
            return super().do_GET()
        headers = {'Host': self.headers.get('Host', 'localhost')}
        if self.headers.get('Range'):
            headers['Range'] = self.headers['Range']
        request = Request('http://127.0.0.1:8100' + self.path, headers=headers)
        try:
            response = urlopen(request, timeout=15)
        except HTTPError as error:
            response = error
        except (URLError, TimeoutError):
            self.send_error(502, 'Local corpus backend unavailable')
            return
        with response:
            self.send_response(response.status)
            for name in ('Content-Type', 'Content-Length', 'Content-Range', 'Accept-Ranges'):
                if response.headers.get(name):
                    self.send_header(name, response.headers[name])
            self.end_headers()
            try:
                while chunk := response.read(64 * 1024):
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=4100)
    parser.add_argument('--bind', default='127.0.0.1')
    args = parser.parse_args()
    ThreadingHTTPServer((args.bind, args.port), PortalHandler).serve_forever()
