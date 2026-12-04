"""Pilar 1: Analisar & Diagnosticar.

Validação Estrutural (NBR 14724), Auditoria de Citações vs Referências
e Análise de Tom e Rigor Científico.
"""

from __future__ import annotations
import re
import unicodedata
from pathlib import Path
from typing import Any

from abnt_mcp.config import (
    FIRST_PERSON_PRONOUNS,
    FIRST_PERSON_VERBS,
    VALUE_JUDGMENTS,
    COLLOQUIALISMS,
    RE_INVALID_SECTION_DOT,
    NORMATIVE_RULES,
    IGNORED_META_DOCS,
    IGNORED_PROJECT_DIRS,
)
from abnt_mcp.models import (
    DiagnosticItem,
    StructureCheckResult,
    ToneAnalysisResult,
    ToneIssue,
    CitationValidationResult,
    IllustrationAuditResult,
)
from abnt_mcp.parsers.citations import (
    extract_citations_from_project,
)
from abnt_mcp.parsers.bibtex import (
    extract_bib_keys_and_dois,
)


# Elementos da NBR 14724:2011 classificados (Monografias/TCC/Dissertações/Teses)
MANDATORY_ELEMENTS: dict[str, list[str]] = {
    "pre_textual": [
        "capa",
        "folha de rosto",
        "resumo",
        "abstract",
        "sumario",
    ],
    "textual": [
        "introducao",
        "desenvolvimento",  # engloba metodologia/resultados/fundamentacao
        "conclusao",        # ou consideracoes finais
    ],
    "post_textual": [
        "referencias",
    ],
}

# Elementos obrigatórios da NBR 6022:2018 (Artigos Científicos Periódicos)
MANDATORY_ELEMENTS_6022: dict[str, list[str]] = {
    "pre_textual": [
        "resumo",
        "abstract",
    ],
    "textual": [
        "introducao",
        "desenvolvimento",
        "conclusao",
    ],
    "post_textual": [
        "referencias",
    ],
}

# Elementos obrigatórios para Trabalhos Acadêmicos Enxutos (NBR 14724 simplificado)
MANDATORY_ELEMENTS_TRABALHO: dict[str, list[str]] = {
    "pre_textual": [
        "capa",
        "folha de rosto",
        "sumario",
    ],
    "textual": [
        "introducao",
        "desenvolvimento",
        "conclusao",
    ],
    "post_textual": [
        "referencias",
    ],
}

OPTIONAL_ELEMENTS: list[str] = [
    "lombada",
    "ficha catalografica",
    "errata",
    "folha de aprovacao",
    "dedicatoria",
    "agradecimentos",
    "epigrafe",
    "lista de ilustracoes",
    "lista de tabelas",
    "lista de quadros",
    "lista de abreviaturas",
    "lista de simbolos",
    "glossario",
    "apendices",
    "anexos",
    "indice",
]

# Padrões regex para detecção flexível nos fontes (.tex, .md, .typ) e no texto final extraído de PDF
ELEMENT_PATTERNS: dict[str, re.Pattern] = {
    "capa": re.compile(r"(\\begin\{capa\}|\\imprimircapa|#imprimircapa|#page\(|title:|#set document\(title:|\buniversidade\b|\bfaculdade\b|\binstituto federal\b|\bcentro universit[áa]rio\b)", re.IGNORECASE),
    "folha de rosto": re.compile(r"(\\imprimirfolhaderosto|folha\s*de\s*rosto|titlepage|trabalho\s*de\s*conclus[ãa]o|trabalho\s*acad[êe]mic|apresentado\s*[àa]\s*disciplina|disserta[çc][ãa]o|tese\s*apresentad|orientador:|professor(?:\(a\))?:)", re.IGNORECASE),
    "ficha catalografica": re.compile(r"(\\begin\{fichacatalografica\}|ficha\s*catalogr[áa]fica|dados\s*internacionais\s*de\s*cataloga[çc][ãa]o)", re.IGNORECASE),
    "folha de aprovacao": re.compile(r"(folha\s*de\s*aprova[çc][ãa]o|banca\s*examinadora|termo\s*de\s*aprova[çc][ãa]o)", re.IGNORECASE),
    "dedicatoria": re.compile(r"(\\begin\{dedicatoria\}|#dedicatoria|\bdedicat[óo]ria\b)", re.IGNORECASE),
    "agradecimentos": re.compile(r"(\\begin\{agradecimentos\}|#agradecimentos|\bagradecimentos\b)", re.IGNORECASE),
    "epigrafe": re.compile(r"(\\begin\{epigrafe\}|#epigrafe|\bep[íi]grafe\b)", re.IGNORECASE),
    "resumo": re.compile(r"(\\begin\{resumo\}|#resumo|\b#?resumo\b)", re.IGNORECASE),
    "abstract": re.compile(r"(\\begin\{abstract\}|#abstract|\b#?abstract\b)", re.IGNORECASE),
    "lista de ilustracoes": re.compile(r"(\\listoffigures|lista\s*de\s*ilustra[çc][õo]es|lista\s*de\s*figuras)", re.IGNORECASE),
    "lista de tabelas": re.compile(r"(\\listoftables|lista\s*de\s*tabelas)", re.IGNORECASE),
    "lista de quadros": re.compile(r"(\\listofquadros|lista\s*de\s*quadros)", re.IGNORECASE),
    "lista de abreviaturas": re.compile(r"(\\listofsiglas|lista\s*de\s*(?:abreviaturas|siglas))", re.IGNORECASE),
    "sumario": re.compile(r"(\\tableofcontents|#outline\(|\b#?sum[áa]rio\b)", re.IGNORECASE),
    "introducao": re.compile(r"(\\chapter\{.*introdu[çc][ãa]o.*\}|#chapter\[.*introdu[çc][ãa]o.*\]|#heading\(.*introdu[çc][ãa]o.*\)|#+\s*1?\s*introdu[çc][ãa]o|^=\s*1?\s*introdu[çc][ãa]o|\b1\s+introdu[çc][ãa]o\b)", re.IGNORECASE | re.MULTILINE),
    "desenvolvimento": re.compile(r"(\\chapter\{|#chapter\[|#heading|#+\s*(?:[2-9]|desenvolvimento)|^=\s*(?:[2-9]|desenvolvimento|fundamenta[çc][ãa]o|metodologia|resultados)|\b[2-9]\s+[A-ZÁÉÍÓÚ])", re.IGNORECASE | re.MULTILINE),
    "conclusao": re.compile(r"(conclus[ãa]o|considera[çc][õo]es\s*finais)", re.IGNORECASE),
    "referencias": re.compile(r"(\\bibliography|\\printbibliography|#bibliography|\b#?refer[êe]ncias\b)", re.IGNORECASE),
    "apendices": re.compile(r"(\\apendices|#apendice|\bap[êe]ndice\b)", re.IGNORECASE),
    "anexos": re.compile(r"(\\anexos|#anexo|\banexo\b)", re.IGNORECASE),
}


