import asyncio
import base64
import os
from datetime import UTC, datetime
from email.message import EmailMessage
from functools import partial

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
from providers.errors import ProviderAuthError, ProviderError, ProviderRateLimitError

GMAIL_SCOPES = ['https://mail.google.com/']
_gmail_timeout = os.getenv('GMAIL_REQUEST_TIMEOUT_SECONDS', '120')
GMAIL_REQUEST_TIMEOUT_SECONDS = float(_gmail_timeout)


def credentials(refresh_token: str, access_token: str | None) -> Credentials:
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise ProviderError('Google OAuth client credentials are not configured')
    return Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        scopes=GMAIL_SCOPES,
    )


async def run_sync(func, *args, **kwargs):
    loop = asyncio.get_running_loop()
    try:
        return await asyncio.wait_for(
            loop.run_in_executor(None, partial(func, *args, **kwargs)),
            timeout=GMAIL_REQUEST_TIMEOUT_SECONDS,
        )
    except TimeoutError as exc:
        raise ProviderError(
            f'Gmail API request timed out after {GMAIL_REQUEST_TIMEOUT_SECONDS:.0f}s',
            retryable=True,
        ) from exc


def map_http_error(error: HttpError) -> ProviderError:
    status = getattr(error.resp, 'status', None)
    detail = str(error)
    if status == 403 and (
        'accessNotConfigured' in detail or 'Gmail API has not been used' in detail
    ):
        return ProviderError(
            'Gmail API is not enabled for your Google Cloud project. '
            'Enable the Gmail API in Google Cloud Console for the same project as your '
            'OAuth client, wait a few minutes, then disconnect and reconnect this account.',
            retryable=False,
        )
    if status in {401, 403}:
        return ProviderAuthError(detail)
    if status == 429:
        return ProviderRateLimitError(str(error))
    return ProviderError(str(error))


