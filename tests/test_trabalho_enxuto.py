"""Testes do perfil de Trabalho Acadêmico Enxuto (`document_type='trabalho'`, `ABNT_14724_ENXUTO`)."""

from __future__ import annotations
import json
from pathlib import Path
import pytest
from pydantic import ValidationError

from abnt_mcp.models import NormativeProfile, ResearchSpec
from abnt_mcp.parsers.pdf_reader import audit_pdf_pagination
from abnt_mcp.server import (
    audit_research_spec,
    check_structure,
    compile_tcc,
    init_research_spec,
    scaffold_academic_project,
)


def test_scaffold_trabalho_enxuto_typst_and_compile(tmp_path: Path) -> None:
    """Garante criação, validação estrutural, auditoria SDD, compilação PDF e paginação de trabalho enxuto."""
    proj_dir = tmp_path / "trabalho_disciplina"

    res = scaffold_academic_project(
        project_path=str(proj_dir),
        title="Arquitetura de Microsserviços na Prática",
        author="Deborah de Oliveira Goulart",
        document_type="trabalho",
        format="typst",
        institution="Universidade Veiga de Almeida",
        course="Sistemas Distribuídos",
        advisor="Prof. Dr. Carlos Silva",
        city="Rio de Janeiro - RJ",
    )

    assert res["success"] is True
    main_typ = (proj_dir / "main.typ").read_text(encoding="utf-8")
    spec_data = json.loads((proj_dir / "abnt.spec.json").read_text(encoding="utf-8"))

    # Perfil enxuto gravado corretamente na spec sem exigir objetivos específicos
    assert spec_data["profile"]["document_type"] == "trabalho"
    assert spec_data["profile"]["standard"] == "ABNT_14724_ENXUTO"
    assert spec_data["specific_objectives"] == []

    # Estrutura mínima presente e elementos de monografia ausentes
    assert "UNIVERSIDADE VEIGA DE ALMEIDA" in main_typ
    assert "*SUMÁRIO*" in main_typ
    assert "= INTRODUÇÃO" in main_typ
    assert "= DESENVOLVIMENTO" in main_typ
    assert "= CONCLUSÃO" in main_typ
    assert '#bibliography("referencias.bib"' in main_typ

    assert "*RESUMO*" not in main_typ
    assert "*ABSTRACT*" not in main_typ
    assert "FOLHA DE APROVAÇÃO" not in main_typ
    assert "OBJ-01" not in main_typ

    # check_structure deve auto-detectar ABNT_14724_ENXUTO e aprovar sem Resumo/Abstract
    struct = check_structure(str(proj_dir))
    assert struct["is_valid"] is True
    assert struct["standard"] == "NBR 14724:2011 (Enxuto)"
    assert struct["missing_mandatory"] == []
    assert not any("Folha de Aprovação" in r for r in struct["recommendations"])

    # audit_research_spec também deve aprovar trabalho enxuto sem objetivos específicos
    audit = audit_research_spec(str(proj_dir))
    assert audit["standard_applied"] == "NBR 14724:2011 (Enxuto)"
    assert audit["objectives_fulfillment_rate"] == 100
    assert audit["is_compliant"] is True

    # Compilação Typst e auditoria de paginação física (NBR14724-R02)
    comp = compile_tcc(str(proj_dir), engine="typst")
    assert comp["success"] is True
    pag_res = audit_pdf_pagination(comp["pdf_generated"])
    assert pag_res["is_compliant"] is True


def test_scaffold_trabalho_enxuto_latex_and_markdown(tmp_path: Path) -> None:
    """Verifica geração enxuta também nos formatos LaTeX e Markdown."""
    latex_dir = tmp_path / "trabalho_tex"
    md_dir = tmp_path / "trabalho_md"

    res_tex = scaffold_academic_project(
        project_path=str(latex_dir),
        title="Relatório Técnico de Banco de Dados",
        author="Deborah de Oliveira Goulart",
        document_type="trabalho",
        format="latex",
    )
    assert res_tex["success"] is True
    main_tex = (latex_dir / "main.tex").read_text(encoding="utf-8")
    assert r"\imprimircapa" in main_tex
    assert r"\imprimirfolhaderosto*" in main_tex
    assert r"\tableofcontents*" in main_tex
    assert r"\chapter{Desenvolvimento}" in main_tex
    assert r"\begin{resumo}" not in main_tex

    res_md = scaffold_academic_project(
        project_path=str(md_dir),
        title="Documentação de Projeto Integrador",
        author="Deborah de Oliveira Goulart",
        document_type="trabalho",
        format="markdown",
    )
    assert res_md["success"] is True
    main_md = (md_dir / "main.md").read_text(encoding="utf-8")
    assert "# Sumário {.unnumbered}" in main_md
    assert "# 2 Desenvolvimento" in main_md
    assert "# Resumo" not in main_md
    assert "# Abstract" not in main_md


def test_check_structure_trabalho_enxuto_reports_nbr14724_r05(tmp_path: Path) -> None:
    """Quando faltam elementos essenciais do perfil enxuto, deve reportar NBR14724-R05."""
    doc = tmp_path / "main.typ"
    doc.write_text(
        """#set document(title: "Trabalho Incompleto")
= INTRODUÇÃO
Texto inicial.
""",
        encoding="utf-8",
    )

    res = check_structure(str(tmp_path), standard="ABNT_14724_ENXUTO")
    assert res["is_valid"] is False
    assert any(v["rule_id"] == "NBR14724-R05" for v in res["rule_violations"])
    assert not any("resumo" in m.lower() or "abstract" in m.lower() for m in res["missing_mandatory"])


def test_init_research_spec_trabalho_allows_empty_objectives(tmp_path: Path) -> None:
    """init_research_spec aceita trabalho sem matriz de objetivos, mas exige para TCC."""
    res = init_research_spec(
        project_path=str(tmp_path),
        title="Trabalho Simples de Redes",
        document_type="trabalho",
    )
    assert res["success"] is True
    assert res["spec"]["profile"]["standard"] == "ABNT_14724_ENXUTO"
    assert res["spec"]["specific_objectives"] == []

    with pytest.raises(ValidationError):
        ResearchSpec(
            title="TCC Sem Objetivos",
            profile=NormativeProfile(document_type="tcc"),
            specific_objectives=[],
        )
