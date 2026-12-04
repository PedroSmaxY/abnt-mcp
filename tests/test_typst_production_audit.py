"""Testes de regressão baseados em auditoria real em produção de TCC em Typst.

Cobre os 4 cenários críticos:
1. Parser de `#figure(...)` em Typst (`image`, `table`, `kind: "quadro"`, `supplement`, `Fonte:`, `@label` e `Figura N`).
2. Filtragem de arquivos do manuscrito (`main.typ` + `#include` ignorando `README.md`, `AGENTS.md`, `docs/`) e `NBR6024-R01` restrita a cabeçalhos reais.
3. Heurística de tom científico: exclusão de Dedicatória/Agradecimentos/Epígrafe, desambiguação de `"estudo"`, e preenchimento de `file` e `line` (inclusive `ungrounded_paragraph`).
4. `audit_research_spec` com `save_report=False` (padrão) não criando `.abnt-mcp/` no workspace, e `save_report=True` persistindo em `.abnt-mcp/`.
"""

from __future__ import annotations
from pathlib import Path

from abnt_mcp.server import (
    init_research_spec,
    check_structure,
    audit_illustrations_and_tables,
    analyze_tone,
    audit_research_spec,
)


def _create_typst_tcc_fixture(tmp_path: Path) -> Path:
    """Cria uma fixture completa de TCC em Typst com README/AGENTS auxiliares e imagens reais."""
    fig_dir = tmp_path / "figuras"
    fig_dir.mkdir(parents=True, exist_ok=True)
    # PNG 1x1 mínimo sem dependência externa
    (fig_dir / "arquitetura.png").write_bytes(
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc```\x00\x00"
        b"\x00\x04\x00\x01\xf6\x178U\x00\x00\x00\x00IEND\xaeB`\x82"
    )

    cap_dir = tmp_path / "capitulos"
    cap_dir.mkdir(parents=True, exist_ok=True)

    (tmp_path / "README.md").write_text(
        "# Projeto TCC\n\n"
        "1. Compila os arquivos Typst automaticamente.\n"
        "2. Deixar aberta no navegador durante a defesa.\n",
        encoding="utf-8",
    )
    (tmp_path / "AGENTS.md").write_text(
        "# Instruções\n\n1. Executar auditoria antes do commit.\n",
        encoding="utf-8",
    )
    (tmp_path / "referencias.bib").write_text(
        "@article{silva2023,\n"
        "  author = {Silva, João},\n"
        "  title = {Engenharia de Software Científica},\n"
        "  journal = {Revista Brasileira},\n"
        "  year = {2023}\n"
        "}\n",
        encoding="utf-8",
    )

    (cap_dir / "01-introducao.typ").write_text(
        "= 1 Introdução\n\n"
        "Este estudo analisa a padronização documental em ambientes acadêmicos @silva2023.\n"
        "Conforme ilustrado na @fig-arq, a arquitetura modular separa coleta e diagnóstico.\n\n"
        "#figure(\n"
        '  image("figuras/arquitetura.png", width: 80%),\n'
        "  caption: [Arquitetura modular do sistema (versão #strong[1.0])],\n"
        ") <fig-arq>\n"
        "#text(size: 10pt)[Fonte: Elaborado pelos autores (2025).]\n\n"
        "O Quadro 1 sintetiza os critérios normativos aplicados ao longo do trabalho.\n\n"
        "#figure(\n"
        "  table(\n"
        "    columns: 2,\n"
        "    [Norma], [Escopo],\n"
        "    [NBR 14724], [Estrutura],\n"
        "  ),\n"
        "  caption: [Síntese normativa],\n"
        '  kind: "quadro",\n'
        "  supplement: [Quadro],\n"
        ")\n"
        "Fonte: Elaborado pelos autores (2025).\n",
        encoding="utf-8",
    )

    (cap_dir / "02-desenvolvimento.typ").write_text(
        "= 2 Desenvolvimento\n\n"
        "No estudo conduzido, os dados quantitativos são apresentados na Tabela 1 @silva2023.\n\n"
        "#figure(\n"
        "  table(\n"
        "    columns: 2,\n"
        "    [Métrica], [Valor],\n"
        "    [Acurácia], [98%],\n"
        "  ),\n"
        "  caption: [Resultados quantitativos],\n"
        ")\n"
        "Fonte: Elaborado pelos autores (2025).\n\n"
        + ("Este parágrafo apresenta uma discussão metodológica detalhada sobre a arquitetura experimental sem nenhuma referência bibliográfica explícita nem ano numérico registrado para validar a detecção exata de linha no diagnóstico heurístico correspondente ao bloco textual analisado aqui e garantir que o limite mínimo de sessenta palavras seja ultrapassado com folga durante a execução do teste automatizado de produção em ambiente controlado com múltiplas sentenças descritivas sobre o procedimento adotado.\n")
        ,
        encoding="utf-8",
    )

    (cap_dir / "03-conclusao.typ").write_text(
        "= 3 Conclusão\n\n"
        "Conclui-se que a padronização automatizada reduz desvios normativos em trabalhos acadêmicos @silva2023.\n",
        encoding="utf-8",
    )

    (tmp_path / "main.typ").write_text(
        "// Capa e Folha de Rosto\n"
        "= Dedicatória\n"
        "Dedico este trabalho à minha família e aos meus amigos pelo apoio.\n\n"
        "= Agradecimentos\n"
        "Agradeço à minha orientadora e aos nossos colegas pela nossa jornada.\n\n"
        "= Resumo\n"
        "Resumo do trabalho em português.\n\n"
        "= Abstract\n"
        "Abstract in English.\n\n"
        "#outline()\n\n"
        '#include "capitulos/01-introducao.typ"\n'
        '#include "capitulos/02-desenvolvimento.typ"\n'
        '#include "capitulos/03-conclusao.typ"\n\n'
        '#bibliography("referencias.bib")\n',
        encoding="utf-8",
    )

    init_research_spec(
        project_path=str(tmp_path),
        title="Padronização Documental Automatizada em Typst",
        research_problem="Como automatizar auditoria ABNT em Typst?",
        general_objective="Avaliar a padronização documental em Typst.",
        specific_objectives=[
            {"id": "OBJ-01", "description": "Validar padronização documental", "keywords": ["padronização"]},
        ],
        min_references=1,
        planned_chapters=[
            {"number": "1", "title": "Introdução"},
            {"number": "2", "title": "Desenvolvimento"},
            {"number": "3", "title": "Conclusão"},
        ],
    )
    return tmp_path


