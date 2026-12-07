"""Starts Backpack locally and opens it in the browser.

Usage: python run.py [--no-browser]
"""
import sys
import threading
import webbrowser

from backpack import create_app
from backpack.config import ConfigError, load_config


def main(argv: list[str]) -> None:
    try:
        config = load_config()
    except ConfigError as error:
        sys.exit(f'Configuration error: {error}')

    app = create_app(config)
    url = f'http://127.0.0.1:{config.port}/'
    print(f'Backpack ({config.store} store) at {url}')
    if config.secret_is_ephemeral:
        print('Demo mode: sessions and data reset when the server stops.')
    if '--no-browser' not in argv:
        threading.Timer(1.0, webbrowser.open, [url]).start()
    app.run(host='127.0.0.1', port=config.port, debug=False, use_reloader=False)


if __name__ == '__main__':
    main(sys.argv[1:])
