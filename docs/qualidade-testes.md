[← Voltar ao README principal](../README.md)

# Garantia de Qualidade, Cobertura e CI/CD

A integridade do código-fonte e a fidelidade às normas técnicas são aferidas de forma contínua através de uma suíte automatizada no `pytest`, com auditoria de cobertura de código via `pytest-cov` e esteira de integração contínua (**GitHub Actions CI/CD**) multiplataforma.

## 1. Execução da Suíte de Testes

```bash
# Execução da suíte completa com análise de cobertura
uv run pytest -v --cov=abnt_mcp --cov-report=term-missing
```

```text
============================= 83 passed in 2.40s =============================
tests/test_advisory.py (4 testes)     -> Consulta Crossref/SciELO, DOI e Simulador de Banca
tests/test_compiler.py (5 testes)     -> Linter de ambientes, diagnóstico rico de erros Typst e engines
tests/test_diagnostics.py (7 testes)  -> Estrutura NBR 14724, auditoria de citações, linter NBR 10520 e tom científico
tests/test_edge_cases.py (23 testes)  -> Casos de borda (paginação NBR 14724, autores compostos, localizadores, IBGE vs ABNT)
tests/test_parsers.py (10 testes)     -> Extratores LaTeX/MD/Typst, linter/autofix NBR10520-R05 e extração de PDF
tests/test_sdd.py (16 testes)         -> Trava Anti-Drift SDD, CHANGELOG/SemVer, scaffolding, PDF/logo institucional e relatórios
tests/test_server.py (6 testes)       -> Registro e execução de tools, prompts e resources
tests/test_writing.py (12 testes)     -> Citações 2023, Referências 6023, Resumo, Figuras, Tabelas e Equações
```

## 2. Relatório de Cobertura de Código

A suíte assegura **87% de cobertura global** no núcleo do sistema:

| Módulo / Camada | Declarações | Cobertura | Escopo de Garantia |
| :--- | :---: | :---: | :--- |
| `abnt_mcp.config` | 32 | **100%** | Catálogo SDD (`NORMATIVE_RULES`), regexes normativas, meses ABNT e léxico |
| `abnt_mcp.models` | 198 | **100%** | Esquemas Pydantic e modelos de 3 camadas (`ResearchSpec`) |
| `abnt_mcp.parsers.citations` | 115 | **97%** | Extração, auditoria e linter/autofix de citações em LaTeX, MD e Typst |
| `abnt_mcp.pillars.diagnostics` | 279 | **91%** | Validação NBR 14724 / NBR 6022, auditoria de `.bib`, tom científico e paginação |
| `abnt_mcp.pillars.spec` | 383 | **91%** | Motor SDD (`abnt.spec.json`, `SPEC.md`, scaffolding institucional e auditoria) |
| `abnt_mcp.pillars.writing` | 242 | **88%** | NBR 10520:2023, NBR 6023:2018, NBR 6028, tabelas IBGE, figuras e equações |
| `abnt_mcp.server` | 121 | **88%** | Protocolo FastMCP (19 tools, 3 prompts, 8 resources) |
| `abnt_mcp.parsers.pdf_reader` | 248 | **83%** | Auditoria forense de paginação NBR 14724, extração visual e de logos |
| `abnt_mcp.pillars.advisory` | 153 | **82%** | Consultas Crossref, SciELO, BibTeX por DOI e banca integrada ao SDD |
| `abnt_mcp.parsers.bibtex` | 92 | **80%** | Sanitização, normalização e deduplicação de entradas |
| `abnt_mcp.pillars.compiler` | 261 | **70%** | Compilação nativa Typst, LaTeX abnTeX2, diagnóstico de erros e sugestões |
| **Total do Ecossistema** | **2158** | **87%** | **83 testes aprovados** |

## 3. Esteira de Integração Contínua (GitHub Actions)

A cada *push* ou *pull request* submetido à *branch* `main`, o pipeline automatizado ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) valida o projeto em matriz cruzada:

- **Sistemas Operacionais:** Ubuntu Linux (`ubuntu-latest`) e Windows Server (`windows-latest`).
- **Versões do Interpretador Python:** 3.10, 3.11 e 3.12.
- **Validações Automatizadas:** Resolução determinística com `uv sync`, execução completa dos 83 testes (incluindo trava anti-drift SDD) com relatório XML de cobertura e teste de integridade da CLI (`abnt-mcp --help`).
