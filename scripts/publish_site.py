"""사이트 폴더의 내용을 게시용 브랜치에 커밋하고 푸시한다.

사용법:
    python scripts/publish_site.py [--source 폴더] [--branch 브랜치] [--remote 원격]

게시용 브랜치에는 사이트 폴더의 내용만 들어간다. 작업 폴더와 현재 브랜치는
건드리지 않으며, main 브랜치에는 아무것도 커밋하지 않는다(DP-4).
Python 표준 라이브러리와 git 명령만 사용한다(C-4).
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOT_NAME = "project-control-tower"
BOT_EMAIL = "project-control-tower@users.noreply.github.com"


class PublishError(Exception):
    """git 명령이 실패했을 때 발생한다."""


def git(args: list[str], repo: Path, env: dict | None = None, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", *args], cwd=repo, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if check and result.returncode != 0:
        raise PublishError(f"git {' '.join(args)}: {result.stderr.strip() or result.stdout.strip()}")
    return result


def publish(source: Path, branch: str, remote: str = "origin", repo: Path = ROOT, message: str | None = None) -> str | None:
    """source 폴더의 내용을 branch에 커밋하고 푸시한다.

    새 커밋의 해시를 돌려준다. 게시용 브랜치의 내용과 달라진 것이 없으면 None을 돌려준다.
    """
    source = source.resolve()
    if not source.is_dir() or not any(source.iterdir()):
        raise PublishError(f"{source}: 게시할 파일이 없다.")

    # 게시용 브랜치가 이미 있으면 그 끝에 이어서 커밋한다. 없으면 처음 만드는 것이다.
    ref = f"refs/remotes/{remote}/{branch}"
    fetched = git(["fetch", "--depth=1", remote, f"+refs/heads/{branch}:{ref}"], repo, check=False)
    parent = git(["rev-parse", "--verify", "--quiet", ref], repo, check=False).stdout.strip() if fetched.returncode == 0 else ""

    with tempfile.TemporaryDirectory() as directory:
        # 임시 색인을 써서, 저장소의 색인과 작업 폴더를 건드리지 않는다.
        env = dict(os.environ)
        env.update(
            {
                "GIT_INDEX_FILE": str(Path(directory) / "index"),
                "GIT_AUTHOR_NAME": BOT_NAME,
                "GIT_AUTHOR_EMAIL": BOT_EMAIL,
                "GIT_COMMITTER_NAME": BOT_NAME,
                "GIT_COMMITTER_EMAIL": BOT_EMAIL,
            }
        )
        git(["--work-tree", str(source), "add", "--all", "--force", "."], repo, env)
        tree = git(["write-tree"], repo, env).stdout.strip()
        if parent and git(["rev-parse", f"{parent}^{{tree}}"], repo).stdout.strip() == tree:
            return None
        arguments = ["commit-tree", tree, "-m", message or "chore: 집계 결과 게시"]
        if parent:
            arguments += ["-p", parent]
        commit = git(arguments, repo, env).stdout.strip()

    git(["push", remote, f"{commit}:refs/heads/{branch}"], repo)
    return commit


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="사이트 폴더의 내용을 게시용 브랜치에 커밋하고 푸시한다.")
    parser.add_argument("--source", default=str(ROOT / "_site"), help="게시할 사이트 폴더")
    parser.add_argument("--branch", default="gh-pages", help="게시용 브랜치")
    parser.add_argument("--remote", default="origin", help="푸시할 원격 저장소")
    args = parser.parse_args(argv)
    if args.branch in ("main", "master"):
        print("오류: 게시용 브랜치로 main을 쓸 수 없다.", file=sys.stderr)
        return 1
    try:
        commit = publish(Path(args.source), args.branch, args.remote)
    except PublishError as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    if commit is None:
        print(f"{args.branch}: 달라진 내용이 없어서 게시하지 않았다.")
    else:
        print(f"{args.branch}: {commit[:7]}을 게시했다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
