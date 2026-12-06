
import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from incident_processor import process_alert

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "ai_webhook.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)


def process_in_background(payload):
    try:
        logging.info("Starting AI incident processing.")
        process_alert(payload)
        logging.info("AI incident processing completed.")
    except Exception:
        logging.exception("AI incident processing failed.")


class AIWebhookHandler(BaseHTTPRequestHandler):

    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > 2000000:
                self.send_error(400, "Invalid request size")
                return

            raw_payload = self.rfile.read(content_length)
            payload = json.loads(raw_payload.decode("utf-8"))

            if not isinstance(payload, dict) or not payload.get("alerts"):
                self.send_error(400, "No Grafana alerts found")
                return

            worker = threading.Thread(
                target=process_in_background,
                args=(payload,),
                daemon=True
            )
            worker.start()

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(
                b'{"status":"accepted","message":"AI processing started"}'
            )

            print("CloudOps Sentinel: Grafana alert accepted.")

        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_error(400, "Invalid JSON payload")

        except Exception:
            logging.exception("Webhook receiver error.")
            self.send_error(500, "Webhook receiver error")

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 9101), AIWebhookHandler)

    print("CloudOps Sentinel AI webhook receiver running on port 9101...")
    server.serve_forever()
