"""The İslam Arşivi read-only MCP client. No archive or notes database access."""
import asyncio
from dataclasses import dataclass
import json
import os
from pathlib import Path
import secrets
import ssl
import time
from urllib.parse import urlencode

from authlib.oauth2.rfc7636 import create_s256_code_challenge
import httpx
import truststore

from .archive import ArchiveError

ISSUER = "https://mcp.islamarsivi.com"
RESOURCE = ISSUER + "/mcp"
SCOPE = "library:read"
CALLBACK = "/api/research/callback"
AUTH_REQUIRED = "İslam Arşivi hesabınızla bağlantı kurun veya süresi dolan bağlantıyı yenileyin."


def transport(**kwargs):
    return httpx.AsyncClient(verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),
                             timeout=20, follow_redirects=False, **kwargs)


class Vault:
    """Only the Windows user can reopen this session. Never write cleartext tokens."""
    def __init__(self, path=None):
        self.path = path or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Ilim" / "islamarsivi-mcp.dat"

    def load(self):
        if not self.path.is_file():
            return {}
        try:
            import win32crypt
            raw = win32crypt.CryptUnprotectData(self.path.read_bytes(), None, None, None, 1)[1]
            return json.loads(raw)
        except Exception:
            raise ArchiveError("Windows bağlantı kaydı açılamadı.", 503) from None

    def save(self, data):
        try:
            import win32crypt
            encrypted = win32crypt.CryptProtectData(json.dumps(data).encode(), "İlim MCP", None, None, None, 1)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_bytes(encrypted)
            tmp.replace(self.path)
        except Exception:
            raise ArchiveError("İslam Arşivi bağlantısı Windows hesabına kaydedilemedi.", 503) from None


def active(data):
    return bool(data.get("access_token")) and data.get("expires_at", 0) > time.time() + 10


@dataclass
class Login:
    state: str
    browser: str
    verifier: str
    redirect: str
    client_id: str
    deadline: float