def _is_ignored_manuscript_path(file_path: Path, project_root: Path) -> bool:
    """Verifica se o arquivo pertence a meta-documentação ou diretórios de infraestrutura ignorados."""
    if file_path.name in IGNORED_META_DOCS:
        return True
    try:
        rel_parts = file_path.relative_to(project_root).parts
    except ValueError:
        rel_parts = file_path.parts
    return any(p.startswith(".") or p in IGNORED_PROJECT_DIRS for p in rel_parts)


def _resolve_typst_includes(entry: Path, project_root: Path, visited: set[Path]) -> list[Path]:
    """Resolve recursivamente arquivos incluídos via #include ou #import em projetos Typst."""
    resolved_entry = entry.resolve()
    if resolved_entry in visited or not entry.is_file():
        return []
    visited.add(resolved_entry)
    ordered = [entry]
    try:
        content = entry.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ordered
    for match in re.finditer(r'^\s*#(?:include|import)\s+"([^"]+\.typ)"', content, re.MULTILINE):
        target = (entry.parent / match.group(1)).resolve()
        if target.is_file() and target.is_relative_to(project_root.resolve()):
            ordered.extend(_resolve_typst_includes(target, project_root, visited))
    return ordered


def _resolve_latex_includes(entry: Path, project_root: Path, visited: set[Path]) -> list[Path]:
    """Resolve recursivamente arquivos incluídos via \\input ou \\include em projetos LaTeX."""
    resolved_entry = entry.resolve()
    if resolved_entry in visited or not entry.is_file():
        return []
    visited.add(resolved_entry)
    ordered = [entry]
    try:
        content = entry.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ordered
    for match in re.finditer(r'\\(?:input|include)\{([^}]+)\}', content):
        rel_target = match.group(1).strip()
        if not rel_target.endswith(".tex"):
            rel_target += ".tex"
        target = (entry.parent / rel_target).resolve()
        if target.is_file() and target.is_relative_to(project_root.resolve()):
            ordered.extend(_resolve_latex_includes(target, project_root, visited))
    return ordered


def collect_manuscript_files(project_path: Path) -> list[Path]:
    """
    Coleta apenas os arquivos do manuscrito acadêmico, respeitando o formato do projeto:
    - Projetos Typst (`main.typ` ou `*.typ`): segue `main.typ` + `#include`/`#import` (fallback `*.typ`) e ignora `.md`.
    - Projetos LaTeX (`main.tex` ou `*.tex`): segue `main.tex` + `\\input`/`\\include` (fallback `*.tex`) e ignora `.md`.
    - Projetos Markdown: coleta `*.md`/`*.markdown` ignorando README, AGENTS, SPEC, CHANGELOG, `docs/`, etc.
    """
    if project_path.is_file():
        return [project_path]

    main_typ = project_path / "main.typ"
    typ_files = sorted(
        f for f in project_path.rglob("*.typ")
        if f.is_file() and not _is_ignored_manuscript_path(f, project_path)
    )
    if main_typ.is_file():
        included = _resolve_typst_includes(main_typ, project_path, set())
        # Inclui eventuais .typ adicionais não alcançados apenas se main.typ não tiver includes
        return included if len(included) > 1 or not typ_files else typ_files
    if typ_files:
        return typ_files

    main_tex = project_path / "main.tex"
    tex_files = sorted(
        f for f in project_path.rglob("*.tex")
        if f.is_file() and not _is_ignored_manuscript_path(f, project_path)
    )
    if main_tex.is_file():
        included_tex = _resolve_latex_includes(main_tex, project_path, set())
        return included_tex if len(included_tex) > 1 or not tex_files else tex_files
    if tex_files:
        return tex_files

    return sorted(
        f for f in project_path.rglob("*")
        if f.is_file()
        and f.suffix.lower() in {".md", ".markdown"}
        and not _is_ignored_manuscript_path(f, project_path)
    )


