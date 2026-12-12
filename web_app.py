import json
import webbrowser
from bisect import bisect_left, bisect_right
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


PAGE_SIZE = 50
WEB_DIRECTORY = Path(__file__).resolve().parent / "web"


def create_server(text, algorithms, host="0.0.0.0", port=8000):
    line_starts = [0]
    line_starts.extend(
        index + 1
        for index, character in enumerate(text)
        if character == "\n"
    )
    supplementary_positions = [
        index
        for index, character in enumerate(text)
        if ord(character) > 0xFFFF
    ]

    @lru_cache(maxsize=1)
    def search(algorithm_name, pattern):
        return algorithms[algorithm_name](text, pattern)

    class SearchRequestHandler(BaseHTTPRequestHandler):
        def send_body(self, body, content_type, status=200):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def send_json(self, data, status=200):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_body(
                body,
                "application/json; charset=utf-8",
                status,
            )

        def do_GET(self):
            request = urlsplit(self.path)

            if request.path == "/":
                page = (WEB_DIRECTORY / "index.html").read_bytes()
                self.send_body(page, "text/html; charset=utf-8")
                return

            if request.path == "/app.js":
                script = (WEB_DIRECTORY / "app.js").read_bytes()
                self.send_body(
                    script,
                    "text/javascript; charset=utf-8",
                )
                return

            if request.path == "/api/text":
                self.send_body(
                    text.encode("utf-8"),
                    "text/plain; charset=utf-8",
                )
                return

            if request.path != "/api/search":
                self.send_json({"error": "요청한 주소를 찾을 수 없습니다."}, 404)
                return

            parameters = parse_qs(request.query, keep_blank_values=True)
            pattern = parameters.get("q", [""])[0]
            algorithm_name = parameters.get("algorithm", ["KMP"])[0]
            page_value = parameters.get("page", ["1"])[0]

            if not pattern:
                self.send_json({"error": "검색어를 입력하세요."}, 400)
                return

            if algorithm_name not in algorithms:
                self.send_json(
                    {"error": "지원하지 않는 검색 알고리즘입니다."},
                    400,
                )
                return

            try:
                page_number = int(page_value)
            except ValueError:
                self.send_json({"error": "페이지 번호가 올바르지 않습니다."}, 400)
                return

            if page_number < 1:
                self.send_json({"error": "페이지 번호는 1 이상이어야 합니다."}, 400)
                return

            positions, comparisons = search(algorithm_name, pattern)
            page_start = (page_number - 1) * PAGE_SIZE
            page_positions = positions[page_start:page_start + PAGE_SIZE]
            matches = []

            for position in page_positions:
                line_index = bisect_right(line_starts, position) - 1
                utf16_start = position + bisect_left(
                    supplementary_positions,
                    position,
                )
                match_end = position + len(pattern)
                utf16_end = match_end + bisect_left(
                    supplementary_positions,
                    match_end,
                )
                matches.append({
                    "number": len(matches) + page_start + 1,
                    "line": line_index + 1,
                    "column": position - line_starts[line_index] + 1,
                    "start": utf16_start,
                    "end": utf16_end,
                })

            self.send_json({
                "algorithm": algorithm_name,
                "query": pattern,
                "total": len(positions),
                "page": page_number,
                "page_size": PAGE_SIZE,
                "comparisons": comparisons,
                "results": matches,
            })

    return ThreadingHTTPServer((host, port), SearchRequestHandler)


def serve_web_app(text, algorithms, host="0.0.0.0", port=8000):
    with create_server(text, algorithms, host, port) as server:
        address, selected_port = server.server_address[:2]
        browser_address = "127.0.0.1" if address in ("0.0.0.0", "::") else address
        url = f"http://{browser_address}:{selected_port}/"
        print(f"브라우저 검색 페이지: {url}")

        try:
            if not webbrowser.open(url, new=2):
                print("브라우저를 자동으로 열지 못했습니다. 위 주소를 직접 여세요.")
        except webbrowser.Error as error:
            print(f"브라우저 자동 실행 실패: {error}")
            print("위 주소를 브라우저에서 직접 여세요.")

        print("종료하려면 Ctrl+C를 누르세요.")

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n웹 검색 서버를 종료합니다.")