class ResearchClient:
    def __init__(self, vault=None):
        self.vault = vault or Vault()
        self.pending = None
        self.lock = asyncio.Lock()

    async def begin(self, redirect):
        async with self.lock, transport() as client:
            saved = self.vault.load()
            if active(saved):
                raise ArchiveError("Bağlantı zaten açık.", 409)
            try:
                protected = (await client.get(ISSUER + "/.well-known/oauth-protected-resource/mcp")).raise_for_status().json()
                service = (await client.get(ISSUER + "/.well-known/oauth-authorization-server")).raise_for_status().json()
                expected = {"issuer": ISSUER, "authorization_endpoint": ISSUER + "/oauth/authorize",
                            "registration_endpoint": ISSUER + "/oauth/register", "token_endpoint": ISSUER + "/oauth/token"}
                if (protected.get("resource") != RESOURCE or ISSUER not in protected["authorization_servers"]
                        or SCOPE not in protected["scopes_supported"]
                        or any(service.get(k) != v for k, v in expected.items())
                        or "S256" not in service["code_challenge_methods_supported"]):
                    raise ArchiveError("Resmî bağlantı adresi veya izinler değişti. Bağlantı durduruldu.", 502)
                if saved.get("redirect") != redirect or not saved.get("client_id"):
                    registration = await client.post(ISSUER + "/oauth/register", json={
                        "client_name": "İlim Araştırma Arşivi", "redirect_uris": [redirect],
                        "response_types": ["code"], "grant_types": ["authorization_code"],
                        "token_endpoint_auth_method": "none", "scope": SCOPE,
                    })
                    client_id = registration.raise_for_status().json()["client_id"]
                    saved = {"client_id": client_id, "redirect": redirect}
                    self.vault.save(saved)
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
                code = f" (HTTP {error.response.status_code})" if isinstance(error, httpx.HTTPStatusError) else ""
                raise ArchiveError("İslam Arşivi bağlantısı başlatılamadı" + code + ".", 502) from None
            login = Login(secrets.token_urlsafe(32), secrets.token_urlsafe(32), secrets.token_urlsafe(64),
                          redirect, saved["client_id"], time.monotonic() + 900)
            self.pending = login
            return ISSUER + "/oauth/authorize?" + urlencode({
                "client_id": login.client_id, "redirect_uri": redirect, "state": login.state,
                "response_type": "code", "resource": RESOURCE, "scope": SCOPE,
                "code_challenge": create_s256_code_challenge(login.verifier), "code_challenge_method": "S256",
            }), login.browser

    async def finish(self, params, browser):
        async with self.lock:
            login = self.pending
            if (not login or login.deadline < time.monotonic()
                    or not secrets.compare_digest(login.state.encode(), params.get("state", "").encode())
                    or not secrets.compare_digest(login.browser.encode(), browser.encode())
                    or params.get("iss", ISSUER) != ISSUER):
                return "expired"
            self.pending = None
            if params.get("error") or not params.get("code"):
                return "cancelled"
            try:
                async with transport() as client:
                    response = await client.post(ISSUER + "/oauth/token", data={
                        "grant_type": "authorization_code", "client_id": login.client_id,
                        "code": params["code"], "code_verifier": login.verifier,
                        "redirect_uri": login.redirect, "resource": RESOURCE,
                    })
                    token = response.raise_for_status().json()
                if (token["token_type"].lower() != "bearer" or token.get("scope", SCOPE).split() != [SCOPE]
                        or not token["access_token"]):
                    return "failed"
                self.vault.save({"client_id": login.client_id, "redirect": login.redirect,
                                 "access_token": token["access_token"],
                                 "expires_at": time.time() + int(token.get("expires_in", 3600))})
                return "connected"
            except (httpx.HTTPError, KeyError, TypeError, ValueError, ArchiveError):
                return "failed"

    async def disconnect(self):
        async with self.lock:
            self.pending = None
            saved = self.vault.load()
            revoked = True
            if saved.get("access_token"):
                try:
                    async with transport() as client:
                        response = await client.post(ISSUER + "/oauth/revoke", data={
                            "token": saved["access_token"], "client_id": saved["client_id"],
                            "token_type_hint": "access_token",
                        })
                        revoked = response.is_success
                except httpx.HTTPError:
                    revoked = False
                self.vault.save({key: saved[key] for key in ("client_id", "redirect")})
            return revoked

    async def request(self, name=None, arguments=None):
        saved = self.vault.load()
        if not active(saved):
            raise ArchiveError(AUTH_REQUIRED, 401)
        from mcp import ClientSession
        from mcp.client.streamable_http import streamable_http_client
        try:
            async with asyncio.timeout(45), transport(headers={
                "Authorization": "Bearer " + saved["access_token"]
            }) as client, streamable_http_client(RESOURCE, http_client=client) as (read, write, _), \
                    ClientSession(read, write) as session:
                await session.initialize()
                tools = await read_tools(session)
                if name is None:
                    return tools
                if name in {tool.name for tool in tools}:
                    return await session.call_tool(name, arguments)
            raise ArchiveError("Bu araç güncel okuma listesinde bulunmuyor.", 422)
        except ArchiveError:
            raise
        except Exception as exc:
            if unauthorized(exc):
                async with self.lock:
                    if self.vault.load() == saved:
                        self.vault.save({key: saved[key] for key in ("redirect", "client_id")})
                raise ArchiveError(AUTH_REQUIRED, 401) from None
            raise ArchiveError("Kütüphane yanıtı alınamadı. Bağlantıyı kontrol edin.", 502) from None


def unauthorized(error):
    if isinstance(error, BaseExceptionGroup):
        return any(unauthorized(child) for child in error.exceptions)
    return isinstance(error, httpx.HTTPStatusError) and error.response.status_code == 401


async def read_tools(session):
    tools, cursor = [], None
    for _ in range(10):
        page = await session.list_tools(cursor=cursor)
        for tool in page.tools:
            hints = tool.annotations
            if hints and (hints.readOnlyHint is False or hints.destructiveHint is True):
                continue
            tools.append(tool)
        if not page.nextCursor:
            break
        cursor = page.nextCursor
    return tools
