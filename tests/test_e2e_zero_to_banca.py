"""Testes de integração E2E cobrindo os 5 bugs identificados no fluxo do zero (Scaffold -> DOI -> Compilação -> Auditoria -> Banca)."""

from __future__ import annotations
from pathlib import Path
from unittest.mock import MagicMock, patch

from abnt_mcp.pillars.compiler import parse_typst_error
from abnt_mcp.server import (
    scaffold_academic_project,
    validate_citations,
    fetch_bibtex_by_doi,
    compile_tcc,
    generate_academic_resumo,
    simulate_banca,
    format_table,
)


def test_e2e_scaffold_citations_hidden_parent_and_course_display(tmp_path: Path) -> None:
    """Scaffold Typst com course em subpasta oculta não cria 01-introducao órfão e validate_citations encontra citações."""
    proj_dir = tmp_path / ".hidden_workspace" / "meu-tcc"
    sc = scaffold_academic_project(
        project_path=str(proj_dir),
        title="Arquitetura de Auditoria ABNT",
        author="Pedro Novais",
        document_type="tcc",
        format="typst",
        institution="Universidade Federal",
        course="Ciência da Computação",
    )
    assert sc["success"] is True
    assert not (proj_dir / "capitulos" / "01-introducao.typ").exists()

    main_typ_text = (proj_dir / "main.typ").read_text(encoding="utf-8")
    assert "CIÊNCIA DA COMPUTAÇÃO" in main_typ_text
    assert "Curso de Ciência da Computação" in main_typ_text

    cit = validate_citations(str(proj_dir))
    assert cit["total_citations_in_text"] >= 1
    assert cit["is_consistent"] is True


def test_e2e_fetch_bibtex_sanitizes_bare_month_and_numeric_key_and_compiles_typst(tmp_path: Path) -> None:
    """fetch_bibtex_by_doi sanitiza month=July e chave numérica @book{2026, permitindo compile_tcc sem erro BibLaTeX."""
    scaffold_academic_project(
        project_path=str(tmp_path),
        title="Teste BibLaTeX Typst",
        author="Pedro Novais",
        document_type="tcc",
        format="typst",
    )
    bib_path = tmp_path / "referencias.bib"

    raw_crossref_bib = (
        "@book{2026,\n"
        "  title={Education at a Glance 2026},\n"
        "  publisher={OECD Publishing},\n"
        "  year={2026},\n"
        "  month=July,\n"
        "  doi={10.1787/2858fdf4-en}\n"
        "}\n"
    )
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.content = raw_crossref_bib.encode("utf-8")

    with patch("abnt_mcp.pillars.advisory.requests.get", return_value=mock_resp):
        res = fetch_bibtex_by_doi(doi="10.1787/2858fdf4-en", bib_file=str(bib_path))

    assert res["success"] is True
    bib_final = bib_path.read_text(encoding="utf-8")
    assert "month=July" not in bib_final
    assert "@book{2026," not in bib_final
    assert "@book{oecd2026," in bib_final

    # Cita a nova chave no main.typ e compila com Typst nativo
    main_typ = tmp_path / "main.typ"
    main_typ.write_text(
        main_typ.read_text(encoding="utf-8").replace("@silva2023", "@silva2023 @oecd2026", 1),
        encoding="utf-8",
    )
    comp = compile_tcc(str(tmp_path), engine="typst")
    assert comp["success"] is True, comp


def test_parse_typst_error_prioritizes_biblatex_error_over_font_warning() -> None:
    """parse_typst_error prioriza 'error: failed to parse BibLaTeX' em vez de 'warning: unknown font family'."""
    combined_stderr = (
        "warning: unknown font family: Times New Roman\n"
        "  ┌─ main.typ:10:12\n"
        "error: failed to parse BibLaTeX (unknown abbreviation \"July\")\n"
        "  ┌─ main.typ:120:1\n"
    )
    parsed = parse_typst_error(Exception(combined_stderr), raw_output=combined_stderr)
    suggestions_joined = " ".join(parsed["suggestions"]).lower()
    assert "biblatex" in suggestions_joined or "clean_bibtex_file" in suggestions_joined
    assert "fonte" not in suggestions_joined


def test_generate_academic_resumo_no_duplicate_connectives_or_mid_sentence_caps() -> None:
    """generate_academic_resumo evita duplicar 'Este trabalho...' e converte inicial após 'que ' (preservando siglas)."""
    res = generate_academic_resumo(
        context="A automação documental reduz retrabalho acadêmico",
        objective="Este trabalho propõe um validador normativo para Typst",
        methodology="Adotou-se pesquisa aplicada com prototipagem iterativa",
        results="A solução foi validada em 92 cenários automatizados",
        conclusion="A plataforma demonstrou conformidade com a ABNT",
        keywords=["ABNT", "Typst", "Automação"],
        language="pt",
    )
    txt = res["formatted_text"]
    assert "Este trabalho tem como objetivo Este trabalho" not in txt
    assert "utilizou-se como metodologia Adotou-se" not in txt
    assert "demonstram que a solução foi validada" in txt
    assert "Conclui-se que a plataforma demonstrou" in txt

    # Siglas no início do trecho devem permanecer em maiúsculas
    res_acronym = generate_academic_resumo(
        context="Contexto inicial",
        objective="Avaliar desempenho",
        methodology="Análise empírica",
        results="API reduziu latência em 40%",
        conclusion="ABNT pode ser automatizada",
        keywords=["API", "ABNT", "Desempenho"],
        language="pt",
    )
    assert "demonstram que API reduziu" in res_acronym["formatted_text"]
    assert "Conclui-se que ABNT pode ser" in res_acronym["formatted_text"]


def test_simulate_banca_does_not_award_distinction_to_skeleton_draft(tmp_path: Path) -> None:
    """simulate_banca em esqueleto recém-criado com poucas referências não retorna APROVADO COM DISTINÇÃO."""
    scaffold_academic_project(
        project_path=str(tmp_path),
        title="Rascunho Inicial de TCC",
        author="Pedro Novais",
        document_type="tcc",
        format="typst",
    )
    banca = simulate_banca(str(tmp_path))
    assert banca["veredito"] != "APROVADO COM DISTINÇÃO"
    assert banca["pontuacao_por_eixo"]["Fundamentação Teórica e Literatura"] < 70


def test_format_table_quadro_masculine_agreement() -> None:
    """format_table com category='quadro' usa concordância masculina 'no Quadro 1'."""
    q = format_table(
        title="Comparativo conceitual",
        headers=["Critério", "Descrição"],
        rows=[["Borda", "Fechada"]],
        category="quadro",
        table_number=1,
    )
    assert "no Quadro 1" in q["text_call_example"]
    assert "na Quadro 1" not in q["text_call_example"]
