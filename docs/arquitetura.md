[← Voltar ao README principal](../README.md)

# Arquitetura dos Pilares e Motor SDD (*Spec-Driven Development*)

O núcleo do sistema opera segregado em pilares modulares governados por especificações canônicas ([`specs/`](../specs/)):

```text
abnt-mcp/
├── specs/               # Especificações SDD Canônicas (Normas, Schema e Contratos MCP)
├── src/abnt_mcp/
│   └── pillars/
│       ├── diagnostics.py   # Pilar 1: Análise Estrutural (14724/6022), Tom Científico e Auditoria
│       ├── writing.py       # Pilar 2: Citações 2023, Referências 6023, Resumos e Figuras
│       ├── compiler.py      # Pilar 3: Compilação Multi-engine (Typst Rust Nativo e LaTeX)
│       ├── advisory.py      # Pilar 4: Crossref, SciELO, BibTeX por DOI e Simulação de Banca
│       └── spec.py          # Motor SDD: Manifesto Científico abnt.spec.json / SPEC.md
```

## Pilar 1: Analisar & Diagnosticar
- **Validação Estrutural (NBR 14724, NBR 14724 Enxuto e NBR 6022):** Valida a hierarquia documental para monografias completas (`ABNT_14724`), trabalhos acadêmicos enxutos de disciplina e relatórios (`ABNT_14724_ENXUTO` — exigindo apenas Capa, Folha de Rosto, Sumário, Introdução, Desenvolvimento, Conclusão e Referências) e artigos científicos periódicos (`ABNT_6022`), emitindo diagnósticos rastreáveis por IDs canônicos (`NBR14724-R01`, `NBR14724-R02`, `NBR14724-R05`, `NBR6022-R01`, `NBR6024-R01`). Analisa fontes `.tex`, `.md`, `.typ` e arquivos compilados `.pdf`.
- **Auditoria Cruzada Citações vs. Referências:** Identifica chaves órfãs no texto e entradas inertes no arquivo `.bib`, compatível com chamadas LaTeX (`\cite`, `\citeonline`, `\apud`, `\citep`), Markdown (`[@ref]`, `@ref`) e Typst (`@ref`).
- **Análise de Impessoalidade e Rigor:** Detecta pronomes de primeira pessoa, adjetivação hiperbólica, coloquialismos e parágrafos sem fundamentação.

## Pilar 2: Redigir & Reformular
- **Formatador de Citações (NBR 10520:2023):** Assegura autoria em caixa baixa-alta dentro de parênteses `(Silva; Santos, 2023)` e posicionamento do ponto final após os parênteses da indicação da fonte.
- **Formatador de Figuras e Ilustrações (NBR 14724):** Gera a chamada textual obrigatória, identificação superior (`Figura X – Título`) e fonte no rodapé (`Fonte: Elaborado pelo autor (Ano).`) acoplada sem vãos.
- **Diferenciação Tabular IBGE (1993):** Implementa o padrão canônico com laterais e divisórias abertas em Tabelas e fechamento em moldura completa para Quadros.
- **Formatador de Equações e Fórmulas (NBR 14724 item 5.9 e NBR14724-R04):** Equações centralizadas e destacadas do texto com numeração consecutiva entre parênteses à margem direita, com explicação de variáveis iniciada por "onde:" sem recuo de parágrafo e entrelinha simples.
- **Gerador de Resumo (NBR 6028:2021):** Síntese em parágrafo único de 150 a 500 palavras estruturada em contexto, objetivo, metodologia, resultados e conclusão.

## Pilar 3: Testar & Compilar
- **Motor Tipográfico Nativo Embutido:** Compilação ultra-rápida via biblioteca nativa em Rust (`typst`), entregando arquivos `.pdf` diretamente sem demandar a instalação de distribuições externas de LaTeX no sistema operacional.
- **Ciclo Completo abnTeX2:** Suporte ao ciclo multi-pass (`pdflatex -> bibtex -> pdflatex -> pdflatex`) ou `latexmk` para resolução irrestrita de referências cruzadas `[?]`.
- **Linter de Sintaxe Pré-compilação:** Mapeamento de ambientes desbalanceados (`\begin{...}` sem `\end{...}`) e caracteres especiais desprotegidos com identificação da linha exata.

## Pilar 4 & Motor SDD: Mentoria, Banca Examinadora e Especificação Científica
- **Escrita Acadêmica Orientada a Especificação (`abnt.spec.json` & `SPEC.md`):** Formaliza em 3 camadas o Perfil Normativo, a Matriz Científica (`OBJ-01`, `OBJ-02`...) e os Capítulos Planejados, auditando automaticamente se cada objetivo específico prometido na Introdução foi desenvolvido no texto e respondido na Conclusão.
- **Suporte a Trabalhos Acadêmicos Enxutos (`document_type="trabalho"`):** Permite inicializar specs e gerar esqueletos em Typst, LaTeX e Markdown sob o perfil `ABNT_14724_ENXUTO` (`NBR14724-R05`), dispensando Resumo, Abstract, Folha de Aprovação, listas pré-textuais opcionais e a matriz obrigatória de objetivos específicos (`OBJ-XX`).
- **Recuperação de Literatura Primária:** Consulta em tempo real às APIs abertas do **Crossref** e da rede **SciELO**, obtendo metadados completos (DOI, resumo, periódico e autores).
- **Consistência de BibTeX por DOI:** Obtenção automática de metadados oficiais diretamente de `doi.org` com deduplicação nativa.
- **Simulador de Banca Avaliadora:** Avaliação determinística do alinhamento entre os objetivos específicos da `abnt.spec.json` e os achados das Considerações Finais, formulando arguições personalizadas para objetivos pendentes.
