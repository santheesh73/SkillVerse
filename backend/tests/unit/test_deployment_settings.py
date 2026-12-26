import pytest

from app.settings import Settings


def production(**overrides):
    values = {
        "app_env": "production",
        "database_url": "postgresql://user:password@database/skillverse",
        "sarvam_api_key": "test-provider-key",
        "allowed_origins": "https://skillverse.example",
        "supabase_url": "",
        "supabase_publishable_key": "",
        "enable_demo": True,
    }
    return Settings(_env_file=None, **(values | overrides))


def test_hosted_guest_mode_does_not_require_unused_supabase_settings():
    production().validate_deployment()


def test_production_requires_an_enabled_authentication_mode():
    with pytest.raises(ValueError, match="Supabase"):
        production(enable_demo=False).validate_deployment()


def test_production_rejects_partial_supabase_configuration():
    with pytest.raises(ValueError, match="both Supabase settings"):
        production(supabase_url="https://project.example").validate_deployment()
