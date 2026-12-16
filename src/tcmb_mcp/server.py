"""MCP sunucusu giriş noktası."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from .tools import calendar, rates, tax

INSTRUCTIONS = (
    "Türkiye'ye özgü finansal yardımcı araçlar: TCMB döviz kurları ve çevrim, "
    "resmi tatiller ve iş günü hesapları, KDV / tevkifat / stopaj hesapları. "
    "Tutarları metin olarak gönderin (ör. \"1250.50\"); sonuçlar kuruşa yuvarlanır."
)


def create_server() -> MCPServer:
    mcp = MCPServer("tcmb", instructions=INSTRUCTIONS)
    rates.register(mcp)
    calendar.register(mcp)
    tax.register(mcp)
    return mcp


mcp = create_server()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
