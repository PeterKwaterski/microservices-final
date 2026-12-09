from config import OPENAI_CLASSIFY_MODEL, OPENAI_COMPILE_MODEL, OPENAI_MODEL


def test_openai_classify_model_falls_back_when_env_empty(monkeypatch):
    monkeypatch.setenv('OPENAI_MODEL', 'gpt-4.1-mini')
    monkeypatch.setenv('OPENAI_CLASSIFY_MODEL', '')
    monkeypatch.setenv('OPENAI_COMPILE_MODEL', '')

    import importlib

    import config as config_module

    importlib.reload(config_module)

    assert config_module.OPENAI_MODEL == 'gpt-4.1-mini'
    assert config_module.OPENAI_CLASSIFY_MODEL == 'gpt-4.1-mini'
    assert config_module.OPENAI_COMPILE_MODEL == 'gpt-4.1-mini'


def test_openai_models_have_defaults_without_reload():
    assert OPENAI_MODEL
    assert OPENAI_CLASSIFY_MODEL
    assert OPENAI_COMPILE_MODEL
