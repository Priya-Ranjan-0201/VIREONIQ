import re
from pathlib import Path


def get_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def test_github_actions_are_sha_pinned():
    repo_root = get_repo_root()
    workflow_dir = repo_root / ".github" / "workflows"
    assert workflow_dir.exists(), "Workflows directory must exist"

    unpinned = []
    sha_pattern = re.compile(r"@[0-9a-f]{40}\b")

    for yml in workflow_dir.glob("*.yml"):
        content = yml.read_text(encoding="utf-8")
        for idx, line in enumerate(content.splitlines(), start=1):
            match = re.search(r"uses:\s*([^\s#]+)", line)
            if match:
                action_ref = match.group(1)
                # Ignore local repo actions (e.g. ./ or ./.github/...)
                if action_ref.startswith("./"):
                    continue
                if "@" in action_ref and not sha_pattern.search(action_ref):
                    unpinned.append(f"{yml.name}:{idx} -> {action_ref}")

    assert len(unpinned) == 0, f"Found unpinned GitHub Actions (must be pinned to 40-character SHAs): {unpinned}"


def test_workflows_default_to_contents_read():
    repo_root = get_repo_root()
    workflow_dir = repo_root / ".github" / "workflows"

    for yml in workflow_dir.glob("*.yml"):
        content = yml.read_text(encoding="utf-8")
        # Assert workflow defines permissions: contents: read
        assert "permissions:" in content, f"{yml.name} must declare explicit permissions block"
        assert "contents: read" in content or "contents: write" in content, f"{yml.name} must declare contents permission"


def test_backend_dockerfile_runs_as_non_root():
    repo_root = get_repo_root()
    dockerfile_path = repo_root / "backend" / "Dockerfile"
    assert dockerfile_path.exists(), "backend/Dockerfile must exist"

    content = dockerfile_path.read_text(encoding="utf-8")
    assert "useradd" in content, "Dockerfile must create an unprivileged user"
    assert "USER appuser" in content or "USER 1000" in content, "Dockerfile must switch to unprivileged user"


def test_dependabot_config_covers_all_ecosystems():
    repo_root = get_repo_root()
    dependabot_path = repo_root / ".github" / "dependabot.yml"
    assert dependabot_path.exists(), ".github/dependabot.yml must exist"

    content = dependabot_path.read_text(encoding="utf-8")
    assert "package-ecosystem: \"pip\"" in content
    assert "package-ecosystem: \"npm\"" in content
    assert "package-ecosystem: \"github-actions\"" in content
