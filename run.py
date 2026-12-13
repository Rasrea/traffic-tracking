import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl
from backend.service import config, plan
from backend.navigation.planner import compare
from backend.nyctaxi import snapshot
from backend.evaluation.benchmark import evaluate


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent/'frontend'), **kwargs)

    def end_headers(self):
        # 本地开发时，每次访问都向服务器确认页面和脚本是否已更新。
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def do_GET(self):
        url = urlsplit(self.path)
        if not url.path.startswith('/api/'):
            return super().do_GET()
        status = 200
        try:
            if url.path == '/api/map':
                data = config()
            elif url.path == '/api/nyctaxi':
                data = snapshot(**dict(parse_qsl(url.query, keep_blank_values=True)))
            elif url.path == '/api/evaluate':
                data = evaluate(**dict(parse_qsl(url.query, keep_blank_values=True)))
            elif url.path == '/api/compare':
                data = compare(**dict(parse_qsl(url.query, keep_blank_values=True)))
            elif url.path == '/api/route':
                data = plan(**dict(parse_qsl(url.query, keep_blank_values=True)))
            else:
                status, data = 404, {'error': '接口不存在'}
        except (TypeError, ValueError) as exc:
            status, data = 400, {'error': str(exc)}
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    print('http://127.0.0.1:8000', flush=True)
    ThreadingHTTPServer(('127.0.0.1',8000), Handler).serve_forever()
