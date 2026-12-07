"""Builds the related-notes index for notes saved before the index existed.

Usage: python -m backpack.reindex
"""
import sys

from backpack import library
from backpack.config import ConfigError, load_config
from backpack.store import create_store


def main() -> None:
    try:
        config = load_config()
    except ConfigError as error:
        sys.exit(f'Configuration error: {error}')
    store = create_store(config)
    owners = store.user_ids()
    for owner_id in owners:
        library.reindex(store, owner_id)
    print(f'Indexed notes for {len(owners)} accounts.')


if __name__ == '__main__':
    main()