class GmailClient:
    def __init__(self, credentials: Credentials) -> None:
        self._credentials = credentials
        self._service = build('gmail', 'v1', credentials=credentials, cache_discovery=False)

    @classmethod
    def from_tokens(cls, refresh_token: str, access_token: str | None) -> GmailClient:
        return cls(credentials(refresh_token, access_token))

    async def refresh_if_needed(self) -> tuple[str | None, datetime | None, str | None]:
        def refresh() -> tuple[str | None, datetime | None, str | None]:
            if self._credentials.valid and self._credentials.token:
                expiry = self._credentials.expiry
                if expiry and expiry.tzinfo is None:
                    expiry = expiry.replace(tzinfo=UTC)
                return self._credentials.token, expiry, None
            self._credentials.refresh(Request())
            expiry = self._credentials.expiry
            if expiry and expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=UTC)
            return self._credentials.token, expiry, self._credentials.refresh_token

        try:
            return await run_sync(refresh)
        except Exception as e:
            raise ProviderAuthError(f'Gmail token refresh failed: {e}') from e

    async def create_label(self, name: str) -> str:
        def _create() -> str:
            response = (
                self._service.users()
                .labels()
                .create(
                    userId='me',
                    body={
                        'name': name,
                        'labelListVisibility': 'labelShow',
                        'messageListVisibility': 'show',
                    },
                )
                .execute()
            )
            return response['id']

        try:
            return await run_sync(_create)
        except HttpError as e:
            raise map_http_error(e) from e

    async def trash_message(self, message_id: str) -> None:
        def _trash() -> None:
            self._service.users().messages().trash(userId='me', id=message_id).execute()

        try:
            await run_sync(_trash)
        except HttpError as e:
            raise map_http_error(e) from e

    async def modify_message_labels(
        self,
        message_id: str,
        *,
        add_label_ids: list[str] | None = None,
        remove_label_ids: list[str] | None = None,
    ) -> None:
        body: dict = {}
        if add_label_ids:
            body['addLabelIds'] = add_label_ids
        if remove_label_ids:
            body['removeLabelIds'] = remove_label_ids

        def _modify() -> None:
            self._service.users().messages().modify(
                userId='me',
                id=message_id,
                body=body,
            ).execute()

        try:
            await run_sync(_modify)
        except HttpError as e:
            raise map_http_error(e) from e

    async def ensure_user_label_id(self, display_name: str) -> str:
        labels = await self.list_labels()
        for label_id, label_name in labels:
            if label_name == display_name:
                return label_id
        return await self.create_label(display_name)

    async def list_labels(self) -> list[tuple[str, str]]:
        def _list() -> list[tuple[str, str]]:
            response = self._service.users().labels().list(userId='me').execute()
            labels = response.get('labels', [])
            return [(item['id'], item.get('name', item['id'])) for item in labels]

        try:
            return await run_sync(_list)
        except HttpError as e:
            raise map_http_error(e) from e

    async def list_message_ids(self, label_id: str, page_token: str | None = None) -> dict:
        def _list() -> dict:
            kwargs: dict = {'userId': 'me', 'labelIds': [label_id], 'maxResults': 100}
            if page_token:
                kwargs['pageToken'] = page_token
            return self._service.users().messages().list(**kwargs).execute()

        try:
            return await run_sync(_list)
        except HttpError as e:
            raise map_http_error(e) from e

    async def list_recent_message_ids(
        self,
        max_results: int,
        page_token: str | None = None,
    ) -> dict:
        """List mailbox-wide messages, newest first (Gmail default order)."""

        def _list() -> dict:
            kwargs: dict = {
                'userId': 'me',
                'maxResults': min(max(max_results, 1), 500),
            }
            if page_token:
                kwargs['pageToken'] = page_token
            return self._service.users().messages().list(**kwargs).execute()

        try:
            return await run_sync(_list)
        except HttpError as e:
            raise map_http_error(e) from e

    async def get_message(self, message_id: str) -> dict:
        def get() -> dict:
            return (
                self._service.users()
                .messages()
                .get(userId='me', id=message_id, format='full')
                .execute()
            )

        try:
            return await run_sync(get)
        except HttpError as e:
            raise map_http_error(e) from e

    async def watch_mailbox(self, topic_name: str) -> dict:
        def _watch() -> dict:
            return (
                self._service.users()
                .watch(
                    userId='me',
                    body={
                        'topicName': topic_name,
                        'labelIds': ['INBOX'],
                    },
                )
                .execute()
            )

        try:
            return await run_sync(_watch)
        except HttpError as e:
            raise map_http_error(e) from e

    async def list_history(self, start_history_id: str) -> dict:
        def _history() -> dict:
            return (
                self._service.users()
                .history()
                .list(
                    userId='me',
                    startHistoryId=start_history_id,
                    historyTypes=[
                        'messageAdded',
                        'messageDeleted',
                        'labelAdded',
                        'labelRemoved',
                    ],
                )
                .execute()
            )

        try:
            return await run_sync(_history)
        except HttpError as e:
            raise map_http_error(e) from e

    async def stop_mailbox_watch(self) -> None:
        def _stop() -> None:
            self._service.users().stop(userId='me').execute()

        try:
            await run_sync(_stop)
        except HttpError as e:
            raise map_http_error(e) from e

    async def send_raw_with_thread(
        self,
        raw_message: bytes,
        *,
        thread_id: str | None = None,
    ) -> str:
        encoded = base64.urlsafe_b64encode(raw_message).decode('ascii')

        def send() -> str:
            body: dict = {'raw': encoded}
            if thread_id:
                body['threadId'] = thread_id
            response = (
                self._service.users()
                .messages()
                .send(userId='me', body=body)
                .execute()
            )
            return response['id']

        try:
            return await run_sync(send)
        except HttpError as e:
            raise map_http_error(e) from e


def build_mime_message(
    *,
    to: str,
    cc: str | None,
    bcc: str | None,
    subject: str,
    body_text: str,
    body_html: str | None,
    in_reply_to: str | None = None,
    references: str | None = None,
) -> bytes:
    msg = EmailMessage()
    msg['To'] = to
    if cc:
        msg['Cc'] = cc
    if bcc:
        msg['Bcc'] = bcc
    msg['Subject'] = subject
    if in_reply_to:
        msg['In-Reply-To'] = in_reply_to
    if references:
        msg['References'] = references
    if body_html:
        msg.set_content(body_text)
        msg.add_alternative(body_html, subtype='html')
    else:
        msg.set_content(body_text)
    return msg.as_bytes()
