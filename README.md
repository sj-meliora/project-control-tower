# project-control-tower

조직에서 관리하는 도구와 프로젝트를 워크플로와 연결하여 보여주는 안내 사이트의 저장소다.

## 목적

누구나 다음 내용을 파악할 수 있게 한다.

- 어떤 도구와 프로젝트가 있는가
- 각 도구와 프로젝트가 어떻게 운영되고 있는가
- 각 도구와 프로젝트에 어떻게 참여할 수 있는가

## 현재 상태

등록 목록의 검사, 집계 스크립트, 대시보드 화면, 매일 집계하여 게시하는 워크플로까지 구현했다. 사내 GHE에서의 동작은 아직 확인하지 않았다. 요구사항은 [`REQUIREMENT.md`](REQUIREMENT.md)에, 설계 결정은 [`DESIGN.md`](DESIGN.md)에 기록한다.

## 프로젝트 등록

프로젝트는 목록 파일 `projects.json`에 항목을 추가하는 PR로 등록한다. 형식은 [`projects.example.json`](projects.example.json)을 따른다.

```json
{
  "repo": "https://github.com/owner/name.git",
  "stages": ["design", "verify"],
  "icon": "docs/emblem.svg"
}
```

- `repo`: 저장소 주소. `https://`로 시작하고 `.git`으로 끝나야 한다.
- `stages`: 관련된 워크플로 단계. 하나 이상 적는다. 쓸 수 있는 값은 [`workflow.json`](workflow.json)에 정의되어 있다.
- `icon`: 선택 항목. 프로젝트에 엠블럼이 있으면 저장소 안에서의 경로를 적는다.

PR을 올리기 전에 다음 명령으로 목록을 검사할 수 있다.

```
python scripts/validate_projects.py projects.json
```

## 집계

다음 명령은 `projects.json`에 등록된 프로젝트의 정보를 GitHub API에서 읽어 `data/status.json`을 만든다.

```
python scripts/aggregate.py
```

- 토큰이 필요한 호스트는 `hosts.json`에 토큰을 담은 환경 변수의 이름을 적는다. 형식은 [`hosts.example.json`](hosts.example.json)을 따른다. 토큰의 값은 파일에 적지 않는다.
- 집계에 실패한 프로젝트가 있어도 나머지 프로젝트는 집계한다. 실패한 프로젝트가 하나라도 있을 때 종료 코드 1로 끝내려면 `--strict`를 붙인다.
- 예시 목록으로 시험하려면 `--projects projects.example.json --output <임의의 경로>`를 지정한다.

## 대시보드

대시보드는 `index.html`이며, 빌드 단계가 없는 정적 파일이다. GitHub Pages가 `main` 브랜치의 최상위 폴더를 그대로 게시한다.

- 대시보드는 `data/status.json`을 읽어서 화면을 그린다. 이 파일이 없으면 [`example/status.json`](example/status.json)의 예시 데이터를 표시한다.
- 내 컴퓨터에서 확인하려면 저장소 폴더에서 다음 명령을 실행하고 `http://localhost:8000`을 연다.

```
python -m http.server
```

## 사내 GHE에서 운영하기

저장소를 반입한 뒤에 다음을 한 번 설정한다.

1. `projects.json`을 만들어 프로젝트를 등록한다. 형식은 `projects.example.json`을 따른다.
2. 토큰이 필요한 호스트가 있으면 `hosts.json`을 만든다. 형식은 `hosts.example.json`을 따른다.
3. 라벨이 `project-control-tower`인 self-hosted runner를 저장소에 연결한다. runner에는 Python 3.13과 git이 설치되어 있어야 한다. 설치와 등록, 환경 변수, 동작 확인의 순서는 [`docs/runner-setup.md`](docs/runner-setup.md)에 정리되어 있다.
4. `hosts.json`에 적은 환경 변수가 집계 작업에 전달되도록 한다. runner에 환경 변수로 설정하거나, Actions 시크릿으로 등록하고 `.github/workflows/aggregate.yml`의 집계 단계에 `env` 항목을 추가한다.
5. Actions 탭에서 "집계와 게시" 워크플로를 한 번 수동으로 실행한다. 실행이 끝나면 `gh-pages` 브랜치가 만들어진다.
6. Settings > Pages에서 게시 브랜치를 `gh-pages`, 폴더를 `/ (root)`로 설정한다.
7. `main` 브랜치의 보호 규칙에서 "검사" 워크플로를 필수 검사로 지정한다.

그 뒤에는 매일 00:00(한국 시간)에 집계가 실행되어 `gh-pages`에 게시된다. 그 시각에 runner가 꺼져 있는 환경이라면 집계 시각을 고친다.

## 기여

변경은 브랜치에서 작업하고 PR로 반영한다. PR 제목과 커밋 메시지에 적용하는 규칙은 [`CLAUDE.md`](CLAUDE.md)의 'PR 규칙'에 정리되어 있다.
