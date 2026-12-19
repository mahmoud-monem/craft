import posixpath
from pathlib import Path
from urllib.parse import unquote

from checker.checks.per_file import inspect_each
from checker.checks.scope import SKILLS_FOLDER, plugin_files
from checker.markdown import MarkdownDoc
from checker.model import Violation
from checker.repo import Repo


class LinkCheck:
    name = "links"

    def run(self, repo: Repo) -> list[Violation]:
        def inspect(path: Path) -> list[Violation]:
            links = MarkdownDoc.parse(repo.read(path)).relative_links
            found = [(link.line, self._problem_with(repo, path, link.target)) for link in links]
            return [Violation(path, line, self.name, problem) for line, problem in found if problem]

        return inspect_each(plugin_files(repo, "**/*.md"), self.name, inspect)

    def _problem_with(self, repo: Repo, source: Path, target: str) -> str | None:
        if target.startswith("/"):
            return f"absolute link: {target}"
        resolved = _resolve(source, target)
        if resolved.parts[:1] == ("..",):
            return f"link leaves the repository: {target}"
        container = _skill_folder_of(source)
        if container is not None and not resolved.is_relative_to(container):
            return f"link leaves {container.as_posix()}: {target}"
        if not repo.exists(resolved):
            return f"link target not found: {target}"
        return None


def _resolve(source: Path, target: str) -> Path:
    without_anchor = unquote(target.split("#", 1)[0])
    return Path(posixpath.normpath(posixpath.join(source.parent.as_posix(), without_anchor)))


def _skill_folder_of(source: Path) -> Path | None:
    if len(source.parts) > 2 and source.parts[0] == SKILLS_FOLDER:
        return Path(*source.parts[:2])
    return None