def check_project_structure(project_path: str | Path, standard: str = "ABNT_14724") -> StructureCheckResult:
    """
    Verifica a presença e a conformidade dos elementos pré-textuais, textuais
    e pós-textuais de acordo com a ABNT NBR 14724:2011, NBR 6022:2018 e NBR 6024:2012.
    Suporta diretórios, arquivos-fonte (.tex, .md, .typ) e arquivos .pdf finais.
    Auto-detecta o perfil normativo de 'abnt.spec.json' quando presente no projeto.
    """
    path = Path(project_path)
    if not path.exists():
        raise FileNotFoundError(f"Caminho do projeto não encontrado: {path}")

    project_dir = path if path.is_dir() else path.parent

    # Auto-detecta padrão normativo a partir de abnt.spec.json se o usuário não forçou outro
    effective_standard = standard.upper().strip()
    spec_file = project_dir / "abnt.spec.json"
    if effective_standard == "ABNT_14724" and spec_file.is_file():
        try:
            import json
            spec_raw = json.loads(spec_file.read_text(encoding="utf-8"))
            spec_std = spec_raw.get("profile", {}).get("standard", "")
            if spec_std in {"ABNT_14724", "ABNT_6022", "ABNT_14724_ENXUTO"}:
                effective_standard = spec_std
        except Exception:
            pass

    is_article_6022 = "6022" in effective_standard
    is_compact_work = (
        not is_article_6022
        and ("ENXUTO" in effective_standard or "TRABALHO" in effective_standard)
    )
    if is_article_6022:
        active_mandatory = MANDATORY_ELEMENTS_6022
        structure_rule_id = "NBR6022-R01"
    elif is_compact_work:
        active_mandatory = MANDATORY_ELEMENTS_TRABALHO
        structure_rule_id = "NBR14724-R05"
    else:
        active_mandatory = MANDATORY_ELEMENTS
        structure_rule_id = "NBR14724-R01"

    # Coleta todo o texto do projeto
    all_content: list[str] = []
    file_count = 0

    pagination_issues: list[dict[str, Any]] = []

    if path.is_file():
        if path.suffix.lower() == ".pdf":
            from abnt_mcp.parsers.pdf_reader import extract_pdf_section, audit_pdf_pagination
            pdf_data = extract_pdf_section(path)
            all_content.append(pdf_data["text"])
            file_count = 1

            # Auditoria estrita de paginação no PDF conforme a ABNT NBR 14724 (item 5.3)
            if not is_article_6022:
                try:
                    pag_audit = audit_pdf_pagination(path)
                    if not pag_audit["is_compliant"]:
                        pagination_issues = pag_audit["issues"]
                except Exception:
                    pass
        else:
            files = [path]
            for f in files:
                try:
                    all_content.append(f.read_text(encoding="utf-8", errors="replace"))
                    file_count += 1
                except Exception:
                    pass
    else:
        files = collect_manuscript_files(path)
        for f in files:
            try:
                all_content.append(f.read_text(encoding="utf-8", errors="replace"))
                file_count += 1
            except Exception:
                continue

    combined_text = "\n\n".join(all_content)

    elements_found: set[str] = set()
    for elem_name, pattern in ELEMENT_PATTERNS.items():
        if pattern.search(combined_text):
            elements_found.add(elem_name)

    rule_violations: list[dict[str, str]] = []
    diagnostics: list[DiagnosticItem] = []

    # Checa obrigatórios
    missing_mandatory: list[str] = []
    for category, items in active_mandatory.items():
        for item in items:
            if item not in elements_found:
                missing_mandatory.append(f"{item} ({category})")
                msg = f"Elemento obrigatório ausente: '{item}' ({category})."
                rule_violations.append({
                    "rule_id": structure_rule_id,
                    "standard": NORMATIVE_RULES[structure_rule_id]["standard"],
                    "severity": NORMATIVE_RULES[structure_rule_id]["severity"],
                    "message": msg,
                })
                diagnostics.append(DiagnosticItem(
                    rule_id=structure_rule_id,
                    nature="normative",
                    severity="error",
                    confidence="high",
                    message=msg,
                    suggestion=f"Adicione a seção/elemento '{item}' conforme exigido pela {NORMATIVE_RULES[structure_rule_id]['standard']}.",
                    human_review_required=False,
                ))

    # Checa opcionais presentes
    optional_present = [elem for elem in OPTIONAL_ELEMENTS if elem in elements_found]

    # Validação de seções (NBR 6024: sem ponto no final do número da seção)
    section_warnings: list[str] = []
    invalid_dot_matches = RE_INVALID_SECTION_DOT.findall(combined_text)
    for num, title in invalid_dot_matches:
        msg = f"Seção '{num}. {title}' possui ponto após o último algarismo (NBR 6024 exige '{num} {title}')."
        section_warnings.append(msg)
        rule_violations.append({
            "rule_id": "NBR6024-R01",
            "standard": NORMATIVE_RULES["NBR6024-R01"]["standard"],
            "severity": NORMATIVE_RULES["NBR6024-R01"]["severity"],
            "message": msg,
        })
        diagnostics.append(DiagnosticItem(
            rule_id="NBR6024-R01",
            nature="normative",
            severity="warning",
            confidence="high",
            message=msg,
            suggestion=f"Substitua '{num}. {title}' por '{num} {title}'.",
            human_review_required=False,
        ))

    # Incorpora avisos de paginação NBR 14724 se houver
    has_critical_pagination_error = False
    for p_iss in pagination_issues:
        section_warnings.append(f"[Paginação NBR 14724] {p_iss['message']}")
        sev_str = str(p_iss.get("severity", "critical"))
        rule_violations.append({
            "rule_id": "NBR14724-R02",
            "standard": NORMATIVE_RULES["NBR14724-R02"]["standard"],
            "severity": sev_str,
            "message": p_iss["message"],
        })
        diagnostics.append(DiagnosticItem(
            rule_id="NBR14724-R02",
            nature="normative",
            severity="critical" if sev_str == "critical" else "warning",
            confidence="high",
            message=p_iss["message"],
            suggestion="Suprima a numeração impressa nos elementos pré-textuais e inicie a contagem na Folha de Rosto.",
            human_review_required=False,
        ))
        if sev_str == "critical":
            has_critical_pagination_error = True

    # Cálculo da pontuação
    total_mandatory = sum(len(items) for items in active_mandatory.values())
    found_mandatory = total_mandatory - len(missing_mandatory)
    base_score = int((found_mandatory / total_mandatory) * 100) if total_mandatory else 100

    # Penalidade por erros de numeração de seção e paginação
    section_penalty = min(15, len(section_warnings) * 3)
    pag_penalty = 25 if has_critical_pagination_error else 0
    final_score = max(0, base_score - section_penalty - pag_penalty)

    recommendations: list[str] = []
    if missing_mandatory:
        recommendations.append(
            f"Inclua os elementos obrigatórios ausentes: {', '.join(missing_mandatory)}."
        )
    if pagination_issues:
        recommendations.append(
            "Corrija os erros de paginação segundo a ABNT NBR 14724 (item 5.3): a contagem inicia na Folha de Rosto e nenhum elemento pré-textual pode conter número impresso."
        )
    if section_warnings:
        recommendations.append(
            "Remova os pontos ao final dos números de seções (use '1.1 Seção' em vez de '1.1. Seção')."
        )
    if not is_article_6022 and not is_compact_work and "folha de aprovacao" not in elements_found:
        recommendations.append(
            "Lembre-se de adicionar a Folha de Aprovação na versão final para a banca examinadora."
        )
    if "resumo" in elements_found and "abstract" in elements_found:
        recommendations.append(
            "Certifique-se de que o Resumo e o Abstract contenham de 150 a 500 palavras (100 a 250 para artigos) e de 3 a 5 palavras-chave."
        )

    is_valid = len(missing_mandatory) == 0 and final_score >= 80 and not has_critical_pagination_error

    if is_article_6022:
        resolved_std_label = "NBR 6022:2018"
        resolved_doc_label = "Artigo Científico Periódico (ABNT NBR 6022)"
    elif is_compact_work:
        resolved_std_label = "NBR 14724:2011 (Enxuto)"
        resolved_doc_label = "Trabalho Acadêmico Enxuto (ABNT NBR 14724)"
    else:
        resolved_std_label = "NBR 14724:2011"
        resolved_doc_label = "TCC / Dissertação / Tese ABNT"

    return StructureCheckResult(
        standard=resolved_std_label,
        is_valid=is_valid,
        compliance_score=final_score,
        document_type=resolved_doc_label,
        missing_mandatory=missing_mandatory,
        optional_elements_present=optional_present,
        elements_found=sorted(list(elements_found)),
        section_warnings=section_warnings[:10],
        rule_violations=rule_violations,
        diagnostics=diagnostics,
        recommendations=recommendations,
    )


