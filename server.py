#!/usr/bin/env python3
"""
Small local API server for the React UI.

It reuses the same validation and order-placement code as the CLI, so the
frontend only needs to talk to this JSON endpoint.
"""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from dotenv import load_dotenv

from bot.client import BinanceClientError, BinanceFuturesClient
from bot.logging_config import setup_logger
from bot.orders import place_order
from bot.validators import ValidationError, validate_all

load_dotenv()
logger = setup_logger("trading_bot.server")

HOST = "127.0.0.1"
PORT = 8000


def get_credentials() -> tuple[str, str]:
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not api_key or not api_secret:
        raise ValidationError(
            "Missing API credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET in .env first."
        )
    return api_key, api_secret


class RequestHandler(BaseHTTPRequestHandler):
    def _set_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status_code)
        self._set_cors_headers()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(HTTPStatus.NO_CONTENT)
        self._set_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/order":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length).decode("utf-8")
            payload = json.loads(raw_body or "{}")

            params = validate_all(
                symbol=payload.get("symbol", ""),
                side=payload.get("side", ""),
                order_type=payload.get("order_type", ""),
                quantity=str(payload.get("quantity", "")),
                price=payload.get("price"),
                stop_price=payload.get("stop_price"),
            )

            api_key, api_secret = get_credentials()
            client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
            response = place_order(
                client=client,
                symbol=params["symbol"],
                side=params["side"],
                order_type=params["order_type"],
                quantity=params["quantity"],
                price=params["price"],
                stop_price=params["stop_price"],
            )
        except json.JSONDecodeError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON body"})
            return
        except ValidationError as exc:
            logger.error("Validation error — %s", exc)
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return
        except BinanceClientError as exc:
            logger.error("Order failed — %s", exc)
            self._send_json(HTTPStatus.BAD_GATEWAY, {"error": str(exc)})
            return
        except Exception as exc:  # pragma: no cover - safety net for the local API
            logger.exception("Unexpected server error")
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.OK, {"ok": True, "order": response})

    def log_message(self, format: str, *args: object) -> None:
        logger.info("%s - %s", self.address_string(), format % args)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), RequestHandler)
    print(f"Server running at http://{HOST}:{PORT}")
    print("Health check: http://127.0.0.1:8000/health")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
