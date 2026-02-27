from http.server import HTTPServer, BaseHTTPRequestHandler

class MyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Hello from Effective Mobile!")

server = HTTPServer(("0.0.0.0", 8080), MyHandler)
server.serve_forever()