def audit_citations_and_references(
    project_path: str | Path,
    bib_path: str | Path | None = None
) -> CitationValidationResult:
    """
    Cruza o texto do projeto com o arquivo .bib e aponta citações órfãs,
    entradas no .bib nunca citadas e citações em caixa alta violando a NBR 10520:2023.
    """
    path = Path(project_path)
    if not path.exists():
        raise FileNotFoundError(f"Caminho não encontrado: {path}")

    project_dir = path if path.is_dir() else path.parent

    # 1. Encontra o arquivo .bib
    bib_files: list[Path] = []
    if bib_path:
        bp = Path(bib_path)
        if bp.exists():
            bib_files.append(bp)
    else:
        bib_files = list(project_dir.rglob("*.bib"))

    all_bib_keys: set[str] = set()
    for bf in bib_files:
        try:
            content = bf.read_text(encoding="utf-8", errors="replace")
            keys, _ = extract_bib_keys_and_dois(content)
            all_bib_keys.update(keys)
        except Exception:
            continue

    # 2. Extrai citações do texto
    citations_by_key, uppercase_violations, redundant_parens_violations = extract_citations_from_project(project_dir)

    all_cited_keys = set(citations_by_key.keys())

    # Citações órfãs: citadas no texto mas não presentes no bib
    orphan_citations: list[dict[str, str | int]] = []
    for cited_key, occurrences in citations_by_key.items():
        if cited_key not in all_bib_keys:
            for occ in occurrences:
                orphan_citations.append({
                    "key": cited_key,
                    "file": occ["file"],
                    "line": occ["line"],
                })

    # Entradas no .bib nunca citadas
    unused_references = sorted(list(all_bib_keys - all_cited_keys))

    diagnostics: list[DiagnosticItem] = []
    for uv in uppercase_violations:
        diagnostics.append(DiagnosticItem(
            rule_id="NBR10520-R01",
            nature="normative",
            severity="error",
            confidence="high",
            message=f"Citação em CAIXA ALTA entre parênteses '{uv.get('match')}' viola a ABNT NBR 10520:2023.",
            suggestion="Converta o sobrenome dentro dos parênteses para caixa mista (ex: '(Silva, 2023)').",
            file=str(uv.get("file", "")),
            line=int(uv["line"]) if isinstance(uv.get("line"), int) else None,
            human_review_required=False,
        ))

    for oc in orphan_citations:
        diagnostics.append(DiagnosticItem(
            rule_id="NBR10520-R02",
            nature="normative",
            severity="error",
            confidence="high",
            message=f"Citação órfã '{oc.get('key')}' no texto sem entrada correspondente no arquivo .bib.",
            suggestion=f"Adicione a entrada '@...{{{oc.get('key')}, ...}}' ao arquivo .bib ou corrija a chave citada.",
            file=str(oc.get("file", "")),
            line=int(oc["line"]) if isinstance(oc.get("line"), int) else None,
            human_review_required=False,
        ))

    for ur in unused_references:
        diagnostics.append(DiagnosticItem(
            rule_id="NBR10520-R02",
            nature="normative",
            severity="warning",
            confidence="high",
            message=f"A referência '{ur}' consta no arquivo .bib mas nunca foi citada no texto.",
            suggestion="Cite a obra no corpo do texto ou remova-a do arquivo .bib antes da entrega final.",
            human_review_required=False,
        ))

    for rpv in redundant_parens_violations:
        diagnostics.append(DiagnosticItem(
            rule_id="NBR10520-R05",
            nature="normative",
            severity="warning",
            confidence="high",
            message=f"Citação Typst '{rpv.get('found')}' com parênteses redundantes gerará parênteses duplos no PDF final.",
            suggestion=f"Substitua por '{rpv.get('suggested')}' (no Typst com CSL ABNT @chave já gera parênteses).",
            file=str(rpv.get("file", "")),
            line=int(rpv["line"]) if isinstance(rpv.get("line"), int) else None,
            human_review_required=False,
        ))

    is_consistent = (
        len(orphan_citations) == 0
        and len(uppercase_violations) == 0
        and len(redundant_parens_violations) == 0
    )

    return CitationValidationResult(
        total_citations_in_text=len(all_cited_keys),
        total_references_in_bib=len(all_bib_keys),
        orphan_citations=orphan_citations,
        unused_references=unused_references,
        uppercase_violations=uppercase_violations,
        redundant_parens_violations=redundant_parens_violations,
        diagnostics=diagnostics,
        is_consistent=is_consistent,
    )


_ESTUDO_NOMINAL_DETERMINERS: set[str] = {
    "o", "um", "este", "esse", "aquele", "deste", "desse", "daquele",
    "neste", "nesse", "naquele", "do", "no", "ao", "pelo",
    "presente", "atual", "referido", "respectivo", "tal", "cada", "todo",
}

_PERSONAL_SECTION_KEYWORDS = ("dedicatoria", "agradecimentos", "epigrafe")

_PRETEXTUAL_SECTION_KEYWORDS = (
    "capa",
    "folha de rosto",
    "folha de aprovacao",
    "dedicatoria",
    "agradecimentos",
    "epigrafe",
    "lista de ilustracoes",
    "lista de figuras",
    "lista de tabelas",
    "lista de quadros",
    "lista de abreviaturas",
    "lista de simbolos",
    "sumario",
)

_TEXTUAL_SECTION_KEYWORDS = (
    "resumo",
    "abstract",
    "introducao",
    "desenvolvimento",
    "metodologia",
    "fundamentacao",
    "resultados",
    "conclusao",
    "consideracoes finais",
)

_POSSESSIVE_PRONOUNS = {"meu", "minha", "meus", "minhas", "nosso", "nossa", "nossos", "nossas"}

_NOS_PRECEDING_WORDS = {
    "os", "dos", "nos", "aos", "pelos", "seus", "estes", "esses", "aqueles",
    "destes", "desses", "entre", "extraindo", "percorrendo", "visitando",
    "conectando", "ligando", "removendo", "inserindo", "agrupando", "filtrando",
    "processando", "analisando", "lendo", "múltiplos", "vários", "diversos",
    "alguns", "todos",
}

_NOS_FOLLOWING_TECH_WORDS = {
    "filhos", "pais", "folhas", "raiz", "raízes", "internos", "terminais",
    "adjacentes", "vizinhos", "xml", "dom", "ast", "json", "html",
}


