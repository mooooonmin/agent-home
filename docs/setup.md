# 초기 설정

agent-home을 처음 받아서 로컬 PC와 클라우드 세션에서 쓰기까지의 순서입니다. 처음 한 번만 하면 되고, 다른 PC에서도 같은 순서로 합니다.

## 한눈에 보기

1. [필요한 도구 설치](#1-필요한-도구-설치)
2. [저장소 받기](#2-저장소-받기)
3. [로컬 PC에 규칙 적용](#3-로컬-pc에-규칙-적용)
4. [설정 확인](#4-설정-확인)
5. [클라우드 세션 설정](#5-클라우드-세션-설정)

그다음은 [새 프로젝트 시작하기](../README.md#새-프로젝트-시작하기)나 [기존 프로젝트에 적용하기](../README.md#기존-프로젝트에-적용하기)로 넘어갑니다.

## 1. 필요한 도구 설치

| 도구 | 쓰는 곳 | 확인 명령 | 설치 (Windows) |
|---|---|---|---|
| Git | 저장소 받기, 커밋 | `git --version` | `winget install Git.Git` |
| GitHub CLI | 저장소 받기·만들기, PR | `gh --version` | `winget install GitHub.cli` |
| Python 3.11 이상 | 규칙 동기화(`sync_rules.py`), 저장소 검사 | `python --version` | `winget install Python.Python.3.12` |
| Claude Code | 규칙과 스킬 사용 | 데스크톱 앱 또는 `claude --version` | [Claude Code 문서](https://code.claude.com/docs) |
| Codex (함께 쓸 때) | 규칙과 스킬 사용 | `codex --version` | Codex 공식 안내 |

설치 후 GitHub에 로그인합니다.

```bash
gh auth login
```

```bash
gh auth status
```

## 2. 저장소 받기

다른 프로젝트들과 **같은 상위 폴더**에 받습니다. `new-project` 스킬은 agent-home 옆에 새 프로젝트를 만들기 때문입니다.

```bash
gh repo clone mooooonmin/agent-home C:/00.PROJECT/agent-home
```

## 3. 로컬 PC에 규칙 적용

공통 규칙과 스킬을 사용자 설정에 넣으면 이 PC의 **모든 프로젝트**에서 Claude Code와 Codex가 같은 규칙을 따릅니다. 먼저 미리보기로 바뀔 파일을 확인합니다.

```bash
python -I C:/00.PROJECT/agent-home/scripts/sync_rules.py --user
```

문제없으면 실제로 반영합니다.

```bash
python -I C:/00.PROJECT/agent-home/scripts/sync_rules.py --user --apply
```

| 넣는 것 | 위치 | 효과 |
|---|---|---|
| 공통 규칙 (`AGENTS.md`의 표시 사이) | `~/.claude/rules/agent-home.md` | Claude Code: 모든 프로젝트에 적용 |
| 같은 공통 규칙 | `~/.codex/AGENTS.md`의 같은 표시 사이 | Codex: 모든 프로젝트에 적용. 표시 밖에 적어 둔 내 지시는 그대로 둠 |
| `.claude/rules/`의 `code.md`, `writing-docs.md`, `lang/`, `translation.md` | `~/.claude/rules/` | Claude Code는 해당 파일을 다룰 때 자동으로, Codex는 공통 규칙의 표를 보고 읽음 |
| `.agents/skills/` | `~/.agents/skills/`, `~/.claude/skills/` | 어느 프로젝트에서나 `new-project`, `update-docs` 등을 쓸 수 있음 |

- **훅은 들어가지 않습니다.** `--user`는 규칙과 스킬만 넣으므로, 기본 브랜치 보호와 끝내기 전 검사·테스트는 [프로젝트마다 훅을 넣어야](#프로젝트마다-필요한-파일) 돕니다.
- 같은 이름의 파일은 덮어씁니다. 예전 방식의 사본(`~/.claude/rules/basics.md` 등 4개, `~/.claude/commands/`의 같은 이름 명령)은 agent-home에 있던 내용 그대로일 때만 지웁니다. 고쳤거나 이름만 같은 내 파일은 남기고 "확인 필요"로 알려 줍니다. 그 밖의 파일은 건드리지 않습니다.
- 회사 업무 저장소가 있으면 그 이름 규칙(예: `<회사>-*`)을 `~/.claude/CLAUDE.md`와 `~/.codex/AGENTS.md`의 표시 밖에 직접 적습니다. 공통 규칙은 "업무 저장소"라고만 적고 실제 이름은 공개 저장소에 두지 않으므로, 에이전트는 이 개인 설정을 보고 업무 저장소를 구분합니다. 동기화는 두 곳을 건드리지 않습니다.
- `CLAUDE_CONFIG_DIR`, `CODEX_HOME` 환경 변수를 쓰고 있으면 그 폴더에 넣습니다.
- agent-home이나 agent-home으로 만든 프로젝트에서는 같은 공통 규칙(약 17KB)이 두 번(사용자 설정 + 저장소) 읽혀 그만큼 컨텍스트를 더 씁니다. 내용이 같아 서로 부딪히지는 않습니다. agent-home으로 만든 프로젝트에서만 일한다면 `--user`는 하지 않아도 됩니다(스킬도 프로젝트에 들어 있음).
- 번역 규칙은 `.md`, `.ipynb` 파일을 다룰 때만 읽히고, 저장소에 `TRANSLATION.md`가 있으면 그쪽이 우선합니다.

## 4. 설정 확인

모두 통과하면 설정이 끝난 것입니다.

| 확인 | 명령·방법 | 기대 결과 |
|---|---|---|
| 규칙 복사 | `ls ~/.claude/rules ~/.claude/skills ~/.agents/skills` | `agent-home.md`, `lang/`, `new-project/` 등이 보임 |
| Codex 규칙 | `~/.codex/AGENTS.md` 열기 | `agent-home:common-rules` 표시 사이에 공통 규칙이 있음 |
| 검사·동기화 도구 | agent-home에서 `python -I -m unittest discover -s templates/ci -p "test_*.py"`와 `python -I -m unittest discover -s scripts -p "test_*.py"` | 둘 다 `OK` |
| 저장소 검사 | agent-home에서 `python -I templates/ci/repo_checks.py --docs-exclude templates` | `문제 0개` |
| Codex 훅 승인 | agent-home(과 각 프로젝트)에서 Codex를 열고 `/hooks` | 저장소 훅 2개를 승인함 ([훅](#훅)) |
| 기본 브랜치 보호 (공개 저장소, 또는 비공개는 GitHub Pro 이상) | 저장소의 Settings → Rules → Rulesets | `main 보호`가 Active ([GitHub 저장소 규칙](#github-저장소-규칙)) |
| 새 프로젝트 미리보기 | agent-home에서 `python -I scripts/new_project.py --name test-app --language python` | 만들 파일 목록만 나오고 폴더는 생기지 않음 |
| 규칙 적용 | 아무 프로젝트에서 Claude Code와 Codex를 각각 열고 "지금 적용된 규칙 파일 목록 알려줘"라고 묻기 | Claude Code는 `~/.claude/rules/`, Codex는 `~/.codex/AGENTS.md`가 언급됨 |

## 5. 클라우드 세션 설정

클라우드 세션은 Anthropic의 가상 머신(Ubuntu)에서 돌아서 내 PC를 꺼도 계속 작업합니다. 세션에는 **세션에 넣은 저장소의 파일만** 있고, 내 PC의 `~/.claude/` 설정은 따라가지 않습니다. 그래서 규칙이 저장소 안에 있어야 합니다.

공식 안내: [Claude Code on the web](https://code.claude.com/docs/en/claude-code-on-the-web), [클라우드 환경](https://code.claude.com/docs/en/cloud-environments). 화면 이름은 바뀔 수 있으니 막히면 이 문서를 확인합니다.

### GitHub 연결 (처음 한 번)

agent-home은 공개 저장소라 연결하지 않아도 열 수 있습니다. 비공개 프로젝트를 함께 열거나 PR Auto-fix를 쓰려면 아래 둘 중 하나가 필요합니다.

- **브라우저**: [claude.ai/code](https://claude.ai/code)에 로그인해 GitHub 권한을 승인하고, [Claude GitHub App](https://github.com/apps/claude/installations/new)을 설치하면서 접근할 저장소에 `agent-home`(과 클라우드에서 쓸 프로젝트)을 넣습니다. PR Auto-fix도 이 앱이 있어야 동작합니다.
- **터미널**: `gh auth login`이 된 상태에서 Claude Code를 열고 `/login` → `/web-setup`을 실행합니다. `gh`의 권한으로 비공개 저장소에 접근합니다.

### 환경 (처음 한 번)

입력창 아래 **환경 선택**에서 고릅니다. agent-home 작업은 **기본 환경 그대로** 쓰면 됩니다.

| 항목 | agent-home 설정 | 설명 |
|---|---|---|
| Network access | Trusted (기본값) | GitHub, PyPI, npm, Maven 같은 패키지 저장소에 접근 가능 |
| Setup script | 없음 | Python(pytest, ruff 포함), Node, Java 21, Go, `gh`가 미리 설치되어 있음 |
| Environment variables | 없음 | 그 환경을 쓰는 사람이 모두 볼 수 있으므로 API 키는 넣지 않음 |
| Network secrets | 필요할 때만 | API 키는 여기에 넣습니다. 지정한 호스트로 가는 요청에만 붙습니다 |

Flutter/Dart는 **미리 설치되어 있지 않습니다**. Flutter 프로젝트를 클라우드에서 다루려면 그 프로젝트용 환경을 새로 만들고 Setup script에 설치 명령을 넣습니다.

### 세션 시작

입력창 아래 **저장소 선택**에서 저장소와 브랜치(`main`)를 고르고 할 일을 적습니다. 주소로 바로 열 수도 있습니다.

```
https://claude.ai/code?repositories=mooooonmin/agent-home&prompt=/research%20조사할%20주제
```

| 하려는 일 | 고를 저장소 |
|---|---|
| 조사·메모 (`/research`, 결과는 `notes/`) | `agent-home` |
| 규칙·템플릿 고치기, `/update-docs` | `agent-home` |
| 특정 프로젝트 작업 | 그 프로젝트 저장소. 공통 규칙이 들어간 `AGENTS.md`와 `@AGENTS.md` 줄이 있는 `CLAUDE.md`가 있어야 규칙이 적용됩니다(`new-project`로 만든 프로젝트에는 이미 있음) |

저장소를 여러 개 함께 넣을 수도 있지만, 그때는 각 저장소의 `.claude/settings.json` 권한 규칙과 훅이 적용되지 않습니다. 보통은 저장소 하나로 엽니다.

### 클라우드에서 적용되는 것

| 적용됨 | 적용 안 됨 |
|---|---|
| 저장소의 `CLAUDE.md`와 그 안의 `@AGENTS.md`, `.claude/rules/` (언어별 규칙) | 내 PC의 `~/.claude/`, `~/.codex/` (규칙, 스킬, 설정) |
| `.claude/skills/` (`/research`, `/update-docs` 등) | `.claude/settings.local.json` |
| `.claude/settings.json`의 권한 규칙과 훅 (저장소 하나일 때) | 플러그인, 내 PC에 추가한 MCP 서버 |

### 클라우드에서 하지 않는 것

- **`new-project`**: 세션은 넣은 저장소 밖에 새 저장소를 만들지 않습니다. 새 프로젝트는 로컬에서 만듭니다.
- **`sync_rules.py --user`**: 내 PC의 사용자 설정을 위한 명령이라 클라우드와 상관없습니다.

### 결과 받기

1. 작업이 끝나면 Claude가 작업 브랜치를 GitHub에 올립니다.
2. **Changes** 카드에서 변경 내용을 보고 **Create PR**로 PR을 만듭니다.
3. CI가 통과하고 충돌이 없으면 에이전트가 병합하고, 아니면 이유를 알려 줍니다([커밋과 PR 규칙](../AGENTS.md#커밋과-pr-규칙)). 세션에 병합 권한이 없으면 직접 병합합니다.
4. 클라우드는 브랜치를 지울 수 없습니다. 병합 후 GitHub에서 지우거나, 저장소 설정의 "Automatically delete head branches"를 켭니다.

로컬과 오가기:

- 클라우드 세션을 내 PC 터미널로 가져오기: 그 저장소 폴더에서 `claude --teleport` (작업 트리가 깨끗해야 함)
- 로컬에서 클라우드로 일 보내기: `claude --cloud "할 일"` (현재 브랜치 기준이므로 먼저 푸시)

### 사용량

- 클라우드 세션은 요금제 사용량에서 차감되고, 가상 머신 비용은 따로 없습니다.
- 세션 여러 개를 동시에 돌리면 사용량 한도를 함께 씁니다.
- 크레딧과 사용량은 Claude 설정의 사용량 화면에서 확인합니다.

## 훅

글로 된 규칙 중 꼭 지켜야 할 것을 Claude Code와 Codex가 같은 스크립트(`templates/ci/agent_hooks.py`, 프로젝트에서는 `scripts/agent_hooks.py`)로 강제합니다. 훅은 사용자 설정이 아니라 **저장소마다** 있어야 하고, 없는 저장소에서는 아무것도 막지 않습니다([프로젝트마다 필요한 파일](#프로젝트마다-필요한-파일)).

| 훅 | 언제 | 하는 일 |
|---|---|---|
| `pre-bash` | 셸 명령을 실행하기 전 | `main`·`master`에 바로 커밋하거나 그쪽으로 푸시하는 명령을 막고 이유를 알려 줌. 앞선 `cd`, `git -C`, `sh -c`, `$(...)`를 따라가고 heredoc 본문(커밋 메시지)은 건너뜀. 커밋이 없는 새 저장소의 첫 커밋과, 원격 브랜치를 하나도 모르는 새 저장소의 첫 푸시(`new-project`의 첫 업로드)는 허용. 커밋 제목도 검사: `git commit -m "제목"`처럼 명령에 적힌 제목은 커밋 전에, 푸시 전에는 아직 올리지 않은 커밋의 제목 |
| `stop` | 응답을 끝내기 전 | [변경 범위](#끝내기-전-언어-검사-설정)에 파일 변경과 새 커밋이 모두 없으면 검사 생략. 파일 차이 없이 새 커밋만 있으면 제목 확인을 위해 저장소 검사 실행. 변경이 있으면 저장소 검사와 해당 포맷·린트·테스트를 실행. 변경 경로 조회에 실패하면 저장소 검사와 설정된 전체 검사를 실행. 이미 한 번 막았으면 다시 막지 않음 |

| 도구 | 설정 파일 | 처음 할 일 |
|---|---|---|
| Claude Code | `.claude/settings.json`의 `hooks` | 없음. 저장소를 열면 적용됨 |
| Codex | `.codex/hooks.json`. Codex는 프로젝트 경로를 알려 주지 않아, 명령이 git으로 저장소 루트를 찾아 스크립트를 실행함(하위 폴더에서 시작해도 동작) | 저장소마다 Codex에서 `/hooks`를 열어 두 훅을 승인. Codex는 승인하지 않았거나 내용이 바뀐 저장소 훅을 실행하지 않음(Codex 소스 `codex-rs/hooks/src/engine/discovery.rs` 기준, 화면 흐름은 미확인) |

### 프로젝트마다 필요한 파일

파일의 설치·갱신 범위는 [원본과 사본](#원본과-사본)에서 확인합니다. 훅 설정이 없으면 해당 에이전트가 훅을 호출하지 않습니다. `scripts/agent_hooks.py`가 없으면 Claude Code는 셸 명령을 막고 Codex는 훅을 건너뜁니다. `scripts/repo_checks.py`가 없으면 끝내기 전 검사가 실행되지 않고, `scripts/check_doc_links.py`만 없으면 문서 링크 검사만 빠집니다.

### 끝내기 전 언어 검사 설정

끝내기 전에 돌릴 언어 검사는 저장소 루트의 `.agent-checks.json`에 적습니다. 새 프로젝트에는 언어에 맞는 파일이 들어 있고, 프로젝트가 직접 고칩니다(`sync_rules.py`는 건드리지 않음).

```json
{
  "requires": "pyproject.toml",
  "commands": [
    ["ruff", "check", "."]
  ],
  "tests": {
    "full": ["python", "-m", "pytest", "-q", "tests"],
    "by_path": {
      "tests/test_total.py": ["python", "-m", "pytest", "-q", "tests/test_total.py"]
    }
  }
}
```

- `requires`: 언어 뼈대를 만들기 전에 이 파일이 없으면 검사를 건너뜁니다. 이번 변경에서 기존 파일을 삭제하거나 이름을 바꾸면 전체 검사를 실행합니다.
- `commands`: 셸을 거치지 않고 차례로 실행할 명령. 파일을 고치지 않는 검사만 적습니다. `.venv`의 도구를 먼저 찾고, `./gradlew`는 Windows에서 `gradlew.bat`을 찾습니다. `uv`를 쓰면 `["uv", "run", "pytest", "tests"]`처럼 바꿉니다.
- `tests`는 선택 항목입니다. 기존 설정처럼 `commands`에 전체 테스트를 넣어도 됩니다. 테스트를 분리하면 `commands`에는 매번 실행할 검사만 남깁니다. 공통 검사가 없으면 빈 배열로 둡니다.
- `tests.by_path`에는 해당 명령으로 영향을 모두 검사할 수 있는 파일만 저장소 루트 기준 경로로 적습니다. 위 예에서 `tests/test_total.py`만 바뀌면 해당 파일만 테스트합니다. 변경 파일이 여러 개면 각 파일의 명령을 한 번씩 실행합니다.
- 테스트 범위에는 작업 트리·스테이징 변경과 어느 원격에도 올리지 않은 커밋의 변경이 포함됩니다. 원격을 설정하지 않은 로컬 프로젝트에서 `main`·`master` 중 하나만 있고 작업 브랜치를 사용하면, 그 기본 브랜치에 이미 포함된 커밋은 제외합니다. 따라서 최초 구축 때 만든 파일 때문에 작은 화면 수정까지 전체 테스트로 확대되지 않습니다.
- 호출자가 늘거나 공용 모듈의 사용처가 달라지면 그 변경에서 기존 경로의 테스트 명령도 확인합니다. 추가 호출자까지 검증하도록 명령을 넓히거나, 범위를 확정하기 어려우면 해당 경로 등록을 지워 전체 테스트가 실행되게 합니다.
- 새 파일이나 공용 코드 등 등록하지 않은 경로가 하나라도 섞이거나 등록한 파일이 사라졌으면 `tests.full`을 실행합니다. `.agent-checks.json` 또는 `requires` 파일의 변경과 Git이 변경 경로를 읽지 못한 경우도 전체 테스트를 실행합니다. 경로를 등록하기 전에는 `by_path`를 빈 객체로 둡니다.
- `tests.by_path`에 등록한 Markdown 파일만 바꾸면 해당 경로의 테스트를 실행합니다. 등록하지 않은 Markdown 파일만 바꾸면 저장소 검사만 실행합니다. `requires`에 지정한 파일은 확장자와 관계없이 전체 검사 대상입니다.
- 도구가 없거나 모두 합쳐 480초를 넘기면 통과로 치지 않고 "미확인"으로 보고하게 합니다. 오래 걸리는 테스트는 CI에 맡기고 여기서는 뺍니다.
- 예전에 훅을 넣은 프로젝트에 이 파일을 더할 때는 훅 설정 두 곳의 Stop `timeout`을 120에서 600으로 올립니다. 훅이 먼저 끊기면 막지 못합니다.

### 훅을 쓸 때 주의할 점

- 두 훅 모두 `python`을 부릅니다. Windows에서는 `python`이 PATH에 있어야 합니다.
- Claude Code 설정에서 훅 스크립트 파일이 없으면 `python`이 종료 코드 2로 끝나고, Claude Code는 이것을 "막음"으로 처리해 셸 명령이 모두 막힙니다(Codex 설정은 종료 코드 1이라 훅만 건너뜀). `repo_checks.py`가 설정이 가리키는 스크립트가 있는지 검사합니다.
- 이 훅은 셸 문장을 읽어 판단하는 보조 장치라 모든 우회를 막지는 못합니다. 기본 브랜치를 확실히 보호하려면 아래 [GitHub 저장소 규칙](#github-저장소-규칙)을 함께 켭니다.
- 꼭 기본 브랜치에 바로 올려야 하면 에이전트에게 맡기지 말고 직접 실행합니다.

### GitHub 저장소 규칙

GitHub가 서버에서 기본 브랜치를 보호하게 합니다. 훅과 달리 사람이 직접 실행한 명령이나 다른 도구에도 적용됩니다. 저장소마다 한 번 설정합니다.

먼저 요금제를 확인합니다. 저장소 규칙은 공개 저장소에서는 GitHub Free로도 쓸 수 있지만, **비공개 저장소에서는 GitHub Pro 이상**이 필요합니다(근거: GitHub 문서 원본 [`data/reusables/gated-features/repo-rules.md`](https://github.com/github/docs/blob/main/data/reusables/gated-features/repo-rules.md)). 예전 방식인 보호 브랜치도 조건이 같습니다. agent-home은 공개 저장소라 Free로도 설정할 수 있습니다. 비공개 저장소인데 Free라면 이 절은 건너뛰고 훅에 맡깁니다. 요금제는 [github.com/settings/billing](https://github.com/settings/billing)에서 확인합니다.

1. 저장소의 **Settings → Rules → Rulesets**에서 **New ruleset → New branch ruleset**을 누릅니다. agent-home은 [이 주소](https://github.com/mooooonmin/agent-home/settings/rules)입니다. 화면 이름은 바뀔 수 있습니다.
2. 다음처럼 정하고 저장합니다.

   | 항목 | 값 | 이유 |
   |---|---|---|
   | Ruleset name | `main 보호` | |
   | Enforcement status | Active | |
   | Bypass list | 비워 둠 | 사람도 에이전트도 PR로 병합하므로 예외가 필요 없음 |
   | Target branches | Add target → Include default branch | 기본 브랜치(`main`) |
   | Restrict deletions | 켬 | 기본 브랜치 삭제 방지 |
   | Block force pushes | 켬 | 기록 덮어쓰기 방지 |
   | Require a pull request before merging | 켬, Required approvals는 `0` | 혼자 쓰는 저장소에서는 내 PR을 내가 승인할 수 없음 |
   | Require status checks to pass | 켬, `repository` 검사 추가 | CI(`.github/workflows/checks.yml`의 `repository` 작업)가 통과해야 병합. 목록에 없으면 그 저장소에서 CI가 한 번 돈 뒤 다시 찾음. 새 프로젝트는 언어 워크플로의 작업(java `build`, typescript `check`, python·dart·go `test`)도 추가해야 테스트가 실패한 PR이 병합되지 않음 |

3. 확인: 기본 브랜치로 직접 푸시하면 GitHub가 거절하고, PR 화면에는 CI 검사를 기다린다고 표시됩니다.

- 클라우드 세션은 `claude/...` 작업 브랜치에만 푸시하므로 영향이 없습니다.
- 급하게 기본 브랜치에 직접 올려야 하면 규칙의 Enforcement status를 잠시 Disabled로 바꾼 뒤 되돌립니다.

## 규칙을 고친 뒤

agent-home이 규칙의 원본입니다. 규칙은 항상 여기서 고치고 다른 곳으로 퍼뜨립니다.

1. agent-home에서 작업 브랜치를 만들어 고치고, PR로 `main`에 병합합니다.
2. 이 PC에 반영합니다.
   ```bash
   git -C C:/00.PROJECT/agent-home pull
   ```
   ```bash
   python -I C:/00.PROJECT/agent-home/scripts/sync_rules.py --user --apply
   ```
3. 프로젝트에도 반영합니다. 자동으로 따라가지 않으므로, 프로젝트마다 미리보기로 확인한 뒤 `--apply`로 반영하고 그 저장소에서 커밋합니다. 지난번에 반영한 agent-home 커밋은 프로젝트의 `.agent-home-version`에 있고, 그 뒤 바뀐 내용은 agent-home의 [CHANGELOG](../CHANGELOG.md)나 `git -C C:/00.PROJECT/agent-home log --oneline <커밋>..main`으로 봅니다.
   ```bash
   python -I C:/00.PROJECT/agent-home/scripts/sync_rules.py --target C:/00.PROJECT/my-app
   ```
4. 다른 PC에서는 2번만 하면 됩니다.

### 원본과 사본

기존 프로젝트에서 `sync_rules.py --target`을 실행하면 다음 범위를 미리 보여 주고, `--apply`를 붙이면 반영합니다.

| 대상 | 갱신 방식 | 프로젝트에서 관리할 부분 |
|---|---|---|
| `AGENTS.md` | 공통 규칙 표시 사이를 갱신 | 저장소 안내는 표시 밖에 작성 |
| 공통 규칙·검사 스크립트(훅 구현 포함) | 원본에서 복사. 언어·번역 규칙은 선택했거나 이미 설치한 것만 갱신 | 공통 변경은 agent-home 원본에서 수정 |
| 배포 대상 스킬의 두 사본 | 원본과 일치시킴. 해당 스킬 폴더에서 원본에 없는 파일도 삭제 | 프로젝트 전용 스킬은 다른 이름의 폴더에 작성 |
| 예전 규칙·명령 파일 | 알려진 원본과 같은 사본은 삭제하고 수정 흔적이 있으면 경고 | 경고된 파일의 프로젝트 지침을 확인해 이전 |
| `CLAUDE.md`, Claude·Codex 훅 설정 | 없으면 생성. 기존 파일은 보존 | 가져오기 줄이나 훅이 빠졌다는 경고가 나오면 직접 병합 |
| README·PR 양식·CI 워크플로·린트 설정·`.agent-checks.json` | 새 프로젝트를 만들 때 제공. 이후 동기화 대상에서 제외 | 프로젝트 명령과 테스트 경로는 직접 관리. 기존 PR 양식도 필요한 변경만 직접 반영 |
| `.agent-home-version` | 파일이 없거나 동기화할 변경이 있을 때 원본 버전 기록 | 지난 반영 시점 확인에 사용 |

- 새 프로젝트를 만들기 전에는 위 2번의 `git pull`을 먼저 합니다. `scripts/new_project.py`는 GitHub이 아니라 이 PC의 agent-home 폴더에서 파일을 복사합니다.
- 로컬 PC에서는 프로젝트의 규칙과 사용자 설정(`~/.claude/rules/`, `~/.codex/AGENTS.md`)의 원본이 **함께** 읽힙니다. 어느 쪽도 다른 쪽을 덮어쓰지 않고, 둘이 충돌하면 Claude가 어느 쪽을 따를지 정해지지 않습니다([공식 문서: User-level rules](https://code.claude.com/docs/en/memory)). 그래서 프로젝트 규칙은 원본에 **덧붙이는** 내용으로 쓰고, 원본과 반대되는 규칙이 필요하면 agent-home을 고칠지 먼저 검토합니다.
- 클라우드 세션에서는 [세션에 넣은 저장소의 규칙만](#클라우드에서-적용되는-것) 읽힙니다.

## 문제 해결

| 증상 | 원인 | 해결 |
|---|---|---|
| `git init`이 실패했다는 경고 (`Filename too long`) | Windows 경로 길이 제한(260자) | 더 짧은 경로에 만들거나 `git config --global core.longpaths true` |
| 한글이 깨져 보임 | 터미널 인코딩 | Windows Terminal 등 UTF-8 터미널을 쓰고, 파일은 UTF-8로 저장 |
| Git Bash에서 Python 프로그램의 한글 출력이 깨짐 (`�ѱ�`) | Windows의 Python은 출력을 콘솔이 아닌 곳(Git Bash, 파이프, 파일)으로 보낼 때 cp949를 씀 | `PYTHONUTF8=1`을 설정. Git Bash는 `~/.bashrc`에 `export PYTHONUTF8=1`. 저장 파일은 `encoding="utf-8"`로 써 영향이 없음 |
| `gh` 명령이 권한 오류 | 로그인 안 됨 또는 권한 부족 | `gh auth login`, 비공개 저장소는 `repo` 권한 필요 |
| 클라우드 세션이 규칙을 안 따름 | 고른 저장소에 규칙이 없거나 `CLAUDE.md`가 `AGENTS.md`를 가져오지 않음 | 그 저장소 `AGENTS.md`에 공통 규칙 표시가 있고 `CLAUDE.md`에 `@AGENTS.md` 줄이 있는지 확인 (`repo_checks.py`가 뒤쪽을 검사) |
| Codex가 규칙 뒷부분을 모름 | `AGENTS.md`가 Codex 기본 한도(32KiB)를 넘어 잘림 | `repo_checks.py`로 크기를 확인하고 자세한 내용을 담당 문서로 옮김 |
| 클라우드 저장소 목록에 `agent-home`이 없음 | 비공개 저장소 접근 권한 없음 | Claude GitHub App 설치 시 그 저장소를 포함하거나 `/web-setup` |
| 클라우드에서 `flutter`를 찾을 수 없음 | 미리 설치되어 있지 않음 | 그 프로젝트용 환경의 Setup script에 설치 명령 추가 |
| Claude Code가 모든 셸 명령을 못 함 (`can't open file … agent_hooks.py`) | 훅 설정은 있는데 훅 스크립트가 없음 | agent-home에서 `sync_rules.py --target <프로젝트> --apply`로 넣거나, 훅 설정을 지움 |
| 저장소 검사가 `.gitattributes`의 중괄호 패턴(`*.{bat,cmd,ps1}`)을 알림 | 예전 템플릿의 오류. git은 중괄호를 펼치지 않아 그 줄이 아무 파일에도 적용되지 않았음 | agent-home의 `templates/lint/.gitattributes`로 바꾸고 따로 커밋 (저장된 내용은 바뀌지 않음) |
| 저장소 검사가 커밋 제목을 알림 | 제목이 `type(scope): 설명` 형식이 아니거나 설명이 "수정"뿐임 ([커밋 규칙](../AGENTS.md#커밋)) | 올리기 전이면 `git commit --amend`로 고침. 이미 PR에 올렸으면 그 작업 브랜치에서 `git rebase -i <기준 브랜치>`로 제목을 고친 뒤 `git push --force-with-lease` |
| 저장소 검사가 채우지 않은 자리표시를 알림 | 새 프로젝트의 `<설치>` 같은 칸을 아직 채우지 않음 | 실제 내용으로 채우거나, 필요 없으면 그 줄을 지움 |
| 훅이 커밋을 막지 않거나 끝내기 전에 테스트를 돌리지 않음 | 그 저장소에 훅 설정이나 `.agent-checks.json`이 없음. `--user`는 훅을 넣지 않음 | [프로젝트마다 필요한 파일](#프로젝트마다-필요한-파일)을 확인해 넣음 |
| 끝낼 때마다 "찾지 못해 돌리지 못했습니다"로 막힘 | `.agent-checks.json`에 적힌 도구가 PATH나 `.venv`에 없음 | 도구를 설치하거나, 쓰지 않는 도구면 그 줄을 지움 |
| Codex에서 훅이 돌지 않음 | 저장소 훅을 아직 승인하지 않았거나 훅 내용이 바뀜 | Codex에서 `/hooks`로 승인 |
| 규칙을 고쳤는데 로컬에 반영 안 됨 | 동기화를 안 함 | `git pull` 후 `sync_rules.py --user --apply` 다시 실행 |
| 스킬 사본이 원본과 다르다는 검사 오류 | `.agents/skills/`만 고치고 `.claude/skills/`에 복사하지 않음 | agent-home에서는 `sync_rules.py --mirror --apply`, 프로젝트에서는 원본 파일을 그대로 복사 |
| 예전에 `claude-home`으로 받아 둔 폴더가 있음 | 저장소 이름이 agent-home으로 바뀜 ([0007](adr/0007-rename-to-agent-home.md)) | 폴더 이름을 `agent-home`으로 바꾸고 `git remote set-url origin https://github.com/mooooonmin/agent-home.git`. 그 뒤 `sync_rules.py --user --apply`를 돌리면 옛 표시와 `claude-home.md`가 새 이름으로 바뀜 |
