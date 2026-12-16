"""MCP sunucusu giriş noktası."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from .tools import rates

INSTRUCTIONS = (
    "TCMB döviz kurlarını getirir ve para birimleri arasında çevrim yapar. "
    "Tutarları metin olarak gönderin (ör. \"1250.50\"); sonuçlar kuruşa yuvarlanır."
)


def create_server() -> MCPServer:
    mcp = MCPServer("tcmb", instructions=INSTRUCTIONS)
    rates.register(mcp)
    return mcp


mcp = create_server()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