def _strip_accents_lower(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()


def _classify_section_heading(line_clean: str) -> str | None:
    """Retorna 'pretextual' para pré-textuais anteriores ao Resumo, 'textual' para Resumo/capítulos, ou None."""
    norm = _strip_accents_lower(line_clean.lstrip("/% ").strip())

    # Comentários explícitos de seção pré-textual (ex.: // DEDICATÓRIA, // FOLHA DE ROSTO)
    if line_clean.startswith(("//", "%")):
        if any(kw in norm for kw in _PRETEXTUAL_SECTION_KEYWORDS):
            return "pretextual"
        return None

    # #outline() marca Sumário pré-textual
    if re.match(r"^#outline\s*\(", line_clean):
        return "pretextual"

    # Ignora diretivas Typst (#set, #show, #figure, etc.) que não são títulos
    if re.match(r"^#(?:set|show|import|include|figure|text|align|v|block|bibliography|pagebreak|counter|let)\b", line_clean):
        return None

    is_heading = (
        line_clean.startswith(("=", "#"))
        or bool(re.match(r"\\(?:chapter|section|subsection)\*?\{", line_clean))
        or norm in _PRETEXTUAL_SECTION_KEYWORDS
        or norm in _TEXTUAL_SECTION_KEYWORDS
    )
    if not is_heading:
        return None

    if any(kw in norm for kw in _TEXTUAL_SECTION_KEYWORDS) or re.match(r"^(?:=+|\#+)\s+\d+", line_clean) or re.match(r"\\chapter\{", line_clean):
        return "textual"
    if any(kw in norm for kw in _PRETEXTUAL_SECTION_KEYWORDS):
        return "pretextual"
    return "textual"


def compute_tone_score(items: list[ToneIssue] | list[DiagnosticItem]) -> int:
    """Calcula nota de rigor científico (10–100): violações de tom (-7) e ungrounded_paragraph (-3, teto -25)."""
    ungrounded = 0
    other = 0
    for item in items:
        if isinstance(item, ToneIssue):
            is_ungrounded = item.category == "ungrounded_paragraph"
        else:
            is_ungrounded = item.rule_id == "HEURISTIC-TONE-UNGROUNDED_PARAGRAPH"
        if is_ungrounded:
            ungrounded += 1
        else:
            other += 1
    penalty = (other * 7) + min(25, ungrounded * 3)
    return max(10, 100 - penalty)


def analyze_scientific_tone(text: str, file_path: str | None = None) -> ToneAnalysisResult:
    """
    Analisa o tom acadêmico e rigor científico:
    - 1ª pessoa ("eu fiz", "nós achamos", "meu trabalho"), excluindo pré-textuais anteriores a Resumo/Introdução
    - Juízos de valor sem fundamentação ("obviamente", "claramente")
    - Coloquialismos ("a gente", "pra caramba", "coisa")
    - Parágrafos longos sem fundamentação (com cálculo de linha real)
    """
    issues: list[ToneIssue] = []
    lines = text.splitlines()
    words = text.split()
    total_words = len(words)
    in_pretextual = False
    pretextual_lines: set[int] = set()

    # 1. Checagem linha a linha por palavras e expressões
    for line_idx, line in enumerate(lines, start=1):
        line_clean = line.strip()
        if not line_clean:
            continue

        heading_kind = _classify_section_heading(line_clean)
        if heading_kind == "pretextual":
            in_pretextual = True
            pretextual_lines.add(line_idx)
            continue
        if heading_kind == "textual":
            in_pretextual = False
            continue

        if in_pretextual:
            pretextual_lines.add(line_idx)

        if line_clean.startswith(("%", "//", "#")):
            continue

        raw_tokens = line_clean.split()
        line_tokens = [
            t.strip(".,;:?!'\"()[]{}").lower()
            for t in raw_tokens
        ]

        # Pronomes e verbos em 1ª pessoa (suprimidos em pré-textuais anteriores a Resumo/Introdução)
        if not in_pretextual:
            for token_idx, token in enumerate(line_tokens):
                raw_tok = raw_tokens[token_idx]
                raw_clean = raw_tok.strip("\"'([{")

                if token in FIRST_PERSON_PRONOUNS:
                    # Titulação acadêmica 'Me.' (Mestre) não é pronome 'me'
                    if token == "me" and re.match(r"^Me\.", raw_clean):
                        continue

                    # Nomes próprios compostos capitalizados (ex.: 'Meu Dinheiro', 'Minha Conta')
                    if token in _POSSESSIVE_PRONOUNS and token_idx + 1 < len(raw_tokens):
                        next_raw_clean = raw_tokens[token_idx + 1].strip(".,;:?!'\"()[]{}")
                        if raw_clean[:1].isupper() and next_raw_clean[:1].isupper():
                            continue

                    # Substantivo 'nós' em estruturas de dados / XML / grafos
                    if token == "nós":
                        if token_idx > 0 and line_tokens[token_idx - 1] in _NOS_PRECEDING_WORDS:
                            continue
                        if token_idx + 1 < len(raw_tokens):
                            next_raw_clean = raw_tokens[token_idx + 1].strip(".,;:?!'\"()[]{}")
                            if (
                                line_tokens[token_idx + 1] in _NOS_FOLLOWING_TECH_WORDS
                                or (len(next_raw_clean) >= 2 and next_raw_clean.isupper())
                            ):
                                continue

                    # Disambiguação de 'nos': contração 'em + os' antes de substantivos/adjetivos plurais
                    if token == "nos" and token_idx + 1 < len(line_tokens):
                        next_token = line_tokens[token_idx + 1]
                        if next_token.endswith("s") or next_token in {"mais", "menos", "quais", "seus", "suas", "outros", "outras", "dados", "casos", "setores"}:
                            continue

                    issues.append(ToneIssue(
                        category="first_person",
                        term=token,
                        context=line_clean[:120],
                        line_number=line_idx,
                        suggestion=f"Substitua o pronome '{token}' por construção impessoal (ex: 'observou-se', 'constata-se')."
                    ))

                # Verbos em 1ª pessoa
                if token in FIRST_PERSON_VERBS:
                    # Disambiguação de 'estudo': substantivo quando precedido por determinante/preposição
                    if token == "estudo" and token_idx > 0 and line_tokens[token_idx - 1] in _ESTUDO_NOMINAL_DETERMINERS:
                        continue
                    issues.append(ToneIssue(
                        category="first_person",
                        term=token,
                        context=line_clean[:120],
                        line_number=line_idx,
                        suggestion=f"Substitua a conjugação em 1ª pessoa '{token}' pela voz passiva sintética (ex: 'analisou-se', 'propôs-se')."
                    ))

        # Juízos de valor
        lower_line = line_clean.lower()
        for phrase, suggestion in VALUE_JUDGMENTS:
            if re.search(rf"\b{re.escape(phrase)}\b", lower_line):
                issues.append(ToneIssue(
                    category="value_judgment",
                    term=phrase,
                    context=line_clean[:120],
                    line_number=line_idx,
                    suggestion=suggestion
                ))

        # Coloquialismos
        for phrase, suggestion in COLLOQUIALISMS:
            if re.search(rf"\b{re.escape(phrase)}\b", lower_line):
                issues.append(ToneIssue(
                    category="colloquialism",
                    term=phrase,
                    context=line_clean[:120],
                    line_number=line_idx,
                    suggestion=suggestion
                ))

    # 2. Checagem de parágrafos sem fundamentação (preservando número de linha real)
    paragraphs_with_lines: list[tuple[int, str]] = []
    current_buf: list[str] = []
    current_start_line: int | None = None
    for line_idx, line in enumerate(lines, start=1):
        if line.strip() and line_idx not in pretextual_lines:
            if current_start_line is None:
                current_start_line = line_idx
            current_buf.append(line)
        elif current_buf:
            paragraphs_with_lines.append((current_start_line or line_idx, "\n".join(current_buf)))
            current_buf = []
            current_start_line = None
    if current_buf:
        paragraphs_with_lines.append((current_start_line or 1, "\n".join(current_buf)))

    for p_idx, (p_line, p) in enumerate(paragraphs_with_lines, start=1):
        clean_p = p.strip()
        p_words = clean_p.split()
        # Se tem mais de 60 palavras e nenhuma citação, evidência interna ou abertura de capítulo
        if len(p_words) > 60:
            has_grounding = bool(
                re.search(r"(\\cite|@[\w-]+|\(\w+,\s*\d{4}\))", clean_p)
                or re.search(r"\b(19\d\d|20\d\d)\b", clean_p)
                or re.search(r"\b(?:Figura|Quadro|Tabela|Equa[çc][ãa]o|Se[çc][ãa]o|Cap[íi]tulo|Ap[êe]ndice|Anexo)\s+(?:\d+|[A-Z])\b", clean_p, re.IGNORECASE)
                or re.search(r"\b\d+(?:[.,]\d+)?\s*(?:%|ms|s|kb|mb|gb|hz|testes?|casos?|requisi[çc][õo]es|linhas?|arquivos?)\b", clean_p, re.IGNORECASE)
                or re.search(r"R\$\s*\d", clean_p)
                or re.search(r"^(?:neste|este)\s+cap[íi]tulo\b|^(?:a\s+presente\s+(?:se[çc][ãa]o|monografia|disserta[çc][ãa]o|tese)|este\s+cap[íi]tulo)\s+(?:apresenta|detalha|descreve|aborda|est[áa]\s+organizad[ao])", clean_p, re.IGNORECASE)
            )
            if not has_grounding:
                issues.append(ToneIssue(
                    category="ungrounded_paragraph",
                    term=f"Parágrafo {p_idx} sem fundamentação",
                    context=clean_p[:140] + "...",
                    line_number=p_line,
                    suggestion="Parágrafo extenso contendo alegações sem citação bibliográfica ou comprovação empírica direta."
                ))

    # Cálculo da nota de rigor
    score = compute_tone_score(issues)
    is_acceptable = score >= 75 and sum(1 for i in issues if i.category != "ungrounded_paragraph") <= 3

    suggested_rewrites = [
        {
            "original": "Nós analisamos os resultados obtidos e claramente percebemos um avanço.",
            "reescrita_abnt": "Analisaram-se os resultados obtidos, constatando-se avanços estatisticamente relevantes conforme os dados observados."
        },
        {
            "original": "Eu fiz uma pesquisa e achei a coisa muito boa pra caramba.",
            "reescrita_abnt": "Realizou-se uma investigação bibliográfica que evidenciou a eficácia do método proposto."
        }
    ]

    summary = (
        f"Texto analisado com {total_words} palavras. Foram encontrados {len(issues)} pontos de atenção. "
        f"Nota de Rigor Científico: {score}/100. "
        + ("O texto necessita de ajustes de impessoalidade e objetividade." if not is_acceptable else "Texto com ótimo rigor científico.")
    )

    tone_diagnostics: list[DiagnosticItem] = [
        DiagnosticItem(
            rule_id=f"HEURISTIC-TONE-{iss.category.upper()}",
            nature="heuristic",
            severity="warning",
            confidence="medium",
            message=f"[{iss.category}] Termo ou trecho detectado: '{iss.term}'.",
            suggestion=iss.suggestion,
            file=file_path,
            line=iss.line_number,
            human_review_required=True,
        )
        for iss in issues
    ]

    return ToneAnalysisResult(
        score=score,
        is_acceptable=is_acceptable,
        total_words=total_words,
        issues_count=len(issues),
        issues=issues,
        diagnostics=tone_diagnostics,
        summary=summary,
        suggested_rewrites=suggested_rewrites,
    )


def _extract_balanced_bracket(text: str, open_idx: int) -> str:
    """Extrai conteúdo dentro de `[...]` balanceado em Typst."""
    depth = 0
    in_str = False
    escape = False
    for pos in range(open_idx, len(text)):
        ch = text[pos]
        if escape:
            escape = False
        elif ch == "\\" and in_str:
            escape = True
        elif ch == '"':
            in_str = not in_str
        elif not in_str:
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    return text[open_idx + 1 : pos]
    return text[open_idx + 1 :]


def _extract_typst_figures(content: str) -> list[dict[str, Any]]:
    """
    Extrai blocos `#figure(...)` balanceados de arquivos Typst, identificando:
    - categoria ('figura', 'tabela', 'quadro') via kind/supplement/table()/image()
    - legenda (`caption: [...]` ou `"..."`)
    - rótulo opcional (`<fig-...>`) logo após o fechamento do bloco
    - intervalo de linhas (`start_line`, `end_line`) e presença de `Fonte:` no bloco ou linhas adjacentes.
    """
    results: list[dict[str, Any]] = []
    lines = content.splitlines()
    n = len(content)
    idx = 0

    while idx < n:
        # Ignora comentários de linha Typst (// ...)
        if content[idx:idx + 2] == "//":
            nl = content.find("\n", idx)
            idx = n if nl == -1 else nl + 1
            continue

        if content.startswith("#figure(", idx):
            start_pos = idx
            open_paren = idx + len("#figure")
            depth = 0
            bracket_depth = 0
            in_str = False
            escape = False
            pos = open_paren

            while pos < n:
                ch = content[pos]
                if escape:
                    escape = False
                elif ch == "\\" and in_str:
                    escape = True
                elif ch == '"':
                    in_str = not in_str
                elif not in_str:
                    if ch == "[":
                        bracket_depth += 1
                    elif ch == "]" and bracket_depth > 0:
                        bracket_depth -= 1
                    elif bracket_depth == 0:
                        if ch == "(":
                            depth += 1
                        elif ch == ")":
                            depth -= 1
                            if depth == 0:
                                break
                pos += 1

            end_pos = min(pos, n - 1)
            block_body = content[open_paren + 1 : end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            # Verifica rótulo opcional `<label>` logo após `)`
            label_match = re.match(r"\s*<([a-zA-Z0-9_:-]+)>", content[end_pos + 1 :])
            label = label_match.group(1) if label_match else None

            # Classificação da categoria (ABNT / IBGE)
            kind_match = re.search(r'kind\s*:\s*"([^"]+)"', block_body, re.IGNORECASE)
            supp_match = re.search(r'supplement\s*:\s*(?:\[([^\]]*)\]|"([^"]*)")', block_body, re.IGNORECASE)
            kind_str = (kind_match.group(1) if kind_match else "").strip().lower()
            supp_str = ((supp_match.group(1) or supp_match.group(2)) if supp_match else "").strip().lower()

            if kind_str == "quadro" or "quadro" in supp_str:
                category = "quadro"
            elif kind_str in {"table", "tabela"} or "tabela" in supp_str or re.search(r"\btable\s*\(", block_body):
                category = "tabela"
            else:
                category = "figura"

            cap_key_match = re.search(r'caption\s*:\s*(\[|")', block_body)
            if cap_key_match:
                delim = cap_key_match.group(1)
                if delim == "[":
                    caption_title = _extract_balanced_bracket(block_body, cap_key_match.start(1)).strip()
                else:
                    str_m = re.match(r'"((?:[^"\\]|\\.)*)"', block_body[cap_key_match.start(1):])
                    caption_title = (str_m.group(1) if str_m else "").strip()
            else:
                caption_title = "Sem legenda"
            caption_title = re.sub(r"\s+", " ", caption_title)

            # Verifica presença de 'Fonte:' dentro do bloco ou até 6 linhas após o fechamento
            after_lines = "\n".join(lines[end_line : min(len(lines), end_line + 6)])
            has_source = bool(
                re.search(r"\bfonte\s*:", block_body, re.IGNORECASE)
                or re.search(r"\bfonte\s*:", after_lines, re.IGNORECASE)
            )

            results.append({
                "category": category,
                "caption": caption_title,
                "label": label,
                "start_line": start_line,
                "end_line": end_line,
                "start_pos": start_pos,
                "has_source": has_source,
            })
            idx = end_pos + 1
            continue

        idx += 1

    return results


def audit_project_illustrations_and_tables(project_path: str | Path) -> IllustrationAuditResult:
    """
    Audita figuras, tabelas e quadros do projeto conforme a ABNT NBR 14724 (item 5.8)
    e as Normas de Apresentação Tabular do IBGE (1993):
    1. Verifica chamada prévia obrigatória no texto antes da ilustração/tabela ('Figura X', 'Tabela X', 'Quadro X' ou '@label' no Typst);
    2. Verifica presença obrigatória de 'Fonte:' (ou '\\fonte{...}') na parte inferior;
    3. Verifica existência física dos arquivos de imagem referenciados em Markdown, LaTeX e Typst;
    4. Verifica sequência numérica (sem saltos ou duplicidades por categoria);
    5. Detecta possível confusão conceitual entre Tabela (quantitativo/bordas laterais abertas) e Quadro (qualitativo/fechado).
    """
    path = Path(project_path)
    if not path.exists():
        raise FileNotFoundError(f"Caminho do projeto não encontrado: {path}")

    project_dir = path if path.is_dir() else path.parent
    files = collect_manuscript_files(path)

    unreferenced_items: list[dict[str, Any]] = []
    missing_sources: list[dict[str, Any]] = []
    broken_image_paths: list[dict[str, Any]] = []
    numbering_issues: list[dict[str, Any]] = []
    quadro_vs_tabela_warnings: list[dict[str, Any]] = []
    diagnostics: list[DiagnosticItem] = []

    counts = {"figura": 0, "tabela": 0, "quadro": 0}
    seen_numbers: dict[str, list[tuple[int, str, int]]] = {"figura": [], "tabela": [], "quadro": []}

    decl_pattern = re.compile(
        r"(?:^\s*(?:\*\*|\*|#figure\(|\\caption\{)?\s*(Figura|Tabela|Quadro)\s+(\d+)\s*[-–—:]\s*([^\n*\]\}]+))",
        re.IGNORECASE,
    )
    img_patterns = [
        re.compile(r"!\[[^\]]*\]\(([^)]+)\)"),
        re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}"),
        re.compile(r'#?image\("([^"]+)"'),
    ]

    accumulated_preceding_text = ""

    for f in files:
        try:
            content = f.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue

        rel_file = str(f.relative_to(project_dir)) if f.is_relative_to(project_dir) else f.name
        lines = content.splitlines()
        is_typst = f.suffix.lower() == ".typ"

        # 1. Verifica caminhos de imagens quebrados
        for line_idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith("%") or stripped.startswith("//"):
                continue
            for pat in img_patterns:
                for m_img in pat.finditer(line):
                    raw_img_path = m_img.group(1).strip()
                    if raw_img_path.startswith(("http://", "https://", "data:")):
                        continue
                    candidate_1 = project_dir / raw_img_path
                    candidate_2 = f.parent / raw_img_path
                    if not (candidate_1.is_file() or candidate_2.is_file()):
                        item_err = {
                            "image_path": raw_img_path,
                            "file": rel_file,
                            "line": line_idx,
                        }
                        broken_image_paths.append(item_err)
                        diagnostics.append(DiagnosticItem(
                            rule_id="NBR14724-R03",
                            nature="normative",
                            severity="error",
                            confidence="high",
                            message=f"Arquivo de imagem '{raw_img_path}' não encontrado no projeto.",
                            suggestion=f"Verifique o caminho da imagem '{raw_img_path}' ou adicione o arquivo em 'figuras/'.",
                            file=rel_file,
                            line=line_idx,
                            human_review_required=False,
                        ))

        # 2. Para arquivos Typst, extrai blocos `#figure(...)` nativos
        typst_covered_lines: set[int] = set()
        if is_typst:
            typst_figs = _extract_typst_figures(content)
            for tf in typst_figs:
                kind_raw = tf["category"]
                caption_title = tf["caption"]
                line_no = tf["start_line"]
                for ln_no in range(tf["start_line"], tf["end_line"] + 1):
                    typst_covered_lines.add(ln_no)

                counts[kind_raw] += 1
                num_val = counts[kind_raw]
                seen_numbers[kind_raw].append((num_val, rel_file, line_no))

                preceding_text = accumulated_preceding_text + "\n" + content[: tf["start_pos"]]
                label = tf["label"]
                call_parts = [rf"\b{kind_raw}\s+{num_val}\b"]
                if label:
                    call_parts.append(rf"@{re.escape(label)}\b")
                call_regex = re.compile("|".join(call_parts), re.IGNORECASE)

                if not call_regex.search(preceding_text):
                    unref_info = {
                        "type": kind_raw,
                        "number": num_val,
                        "title": caption_title,
                        "file": rel_file,
                        "line": line_no,
                    }
                    unreferenced_items.append(unref_info)
                    label_hint = f" ou '@{label}'" if label else ""
                    diagnostics.append(DiagnosticItem(
                        rule_id="NBR14724-R03",
                        nature="normative",
                        severity="warning",
                        confidence="high",
                        message=(
                            f"{kind_raw.capitalize()} {num_val} ('{caption_title}') não possui chamada textual prévia "
                            f"no parágrafo anterior (ex: 'conforme a {kind_raw.capitalize()} {num_val}'{label_hint})."
                        ),
                        suggestion=f"Insira uma chamada no texto antes da {kind_raw.capitalize()} {num_val}.",
                        file=rel_file,
                        line=line_no,
                        human_review_required=False,
                    ))

                if not tf["has_source"]:
                    miss_info = {
                        "type": kind_raw,
                        "number": num_val,
                        "title": caption_title,
                        "file": rel_file,
                        "line": line_no,
                    }
                    missing_sources.append(miss_info)
                    diagnostics.append(DiagnosticItem(
                        rule_id="NBR14724-R03",
                        nature="normative",
                        severity="error",
                        confidence="high",
                        message=(
                            f"{kind_raw.capitalize()} {num_val} ('{caption_title}') não apresenta indicação obrigatória "
                            "de 'Fonte:' na parte inferior (mesmo quando elaborada pelo próprio autor)."
                        ),
                        suggestion="Adicione 'Fonte: Elaborado pelo autor (ANO).' na parte inferior.",
                        file=rel_file,
                        line=line_no,
                        human_review_required=False,
                    ))

        # 3. Verifica declarações explícitas (Markdown / LaTeX / fallback)
        for idx, line in enumerate(lines):
            if (idx + 1) in typst_covered_lines:
                continue
            m_decl = decl_pattern.search(line)
            if not m_decl:
                continue

            kind_raw = m_decl.group(1).lower()
            num_val = int(m_decl.group(2))
            caption_title = m_decl.group(3).strip()
            line_no = idx + 1

            counts[kind_raw] += 1
            seen_numbers[kind_raw].append((num_val, rel_file, line_no))

            # 2a. Verifica chamada prévia no texto antes da linha atual
            preceding_text = "\n".join(lines[:idx])
            call_regex = re.compile(
                rf"\b{kind_raw}\s+{num_val}\b|\\ref\{{|@(?:fig|tab|quadro)",
                re.IGNORECASE,
            )
            if not call_regex.search(preceding_text):
                unref_info = {
                    "type": kind_raw,
                    "number": num_val,
                    "title": caption_title,
                    "file": rel_file,
                    "line": line_no,
                }
                unreferenced_items.append(unref_info)
                diagnostics.append(DiagnosticItem(
                    rule_id="NBR14724-R03",
                    nature="normative",
                    severity="warning",
                    confidence="high",
                    message=(
                        f"{kind_raw.capitalize()} {num_val} ('{caption_title}') não possui chamada textual prévia "
                        f"no parágrafo anterior (ex: 'conforme a {kind_raw.capitalize()} {num_val}')."
                    ),
                    suggestion=f"Insira uma chamada no texto antes da {kind_raw.capitalize()} {num_val}.",
                    file=rel_file,
                    line=line_no,
                    human_review_required=False,
                ))

            # Determina o limite do bloco atual (até a próxima Figura/Tabela/Quadro ou até 15 linhas)
            block_end_idx = min(len(lines), idx + 16)
            for next_i in range(idx + 1, block_end_idx):
                if decl_pattern.search(lines[next_i]):
                    block_end_idx = next_i
                    break

            # 2b. Verifica presença de 'Fonte:' dentro do bloco do item atual
            window_lines = lines[idx:block_end_idx]
            window_text = "\n".join(window_lines)
            has_source = bool(re.search(r"(?:\bfonte\s*:|\\fonte\{|\\legend\{)", window_text, re.IGNORECASE))
            if not has_source:
                miss_info = {
                    "type": kind_raw,
                    "number": num_val,
                    "title": caption_title,
                    "file": rel_file,
                    "line": line_no,
                }
                missing_sources.append(miss_info)
                diagnostics.append(DiagnosticItem(
                    rule_id="NBR14724-R03",
                    nature="normative",
                    severity="error",
                    confidence="high",
                    message=(
                        f"{kind_raw.capitalize()} {num_val} ('{caption_title}') não apresenta indicação obrigatória "
                        "de 'Fonte:' na parte inferior (mesmo quando elaborada pelo próprio autor)."
                    ),
                    suggestion="Adicione 'Fonte: Elaborado pelo autor (ANO).' na parte inferior.",
                    file=rel_file,
                    line=line_no,
                    human_review_required=False,
                ))

            # 2c. Verifica distinção conceitual Tabela vs Quadro (IBGE 1993)
            if kind_raw == "tabela":
                # Se usa bordas verticais fechadas no LaTeX (\begin{tabular}{|...|}) ou se as linhas da tabela não têm nenhum dígito
                body_window = "\n".join(lines[idx + 1 : block_end_idx])
                has_closed_latex_borders = bool(re.search(r"\\begin\{tabular\}\{\|.*\|\}", body_window))
                # Linhas de células markdown/latex
                cell_lines = [
                    ln for ln in lines[idx + 1 : block_end_idx]
                    if ("|" in ln or "&" in ln) and not re.match(r"^\s*\|?[\s\-:|]+\|?\s*$", ln)
                ]
                cells_joined = " ".join(cell_lines)
                has_only_text_in_cells = len(cell_lines) >= 2 and not bool(re.search(r"\d", cells_joined))

                if has_closed_latex_borders or has_only_text_in_cells:
                    reason = (
                        "bordas laterais fechadas em LaTeX ('{|...|}')"
                        if has_closed_latex_borders
                        else "conteúdo exclusivamente textual/qualitativo sem dados numéricos"
                    )
                    warn_item = {
                        "type": "tabela",
                        "number": num_val,
                        "title": caption_title,
                        "reason": reason,
                        "file": rel_file,
                        "line": line_no,
                    }
                    quadro_vs_tabela_warnings.append(warn_item)
                    diagnostics.append(DiagnosticItem(
                        rule_id="IBGE1993-R01",
                        nature="normative",
                        severity="warning",
                        confidence="medium",
                        message=(
                            f"Tabela {num_val} ('{caption_title}') apresenta {reason}. "
                            "Pelas Normas Tabulares do IBGE (1993), dados qualitativos/textuais com bordas fechadas constituem um 'Quadro'."
                        ),
                        suggestion=f"Avalie reclassificar 'Tabela {num_val}' para 'Quadro {num_val}' ou remover bordas verticais laterais.",
                        file=rel_file,
                        line=line_no,
                        human_review_required=True,
                    ))

        accumulated_preceding_text += "\n" + content

    # 3. Verifica sequência numérica por categoria
    for kind_raw, items_list in seen_numbers.items():
        expected = 1
        for num_val, rel_file, line_no in items_list:
            if num_val != expected:
                num_err = {
                    "type": kind_raw,
                    "found_number": num_val,
                    "expected_number": expected,
                    "file": rel_file,
                    "line": line_no,
                }
                numbering_issues.append(num_err)
                diagnostics.append(DiagnosticItem(
                    rule_id="NBR14724-R03",
                    nature="normative",
                    severity="warning",
                    confidence="high",
                    message=(
                        f"Quebra de sequência numérica em {kind_raw.capitalize()}: encontrado número {num_val}, "
                        f"mas esperava-se {expected}."
                    ),
                    suggestion=f"Renumere sequencialmente para '{kind_raw.capitalize()} {expected}'.",
                    file=rel_file,
                    line=line_no,
                    human_review_required=False,
                ))
            expected = num_val + 1

    is_valid = (
        len(unreferenced_items) == 0
        and len(missing_sources) == 0
        and len(broken_image_paths) == 0
        and len(numbering_issues) == 0
    )

    return IllustrationAuditResult(
        is_valid=is_valid,
        total_figures=counts["figura"],
        total_tables=counts["tabela"],
        total_quadros=counts["quadro"],
        unreferenced_items=unreferenced_items,
        missing_sources=missing_sources,
        broken_image_paths=broken_image_paths,
        numbering_issues=numbering_issues,
        quadro_vs_tabela_warnings=quadro_vs_tabela_warnings,
        diagnostics=diagnostics,
    )
