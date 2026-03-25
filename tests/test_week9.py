from __future__ import annotations

from pathlib import Path


def test_github_actions_workflow_exists():
    path = Path(".github/workflows/test.yml")
    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert "pytest" in content
    assert "postgres" in content


def test_dbt_project_file_exists():
    path = Path("gedw_dbt/dbt_project.yml")
    assert path.exists()


def test_dbt_models_directory_exists():
    path = Path("gedw_dbt/models/marts")
    assert path.exists()

    sql_files = list(path.glob("*.sql"))
    assert len(sql_files) >= 4


def test_dbt_schema_yml_exists():
    path = Path("gedw_dbt/models/marts/schema.yml")
    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert "mart_annual_snapshot" in content


def test_dbt_sources_yml_exists():
    path = Path("gedw_dbt/models/sources.yml")
    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert "fact_macro_observation" in content


def test_docs_folder_exists():
    path = Path("docs")
    assert path.exists()


def test_readme_has_badge():
    path = Path("README.md")
    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert "actions/workflows/test.yml/badge.svg" in content


def test_readme_has_docs_url():
    path = Path("README.md")
    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert "github.io" in content
