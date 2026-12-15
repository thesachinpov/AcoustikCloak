#!/usr/bin/env python3
"""Launch the AcoustiCloak web control center (http://127.0.0.1:8000)."""
import argparse
import sys
import threading
import webbrowser

from acousticloak.engine import AcoustiCloakEngine
from web.server import create_server


def main() -> int:
    parser = argparse.ArgumentParser(description="AcoustiCloak Web Control Center")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--weights", default=None, help="Path to a custom acoustic_cnn.pt")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the browser automatically")
    args = parser.parse_args()

    kwargs = {"weights": args.weights} if args.weights else {}
    engine = AcoustiCloakEngine(**kwargs)
    try:
        server = create_server(engine, "127.0.0.1", args.port)
    except OSError as exc:
        print(f"Could not bind 127.0.0.1:{args.port} ({exc}). Try --port 8001.")
        return 1
    url = f"http://127.0.0.1:{args.port}"
    print(f"AcoustiCloak dashboard running at {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        engine.stop()
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
