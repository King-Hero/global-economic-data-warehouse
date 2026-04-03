from __future__ import annotations

from pathlib import Path

from .conftest import BACKEND_DBT_ROOT, BACKEND_DOCS_ROOT, REPO_ROOT

def test_github_actions_workflow_exists():
    workflows_dir = REPO_ROOT / ".github" / "workflows"
    assert workflows_dir.exists(), f"Workflow folder not found at {workflows_dir}"
    assert any(workflows_dir.glob("*.yml")) or any(workflows_dir.glob("*.yaml"))


def test_dbt_project_file_exists():
    path = BACKEND_DBT_ROOT / "dbt_project.yml"
    assert path.exists()


def test_dbt_models_directory_exists():
    path = BACKEND_DBT_ROOT / "models" / "marts"
    assert path.exists()

    sql_files = list(path.glob("*.sql"))
    assert len(sql_files) >= 4


def test_dbt_schema_yml_exists():
    path = BACKEND_DBT_ROOT / "models" / "marts" / "schema.yml"
    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert "mart_annual_snapshot" in content


def test_dbt_sources_yml_exists():
    path = BACKEND_DBT_ROOT / "models" / "sources.yml"
    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert "fact_macro_observation" in content


def test_docs_folder_exists():
    path = BACKEND_DOCS_ROOT
    assert path.exists()


def test_readme_has_badge():
    path = REPO_ROOT / "README.md"
    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert "actions/workflows/test.yml/badge.svg" in content


def test_readme_has_docs_url():
    path = REPO_ROOT / "README.md"
    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert "github.io" in content