def test_typst_illustrations_and_tables_parsing(tmp_path: Path) -> None:
    """Garante detecção real de #figure(image), #figure(table) e kind='quadro' em .typ."""
    proj = _create_typst_tcc_fixture(tmp_path)
    res = audit_illustrations_and_tables(str(proj))

    assert res["total_figures"] == 1
    assert res["total_quadros"] == 1
    assert res["total_tables"] == 1
    assert res["broken_image_paths"] == []
    assert res["missing_sources"] == []
    assert res["unreferenced_items"] == []
    assert res["is_valid"] is True

    # Testa detecção de erros reais em Typst: imagem quebrada, falta de Fonte: e falta de chamada prévia
    broken_typ = proj / "capitulos" / "02-desenvolvimento.typ"
    broken_typ.write_text(
        broken_typ.read_text(encoding="utf-8")
        + '\n#figure(\n  image("figuras/inexistente.png"),\n  caption: [Imagem ausente],\n)\n',
        encoding="utf-8",
    )
    res_err = audit_illustrations_and_tables(str(proj))
    assert res_err["total_figures"] == 2
    assert res_err["is_valid"] is False
    assert len(res_err["broken_image_paths"]) == 1
    assert len(res_err["missing_sources"]) == 1
    assert len(res_err["unreferenced_items"]) == 1


def test_structure_ignores_readme_agents_and_numbered_lists(tmp_path: Path) -> None:
    """check_structure não deve varrer README.md/AGENTS.md nem disparar NBR6024-R01 em listas '1.'."""
    proj = _create_typst_tcc_fixture(tmp_path)
    struct_res = check_structure(str(proj))

    nbr6024_violations = [v for v in struct_res["rule_violations"] if v["rule_id"] == "NBR6024-R01"]
    assert nbr6024_violations == []
    assert struct_res["section_warnings"] == []


