[← Voltar ao README principal](../README.md)

# Configuração nos Ambientes de Pesquisa

Após instalar ou disponibilizar o servidor via `uvx` (veja a seção [Como Instalar](../README.md#como-instalar)), configure o cliente MCP de sua preferência:

## Claude Desktop

Edite o arquivo de configuração do Claude Desktop (`claude_desktop_config.json`):
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS / Linux:** `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "abnt-mcp": {
      "command": "uvx",
      "args": ["abnt-mcp"]
    }
  }
}
```

## Cursor IDE

No diretório raiz da sua pesquisa ou globalmente nas preferências do Cursor, configure `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "abnt-mcp": {
      "command": "uvx",
      "args": ["abnt-mcp"]
    }
  }
}
```

## Google Antigravity / Gemini CLI

No arquivo de registro de servidores MCP (`mcp_config.json`):

```json
{
  "mcpServers": {
    "abnt-mcp": {
      "command": "uvx",
      "args": ["abnt-mcp"]
    }
  }
}
```
