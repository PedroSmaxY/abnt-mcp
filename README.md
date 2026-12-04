# ABNT Copilot MCP

**Servidor Model Context Protocol para Padronização, Auditoria e Conformidade Documental Acadêmica (ABNT/IBGE)**

[![Python Version](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/)
[![FastMCP](https://img.shields.io/badge/FastMCP-4.2.7-green)](https://gofastmcp.com)
[![ABNT Standard](https://img.shields.io/badge/ABNT-NBR%2014724%20%7C%2010520%20%7C%206023%20%7C%206022-darkred)](https://www.abnt.org.br/)
[![License: MIT](https://img.shields.io/badge/license-MIT-purple.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-98%20passed-brightgreen)](tests/)
[![Coverage](https://img.shields.io/badge/coverage-88%25-brightgreen)](tests/)
[![CI/CD](https://github.com/PedroSmaxY/abnt-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/PedroSmaxY/abnt-mcp/actions/workflows/ci.yml)

---

## 1. Apresentação e Justificativa Científica

A elaboração de manuscritos técnico-científicos no Brasil — compreendendo Trabalhos de Conclusão de Curso (TCC), dissertações de mestrado, teses de doutorado, artigos para periódicos e trabalhos acadêmicos de disciplina — exige estrita consonância com o arcabouço normativo estabelecido pela **Associação Brasileira de Normas Técnicas (ABNT)** e pelas diretrizes de representação tabular do **Instituto Brasileiro de Geografia e Estatística (IBGE)**.

Apesar da ampla disseminação de Grandes Modelos de Linguagem (LLMs) como assistentes na pesquisa acadêmica, observa-se uma taxa reincidente de desvios normativos e alucinações estruturais, tais como:

1. **Persistência de padrões revogados:** Utilização de autoria em CAIXA ALTA dentro de parênteses, prática formalmente extinta pela atualização da **ABNT NBR 10520:2023**;
2. **Inconsistências bibliográficas cruzadas:** Citações órfãs no corpo do texto e obras listadas nas referências finais que jamais foram citadas;
3. **Ausência de distinção tipográfica entre Tabelas e Quadros:** Violação sistemática das Normas Tabulares do IBGE (1993), que estabelecem o fechamento aberto para dados quantitativos e fechado para representações conceituais;
4. **Desvios de impessoalidade:** Frequente introdução de pronomes em primeira pessoa e asserções opinativas desprovidas de respaldo empírico ou bibliográfico.

O **ABNT Copilot MCP** (`abnt-mcp`) implementa uma camada de infraestrutura via **Model Context Protocol (MCP)**, dotando ambientes de desenvolvimento, clientes de IA e pesquisadores de mecanismos programáticos de auditoria, formatação formal, consulta em bases científicas indexadas e compilação direta para PDF.

---

## Sumário

| Tópico | Descrição |
| :--- | :--- |
| [1. Apresentação e Justificativa Científica](#1-apresentação-e-justificativa-científica) | Visão geral, problema resolvido e propósito do servidor MCP |
| [2. Marco Regulatório e Normas Contempladas](docs/marco-regulatorio.md) | Normas ABNT (`14724`, `14724 Enxuto`, `6022`, `10520:2023`, `6023:2018`, `6024`, `6027`, `6028`) e IBGE (`1993`) |
| [3. Arquitetura dos Pilares e Motor SDD](docs/arquitetura.md) | Pilares 1–4 e Spec-Driven Development (`abnt.spec.json`) |
| [4. Especificação Técnica das Interfaces MCP](docs/interfaces-mcp.md) | 19 ferramentas (`@mcp.tool`), 3 prompts (`@mcp.prompt`) e 8 recursos (`@mcp.resource`) |
| [5. Como Instalar](#como-instalar) | Execução instantânea com `uvx` e instalação via `uv` ou `pip` |
| [6. Configuração nos Ambientes de Pesquisa](docs/ambientes-pesquisa.md) | Claude Desktop, Cursor IDE e Google Antigravity / Gemini CLI |
| [7. Garantia de Qualidade, Cobertura e CI/CD](docs/qualidade-testes.md) | Suíte `pytest`, cobertura por módulo e esteira GitHub Actions |
| [8. Como Citar este Projeto](docs/como-citar.md) | Referência ABNT NBR 6023:2018 e entrada BibTeX |
| [9. Governança SDD, Licença e Contribuições](docs/governanca.md) | Licença MIT, [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) e [`specs/`](specs/) |
| [10. Contribuidores](#contribuidores) | Painel automático de colaboradores via Pull Requests |

---

## Como Instalar

O servidor é compatível com Python `>=3.10` e preparado para execução direta através do gerenciador de ambientes [uv](https://docs.astral.sh/uv/):

### Execução Instantânea via `uvx` (Zero Configuração)
```bash
# Execução direta da versão mais recente via GitHub:
uvx --from git+https://github.com/PedroSmaxY/abnt-mcp abnt-mcp

# Ou via PyPI:
uvx abnt-mcp
```

### Instalação via Gerenciador de Pacotes
```bash
# Utilizando uv:
uv pip install abnt-mcp

# Utilizando pip tradicional:
pip install abnt-mcp

# Execução do servidor MCP (transporte stdio padrão):
abnt-mcp
```

> Para configurar o servidor no **Claude Desktop**, **Cursor IDE** ou **Google Antigravity / Gemini CLI**, consulte [Configuração nos Ambientes de Pesquisa](docs/ambientes-pesquisa.md).

---

## Contribuidores

Agradecemos a todas as pessoas que contribuem para a evolução do **ABNT Copilot MCP**. Todo colaborador que tiver um *Pull Request* aprovado e mesclado à *branch* `main` passa a figurar automaticamente no painel abaixo:

<a href="https://github.com/PedroSmaxY/abnt-mcp/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=PedroSmaxY/abnt-mcp" alt="Contribuidores do abnt-mcp" />
</a>

Quer contribuir? Siga o guia em [CONTRIBUTING.md](CONTRIBUTING.md) e abra um [Pull Request](https://github.com/PedroSmaxY/abnt-mcp/pulls).
