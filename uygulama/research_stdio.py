"""Project-only stdio entry point. Shares the Windows session, never the archive."""
import asyncio

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

from .archive import ArchiveError
from .research_client import ResearchClient, active

server = Server("ilim-islamarsivi")
client = ResearchClient()
STATUS = "ilim_baglanti_durumu"
STATUS_TOOL = types.Tool(name=STATUS, description="İslam Arşivi kütüphanesine salt okunur bağlantı durumunu gösterir.",
                         inputSchema={"type": "object", "properties": {}, "additionalProperties": False},
                         annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False))


@server.list_tools()
async def list_tools():
    tools = [STATUS_TOOL]
    try:
        if active(client.vault.load()):
            tools.extend(t for t in await client.request() if t.name != STATUS)
    except ArchiveError:
        pass
    return tools


@server.call_tool()
async def call_tool(name, arguments):
    try:
        if name == STATUS:
            if not active(client.vault.load()):
                value = "İlim’de Kaynaklı araştırma bölümünden bağlanın. http://127.0.0.1:8765/#arastirma"
            else:
                value = f"Bağlı. {len(await client.request())} kütüphane aracı mevcut."
            return [types.TextContent(type="text", text=value)]
        return await client.request(name, arguments)
    except ArchiveError as exc:
        return types.CallToolResult(isError=True, content=[types.TextContent(type="text", text=str(exc))])


async def main():
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
