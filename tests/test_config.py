import pytest

from backpack.config import ConfigError, load_config


def test_demo_mode_needs_no_configuration():
    config = load_config({})
    assert config.store == 'memory'
    assert config.secret_is_ephemeral
    assert len(config.secret_key) >= 32
    assert config.mysql is None


def test_mysql_requires_every_setting():
    with pytest.raises(ConfigError) as error:
        load_config({'BACKPACK_STORE': 'mysql', 'BACKPACK_SECRET_KEY': 'k' * 40})
    assert 'BACKPACK_MYSQL_HOST' in str(error.value)


def test_mysql_requires_an_explicit_secret():
    with pytest.raises(ConfigError) as error:
        load_config({'BACKPACK_STORE': 'mysql'})
    assert 'BACKPACK_SECRET_KEY' in str(error.value)


def test_the_example_placeholder_secret_is_refused():
    with pytest.raises(ConfigError) as error:
        load_config({'BACKPACK_SECRET_KEY': 'xxx-replace-me-with-64-hex-characters'})
    assert 'placeholder' in str(error.value)


def test_complete_mysql_configuration():
    config = load_config({
        'BACKPACK_STORE': 'mysql', 'BACKPACK_SECRET_KEY': 'k' * 40,
        'BACKPACK_MYSQL_HOST': 'localhost', 'BACKPACK_MYSQL_USER': 'backpack',
        'BACKPACK_MYSQL_PASSWORD': 'xxx-replace-me', 'BACKPACK_MYSQL_DATABASE': 'backpack',
        'BACKPACK_MYSQL_PORT': '3307', 'BACKPACK_SECURE_COOKIES': 'true',
    })
    assert config.mysql.port == 3307
    assert config.secure_cookies
    assert not config.secret_is_ephemeral


@pytest.mark.parametrize('env, name', [
    ({'BACKPACK_STORE': 'sqlite'}, 'BACKPACK_STORE'),
    ({'BACKPACK_SECRET_KEY': 'short'}, 'BACKPACK_SECRET_KEY'),
    ({'BACKPACK_PORT': '70000'}, 'BACKPACK_PORT'),
    ({'BACKPACK_PORT': 'eighty'}, 'BACKPACK_PORT'),
    ({'BACKPACK_SECURE_COOKIES': 'maybe'}, 'BACKPACK_SECURE_COOKIES'),
])
def test_invalid_values_name_the_variable(env, name):
    with pytest.raises(ConfigError) as error:
        load_config(env)
    assert name in str(error.value)
