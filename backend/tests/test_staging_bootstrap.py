from unittest.mock import patch
from types import SimpleNamespace
import pytest
import start_staging


@pytest.mark.parametrize('stage,module', [('production', 'config.settings.prod'), ('', 'config.settings.prod'),
                                        ('staging', 'config.settings.dev')])
def test_bootstrap_refuses_non_staging_or_non_deployment_settings(monkeypatch, stage, module):
    monkeypatch.setenv('DEPLOYMENT_STAGE', stage)
    monkeypatch.setenv('DJANGO_SETTINGS_MODULE', module)
    with patch.object(start_staging.subprocess, 'run') as run, patch.object(start_staging.os, 'execvp') as execute:
        assert start_staging.main() == 1
        run.assert_not_called()
        execute.assert_not_called()


@pytest.mark.parametrize('codes,expected', [([1], 1), ([0, 2], 2), ([0, 0], 0)])
def test_bootstrap_stops_on_check_or_migration_failure(monkeypatch, codes, expected):
    monkeypatch.setenv('DEPLOYMENT_STAGE', 'staging')
    monkeypatch.setenv('DJANGO_SETTINGS_MODULE', 'config.settings.prod')
    with patch.object(start_staging.os, 'chdir'), patch.object(start_staging.os, 'execvp') as execute, \
            patch.object(start_staging.subprocess, 'run', side_effect=[SimpleNamespace(returncode=code) for code in codes]) as run:
        assert start_staging.main() == expected
        assert run.call_count == len(codes)
        assert run.call_args_list[0].args[0][2:] == ['check', '--deploy', '--fail-level', 'WARNING']
        if len(codes) > 1:
            assert run.call_args_list[1].args[0][2:] == ['migrate', '--noinput']
        if expected:
            execute.assert_not_called()
        else:
            execute.assert_called_once_with('gunicorn', ['gunicorn', 'config.wsgi:application', '--config', 'gunicorn.conf.py'])


def test_bootstrap_can_seed_demo_data_only_with_explicit_staging_opt_in(monkeypatch):
    monkeypatch.setenv('DEPLOYMENT_STAGE', 'staging')
    monkeypatch.setenv('DJANGO_SETTINGS_MODULE', 'config.settings.prod')
    monkeypatch.setenv('SEED_DEMO_DATA', 'true')
    monkeypatch.setenv('ALLOW_DEMO_DATA', 'true')
    with patch.object(start_staging.os, 'chdir'), patch.object(start_staging.os, 'execvp'), \
            patch.object(start_staging.subprocess, 'run', side_effect=[SimpleNamespace(returncode=0) for _ in range(3)]) as run:
        assert start_staging.main() == 0
        assert run.call_args_list[2].args[0][2:] == ['seed_demo']


def test_bootstrap_rejects_demo_seed_without_allow_flag(monkeypatch):
    monkeypatch.setenv('DEPLOYMENT_STAGE', 'staging')
    monkeypatch.setenv('DJANGO_SETTINGS_MODULE', 'config.settings.prod')
    monkeypatch.setenv('SEED_DEMO_DATA', 'true')
    monkeypatch.delenv('ALLOW_DEMO_DATA', raising=False)
    with patch.object(start_staging.os, 'chdir'), patch.object(start_staging.os, 'execvp'), \
            patch.object(start_staging.subprocess, 'run', side_effect=[SimpleNamespace(returncode=0) for _ in range(2)]) as run:
        assert start_staging.main() == 1
        assert run.call_count == 2