def test_tone_excludes_personal_sections_disambiguates_estudo_and_sets_file_line(tmp_path: Path) -> None:
    """analyze_tone e audit_research_spec ignoram 1ª pessoa em Dedicatória/Agradecimentos, 'este estudo' e preenchem file/line."""
    proj = _create_typst_tcc_fixture(tmp_path)

    # Teste direto em analyze_tone
    sample = (
        "= Dedicatória\n"
        "Dedico meu trabalho à minha família.\n\n"
        "= Agradecimentos\n"
        "Agradeço aos nossos colegas.\n\n"
        "= 1 Introdução\n"
        "Este estudo e o estudo anterior demonstram resultados consistentes.\n"
    )
    tone = analyze_tone(sample)
    first_person_issues = [i for i in tone["issues"] if i["category"] == "first_person"]
    assert first_person_issues == []

    # Teste integrado em audit_research_spec (com ungrounded_paragraph em 02-desenvolvimento.typ)
    audit = audit_research_spec(str(proj))
    assert audit["illustrations_summary"]["total_figures"] == 1
    assert audit["illustrations_summary"]["total_quadros"] == 1
    assert audit["illustrations_summary"]["total_tables"] == 1

    tone_diags = [d for d in audit["diagnostics"] if d["rule_id"].startswith("HEURISTIC-TONE-")]
    assert len(tone_diags) >= 1
    assert not any(d["rule_id"] == "HEURISTIC-TONE-FIRST_PERSON" for d in tone_diags)
    for d in tone_diags:
        assert d["file"] is not None and d["file"].endswith(".typ")
        assert isinstance(d["line"], int) and d["line"] >= 1


def test_audit_research_spec_save_report_default_false(tmp_path: Path) -> None:
    """audit_research_spec com padrão save_report=False não cria .abnt-mcp/ no projeto do usuário."""
    proj = _create_typst_tcc_fixture(tmp_path)

    audit_default = audit_research_spec(str(proj))
    assert not (proj / ".abnt-mcp").exists()
    assert Path(audit_default["saved_report_paths"]["json"]).is_file()
    assert Path(audit_default["saved_report_paths"]["markdown"]).is_file()

    audit_saved = audit_research_spec(str(proj), save_report=True)
    assert (proj / ".abnt-mcp" / "last-audit.json").is_file()
    assert (proj / ".abnt-mcp" / "relatorio-conformidade.md").is_file()
    assert str(proj / ".abnt-mcp") in audit_saved["saved_report_paths"]["json"]


def test_tone_polishing_titration_pretextual_proper_nouns_and_calibration(tmp_path: Path) -> None:
    """Cobre Me., Dedicatória sem heading, Meu Dinheiro, nós STMTTRN, Figura/capítulo e tone_score >= 80."""
    proj = _create_typst_tcc_fixture(tmp_path)

    # 1. Titulação Me., Dedicatória sem título antes de = Agradecimentos, Meu Dinheiro e nós STMTTRN
    sample = (
        "// FOLHA DE APROVAÇÃO\n"
        "Prof. Lázaro Pereira de Oliveira, Me.\n"
        "Prof. Thiago Alberto Ramos Gabriel, Me.\n\n"
        "// DEDICATÓRIA\n"
        "Dedico este trabalho aos nossos pais e à minha família.\n\n"
        "= Agradecimentos\n"
        "Agradeço à minha orientadora.\n\n"
        "= 1 Introdução\n"
        "O aplicativo Meu Dinheiro apresenta recursos semelhantes aos avaliados.\n"
        "O parser percorre a árvore extraindo nós STMTTRN do arquivo OFX.\n\n"
        "Neste capítulo detalham-se as etapas metodológicas empregadas na construção do protótipo experimental, "
        "organizando os módulos responsáveis pela coleta de dados, processamento sintático, validação estrutural "
        "e geração automática de relatórios técnicos destinados à auditoria acadêmica contínua sem necessidade "
        "de intervenção manual repetitiva durante o desenvolvimento da monografia.\n\n"
        "Observa-se na Figura 3 que o tempo médio de resposta permaneceu estável em 120 ms ao longo de toda a "
        "execução dos cenários de carga avaliados, demonstrando escalabilidade consistente entre os diferentes "
        "módulos do sistema e confirmando a viabilidade operacional da solução proposta para uso cotidiano "
        "em projetos reais.\n"
    )
    tone = analyze_tone(sample)
    assert [i for i in tone["issues"] if i["category"] == "first_person"] == []
    assert [i for i in tone["issues"] if i["category"] == "ungrounded_paragraph"] == []
    assert tone["score"] >= 80

    # 2. Verifica também no projeto completo via audit_research_spec
    audit = audit_research_spec(str(proj))
    assert audit["tone_score"] >= 80

