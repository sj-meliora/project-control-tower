"""게시할 사이트의 정적 파일을 한 폴더에 모은다.

사용법:
    python scripts/build_site.py [--output 폴더]

대시보드 화면을 이루는 파일만 복사한다. 집계 결과는 이 폴더의 data/ 아래에
집계 스크립트가 따로 만든다(DP-4). Python 표준 라이브러리만 사용한다(C-4).
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 사이트에 포함하는 파일과 폴더. 저장소 최상위를 기준으로 한 경로다.
SITE_ENTRIES = ("index.html", ".nojekyll", "assets", "example")


def build_site(output: Path, root: Path = ROOT) -> list[str]:
    """사이트 파일을 output 폴더에 복사하고, 복사한 항목의 이름을 돌려준다."""
    output = output.resolve()
    root = root.resolve()
    # 출력 폴더는 지우고 다시 만들기 때문에, 저장소의 파일을 지우지 않도록 위치를 제한한다.
    if output == root or root in output.parents:
        if output.parent != root or not output.name.startswith("_"):
            raise ValueError("저장소 안에 만드는 출력 폴더는 최상위 바로 아래에 있고 이름이 '_'로 시작해야 한다. 예: _site")
    elif output in root.parents:
        raise ValueError("저장소를 포함하는 폴더는 출력 폴더로 쓸 수 없다.")
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    copied: list[str] = []
    for entry in SITE_ENTRIES:
        source = root / entry
        if source.is_dir():
            shutil.copytree(source, output / entry)
        elif source.is_file():
            shutil.copy2(source, output / entry)
        else:
            raise FileNotFoundError(f"{source}: 사이트에 포함할 파일이 없다.")
        copied.append(entry)
    return copied


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="게시할 사이트의 정적 파일을 한 폴더에 모은다.")
    parser.add_argument("--output", default=str(ROOT / "_site"), help="사이트 파일을 모을 폴더")
    args = parser.parse_args(argv)
    try:
        copied = build_site(Path(args.output))
    except (OSError, ValueError) as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    print(f"{args.output}: {', '.join(copied)}를 복사했다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
