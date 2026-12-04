[← Voltar ao README principal](../README.md)

# Especificação Técnica das Interfaces MCP

O servidor expõe formalmente **19 ferramentas**, **3 prompts orientados** e **8 recursos canônicos** sob a especificação do Model Context Protocol.

## 1. Ferramentas Operacionais (`@mcp.tool`)

| Identificador | Parâmetros de Entrada | Descrição Formal |
| :--- | :--- | :--- |
| `scaffold_academic_project` | `project_path: str`, `title: str`, `author: str`, `document_type: "tcc"\|"dissertacao"\|"tese"\|"artigo"\|"trabalho" = "tcc"`, `format: "typst"\|"latex"\|"markdown" = "typst"`, `sample_pdf_path: str?`, `logo_path: str?`, ... | Inicializa a árvore do projeto com injeção dinâmica dos 9 elementos pré-textuais e listas reativas (ou estrutura enxuta para `"trabalho"`), aprendendo o perfil e brasão/logotipo de um PDF modelo. |
| `init_research_spec` | `project_path: str`, `title: str`, `research_problem: str = ""`, `general_objective: str = ""`, `specific_objectives: list?`, `methodology_summary: str = ""`, `document_type: "tcc"\|"dissertacao"\|"tese"\|"artigo"\|"trabalho" = "tcc"`, `sample_pdf_path: str?`, `logo_path: str?`, ... | Inicializa o manifesto científico SDD (`abnt.spec.json` e `SPEC.md`) em 3 camadas no projeto (objetivos específicos opcionais para `"trabalho"`). |
| `audit_research_spec` | `project_path: str`, `spec_path: str?` | Audita o manuscrito contra `abnt.spec.json`, validando objetivos (`OBJ-XX`), regras da instituição, ilustrações/tabelas, prontidão (`submission_readiness`) e salvando relatórios em `.abnt-mcp/`. |
| `simulate_banca` | `project_path: str` | Simula arguição de banca examinadora com notas por eixo e cobrança direta de objetivos específicos pendentes. |
| `check_structure` | `project_path: str`, `standard: "ABNT_14724"\|"ABNT_6022"\|"ABNT_14724_ENXUTO" = "ABNT_14724"` | Analisa a conformidade dos elementos pré, textuais e pós-textuais (NBR 14724 completa, perfil enxuto e NBR 6022) de fontes ou PDFs. |
| `audit_illustrations_and_tables` | `project_path: str` | Audita figuras, tabelas e quadros (chamada prévia obrigatória, `Fonte:`, caminhos de imagem, sequência e distinção `Tabela` vs `Quadro` IBGE). |
| `validate_citations` | `project_path: str`, `bib_path: str?` | Auditoria cruzada entre texto e referências, apontando citações órfãs e violações de caixa alta. |
| `analyze_tone` | `text: str` | Mensura o índice de rigor científico (0-100), sinalizando primeira pessoa e coloquialismos. |
| `format_citation` | `authors: list[str]`, `year: str\|int`, `style: str`, `quote_type: str`, `page: str?`, `quote_text: str?` | Formatação de citações diretas (curtas/longas) e indiretas sob a NBR 10520:2023. |
| `format_reference` | `entry_type: str`, `title: str`, `year: str\|int`, `authors: list?`, `journal_name: str?`, `publisher: str?`, ... | Elaboração de referências conforme NBR 6023:2018 com destaque exclusivo no título principal. |
| `format_figure` | `image_path: str`, `caption: str`, `source: str`, `figure_number: int\|str` | Gera snippets para inserção formal de ilustrações (topo, centro, base com fonte e chamada textual). |
| `format_table` | `title: str`, `headers: list[str]`, `rows: list[list[str]]`, `source: str`, `category: "tabela"\|"quadro"` | Formatação de tabelas (Normas IBGE, laterais abertas) ou quadros (ABNT, bordas fechadas). |
| `format_equation` | `expression: str`, `equation_number: int\|str = 1`, `variable_definitions: list?\|str?`, `label: str?`, `target_format: str = "typst"` | Formatação de equações matemáticas centralizadas, numeradas à direita e variáveis sem recuo (NBR 14724 item 5.9 e NBR14724-R04). |
| `generate_academic_resumo` | `context: str`, `objective: str`, `methodology: str`, `results: str`, `conclusion: str`, `keywords: list[str]`, `language: "pt"\|"en"` | Redação de resumo ou abstract canônico contínuo (NBR 6028) com validação de extensão. |
| `search_academic_papers` | `query: str`, `source: "all"\|"crossref"\|"scielo"`, `limit: int = 5` | Recuperação de artigos indexados com DOI, resumo e metadados estruturados. |
| `fetch_bibtex_by_doi` | `doi: str`, `bib_file: str?` | Recupera a entrada BibTeX oficial via negociação de conteúdo e anexa ao `.bib` sem duplicatas. |
| `clean_bibtex_file` | `bib_path: str`, `output_path: str?` | Higienização de arquivos BibTeX, conversão para UTF-8 estrito e normalização de meses ABNT. |
| `compile_tcc` | `project_path: str`, `engine: "auto"\|"typst"\|"latex"\|"markdown"` | Compilação direta para PDF no padrão ABNT com diagnóstico de erros e indicação de linhas. |
| `read_pdf_section` | `pdf_path: str`, `pages: list[int]?`, `start_page: int?`, `end_page: int?` | Extração seletiva de texto e contagem lexical de documentos PDF para fins de auditoria. |

## 2. Prompts de Orientação e Revisão (`@mcp.prompt`)

- **`revisar_capitulo(texto, foco)`**: Instruções parametrizadas para parecer técnico contendo nota de rigor científico, diagnóstico de impessoalidade e proposta de reformulação.
- **`formatar_citacao(trecho, autor, ano, pagina, tipo)`**: Geração de blocos canônicos de citação para Markdown, LaTeX (`abntex2`) e Typst.
- **`simular_banca(projeto_path)`**: Análise de vulnerabilidades metodológicas, conformidade com a introdução e as principais perguntas de arguição para defesa oral.

## 3. Recursos Canônicos Integrados (`@mcp.resource`)

- `abnt://guia/citacoes`: Síntese executiva da ABNT NBR 10520:2023.
- `abnt://guia/estrutura`: Checklist completo da NBR 14724:2011 e NBR 6024:2012.
- `abnt://guia/referencias`: Matriz tipológica de referências bibliográficas da NBR 6023:2018.
- `abnt://guia/sdd`: Guia de Escrita Acadêmica Orientada a Especificações (SDD).
- `abnt://template/latex`: Template funcional completo para LaTeX configurado com abnTeX2.
- `abnt://template/typst`: Template funcional moderno em Typst com geometria física 3-3-2-2.
- `abnt://template/markdown`: Template Pandoc com cabeçalho YAML e metadados para CSL.
- `abnt://template/spec`: Template JSON em 3 camadas do manifesto `abnt.spec.json`.

Consulte também o contrato formal em [specs/03-mcp-tools-contract.spec.md](../specs/03-mcp-tools-contract.spec.md).
