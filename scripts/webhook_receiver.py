from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime

LOG_FILE = "/home/sai_prasanth/cloudops-sentinal/logs/webhook.log"


class WebhookHandler(BaseHTTPRequestHandler):

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        payload = self.rfile.read(content_length).decode("utf-8")

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with open(LOG_FILE, "a") as log:
            log.write(f"\n[{timestamp}] ALERT RECEIVED\n")
            log.write(payload + "\n")

        print(f"\n[{timestamp}] Grafana alert received!")
        print(payload)

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Alert received successfully")

    def log_message(self, format, *args):
        return


server = HTTPServer(("0.0.0.0", 9099), WebhookHandler)

print("CloudOps Sentinel webhook receiver running on port 9099...")

server.serve_forever()
