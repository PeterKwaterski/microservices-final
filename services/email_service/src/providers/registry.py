from providers.base import MailProvider
from providers.google.provider import GoogleMailProvider
from providers.microsoft.provider import MicrosoftMailProvider

PROVIDERS: dict[str, MailProvider] = {
    'google': GoogleMailProvider(),
    'microsoft': MicrosoftMailProvider(),
}


def get_mail_provider(provider: str) -> MailProvider:
    try:
        return PROVIDERS[provider]
    except KeyError as e:
        raise ValueError(f'Unsupported mail provider: {provider}') from e
