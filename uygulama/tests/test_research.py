import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unicodedata
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import httpx
from fastapi import FastAPI
from mcp import types

from uygulama.archive import Archive
from uygulama.islamarsivi import BOOK_URL, NOTE
from uygulama.library import notes, parse_document
from uygulama.research_api import research_entries, research_router
from uygulama.research_client import CALLBACK, ISSUER, RESOURCE, SCOPE, ResearchClient


class MemoryVault:
    def __init__(self):
        self.data = {}

    def load(self):
        return dict(self.data)

    def save(self, data):
        self.data = data.copy()


class ResearchTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.archive = Archive(Path(directory.name) / "test.db")
        self.archive.initialize()
        self.vault = MemoryVault()
        self.client = ResearchClient(self.vault)
        app = FastAPI()
        app.include_router(research_router(self.archive, self.client))
        from uygulama.archive import ArchiveError
        from fastapi.responses import JSONResponse

        @app.exception_handler(ArchiveError)
        async def archive_error(request, exc):
            return JSONResponse({"detail":str(exc)}, status_code=exc.status)

        self.origin = "http://127.0.0.1:8765"
        self.http = httpx.AsyncClient(base_url=self.origin, transport=httpx.ASGITransport(app),
                                      headers={"origin":self.origin})
        self.addAsyncCleanup(self.http.aclose)
        self.quote = "نَصٌّ تَجْرِيبِيٌّ لِلتَّحَقُّقِ"
        self.calls = []
        def mock_client(**kwargs):
            return httpx.AsyncClient(transport=httpx.MockTransport(self.provider), **kwargs)
        mock = patch("uygulama.research_client.transport", mock_client)
        mock.start()
        self.addCleanup(mock.stop)

    def provider(self, request):
        self.assertEqual(request.url.host, "mcp.islamarsivi.com")
        path = request.url.path
        if path.endswith("/oauth-protected-resource/mcp"):
            return httpx.Response(200, json={"resource":RESOURCE, "authorization_servers":[ISSUER],
                                             "scopes_supported":[SCOPE]})
        if path.endswith("/oauth-authorization-server"):
            return httpx.Response(200, json={"issuer":ISSUER,"token_endpoint":ISSUER+"/oauth/token",
                "registration_endpoint":ISSUER+"/oauth/register","authorization_endpoint":ISSUER+"/oauth/authorize",
                "code_challenge_methods_supported":["S256"]})
        if path == "/oauth/register":
            self.assertEqual(json.loads(request.content)["scope"], SCOPE)
            return httpx.Response(201, json={"client_id":"test-client"})
        if path == "/oauth/token":
            fields = parse_qs(request.content.decode())
            self.assertEqual(fields["resource"], [RESOURCE])
            self.assertIn("code_verifier", fields)
            return httpx.Response(200, json={"access_token":"test-only", "expires_in":1800,
                                            "scope":SCOPE, "token_type":"Bearer"})
        if path == "/oauth/revoke":
            return httpx.Response(200)
        self.assertEqual(path, "/mcp")
        self.assertEqual(request.headers["authorization"], "Bearer test-only")
        if request.method != "POST":
            return httpx.Response(405)
        data = json.loads(request.content)
        if "id" not in data:
            return httpx.Response(202)
        if data["method"] == "initialize":
            result = {"protocolVersion":data["params"]["protocolVersion"], "capabilities":{"tools":{}},
                      "serverInfo":{"name":"test", "version":"1"}}
        elif data["method"] == "tools/list":
            result = {"tools":[{"name":"find_text","inputSchema":{"type":"object","properties":{"q":{"type":"string"}}}},
                               {"name":"edit","inputSchema":{"type":"object"},"annotations":{"destructiveHint":True}}]}
        else:
            self.assertEqual(data["method"], "tools/call")
            self.calls.append(data["params"])
            result = {"content":[{"type":"text","text":self.quote+"\n"+BOOK_URL}]}
        return httpx.Response(200, json={"jsonrpc":"2.0","id":data["id"],"result":result})

    async def test_login_state_cookie_scope_and_revocation(self):
        response = await self.http.post("/api/research/connect", json={})
        params = parse_qs(urlsplit(response.json()["url"]).query)
        self.assertEqual(params["scope"], [SCOPE])
        self.assertEqual(params["code_challenge_method"], ["S256"])
        self.assertEqual(params["redirect_uri"],[self.origin + CALLBACK])
        valid = {"state":params["state"][0],"code":"temporary","iss":ISSUER}
        self.assertEqual(await self.client.finish(valid, "wrong-browser"), "expired")
        for key in ["state","iss"]:
            rejected = await self.http.get(CALLBACK, params={**valid, key:"bad"})
            self.assertEqual(rejected.headers["location"],"/#arastirma/expired")
        self.assertNotIn("access_token",self.vault.load())
        authorized = await self.http.get(CALLBACK,params=valid)
        self.assertEqual(authorized.headers["location"],"/#arastirma/connected")
        self.assertEqual((await self.http.get(CALLBACK,params=valid)).headers["location"],"/#arastirma/expired")
        status = await self.http.get("/api/research/status")
        self.assertTrue(status.json()["connected"])
        self.assertNotIn("test-only",status.text)
        self.assertTrue((await self.http.post("/api/research/disconnect",json={})).json()["revoked"])
        self.assertNotIn("access_token",self.vault.load())

    async def test_tools_live_sdk_and_note_roundtrip(self):
        self.vault.save({"access_token":"test-only","expires_at":time.time()+1800})
        tools = await self.http.post("/api/research/tools",json={})
        self.assertEqual([t["name"] for t in tools.json()],["find_text"])
        payload = {"name":"find_text","arguments":{"q":"Fâtiha"}}
        denied = await self.http.post("/api/research/query", json={**payload,"name":"edit"})
        self.assertEqual(denied.status_code,422)
        response = await self.http.post("/api/research/query",json=payload)
        self.assertEqual(response.status_code,200, response.text)
        self.assertEqual(self.calls[0]["arguments"],payload["arguments"])
        self.assertEqual(notes(self.archive)["total"],0)
        note = {"title":"Deneme","quotation":self.quote+"!","book":"Tefsir","volume":"1",
                "page":"140","book_url":BOOK_URL,"discipline":"Tefsir","comment":"İncelenecek"}
        capture = {"result_id":response.json()["result_id"],"note":note}
        self.assertEqual((await self.http.post("/api/research/capture",json=capture)).status_code,422)
        note["quotation"] = self.quote
        result = await self.http.post("/api/research/capture",json=capture)
        self.assertEqual(result.status_code,200,result.text)
        self.assertTrue((await self.http.post("/api/research/capture",json=capture)).json()["duplicate"])
        row, = notes(self.archive)["items"]
        self.assertEqual(row["origin_title"],"İslam Arşivi · MCP")
        self.assertEqual((row["state"],row["quotation"]),("review",self.quote))
        exported = self.archive.export()
        event, = [h["snapshot"] for h in exported["history"] if h["action"]=="library_import"]
        self.assertEqual(event["channel"],"mcp")
        self.assertEqual(event["research"]["arguments"],payload["arguments"])
        self.assertNotIn("test-only", json.dumps(exported))

    def test_quote_comparison_preserves_raw_text(self):
        canonical = unicodedata.normalize("NFC", self.quote)
        self.assertNotEqual(canonical, self.quote)
        for found, expected in ((self.quote, "birebir"), (canonical, "unicode"), (self.quote+"!", "farklı")):
            reply = {"sonuc":"tam", "bulunan":{"kitap_id":8473}, "kaynaktaki_ibare":found}
            entry, = research_entries("alinti_dogrula", {"metin":self.quote}, json.dumps(reply))
            self.assertEqual(entry["comparison"], expected)
            self.assertEqual(entry["text"], found)

    async def test_each_page_retains_its_own_text_and_pagination(self):
        page = {"kitap_id":8473, "eser":"Tefsir", "muellif":"İbn Kesîr",
                "sayfalar":[{"sayfa":190, "basili_sayfa":"140", "cilt":1, "pdf_dosya_sayfasi":141,
                             "baglanti":BOOK_URL, "metin":self.quote},
                            {"sayfa":191, "basili_sayfa":"141", "cilt":1, "metin":"Başka sayfa"}]}
        reply = types.CallToolResult(content=[types.TextContent(type="text",text=json.dumps(page))])
        with patch.object(self.client, "request", return_value=reply):
            result = (await self.http.post("/api/research/query", json={
                "name":"sayfa_oku","arguments":{"kitap_id":8473,"sayfa":190}})).json()
        note = {**result["entries"][0]["source"], "title":"İnceleme", "quotation":self.quote}
        capture = {"result_id":result["result_id"], "entry":0, "note":note}
        for change in ({"entry":None}, {"entry":2}, {"note":{**note, "quotation":"Başka sayfa"}},
                       {"note":{**note, "page":"141"}}, {"note":{**note, "pdf_page":"140"}},
                       {"note":{**note, "library_page":"191"}}):
            res = await self.http.post("/api/research/capture", json={**capture, **change})
            self.assertEqual(res.status_code, 422, res.text)
        self.assertEqual(notes(self.archive)["total"], 0)
        res = await self.http.post("/api/research/capture", json=capture)
        self.assertEqual(res.status_code, 200, res.text)
        row, = notes(self.archive)["items"]
        self.assertEqual((row["volume"], row["page"], row["library_page"], row["pdf_page"]),
                         ("1", "140", "190", "141"))
        self.assertEqual(row["quotation"], self.quote)

    async def test_lookup_requires_one_matching_page_and_retains_provenance(self):
        page = {"sayfa":190,"cilt":1,"basili_sayfa":140,"metin":self.quote}
        location = {**page,"pdf_dosya_sayfasi":141}
        edition = {"kitap_id":8473,"eser":"Tefsir","baski":"2. baskı","pdf_metin_iliskisi":"Kontrol gerekli"}
        def answer(payload):
            return types.CallToolResult(content=[types.TextContent(type="text",text=json.dumps(payload))])
        for book, links, pdf in ((8473, [location], "141"), (8473, [location, location], ""),
                                 (8473, [{**location,"sayfa":191}], ""), (486, [location], "")):
            calls = [answer({"kitap_id":8473,"eser":"Tefsir","sayfalar":[page]}),
                     answer(edition), answer({"kitap_id":book,"eslesmeler":links})]
            with patch.object(self.client, "request", side_effect=calls):
                reply = await self.http.post("/api/research/query",json={
                    "name":"sayfa_oku","arguments":{"kitap_id":8473,"sayfa":190}})
                key = {"result_id":reply.json()["result_id"],"entry":0}
                info = await self.http.post("/api/research/bibliography",json=key)
                self.assertEqual(info.status_code,200,info.text)
                source = info.json()["source"]
                self.assertEqual(source["printing"],"2. baskı")
                self.assertEqual(source["pdf_page"],pdf)
                self.assertEqual(info.json()["pdf_relation"],"Kontrol gerekli")
                if pdf:
                    note = {**source, "title":"Künye", "quotation":self.quote}
                    saved = await self.http.post("/api/research/capture",json={**key,"note":note})
                    self.assertEqual(saved.status_code,200,saved.text)
        event, = [h["snapshot"] for h in self.archive.export()["history"] if h["action"]=="library_import"]
        research = event["research"]
        self.assertEqual(research["pdf_relation"],"Kontrol gerekli")
        self.assertEqual([ref["tool"] for ref in research["references"]],["eser_bilgisi","basili_sayfa_bul"])
        self.assertEqual(research["source"]["pdf_page"],"141")

    async def test_missing_login_and_foreign_origin(self):
        response = await self.http.post("/api/research/tools",json={})
        self.assertEqual(response.status_code,401)
        response = await self.http.post("/api/research/connect",json={},headers={"origin":"https://example.com"})
        self.assertEqual(response.status_code,403)
