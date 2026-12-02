# agent-home

Claude Code, Codex 같은 AI 코딩 에이전트가 함께 쓰는 공통 규칙·스킬·용어집·템플릿을 모아 둔 저장소입니다.
공통 규칙은 `AGENTS.md` 하나에 있고, Codex는 이 파일을 직접, Claude Code는 `CLAUDE.md`의 `@AGENTS.md` 줄로 읽습니다.
클라우드 세션을 시작할 때 이 저장소를 고르면 PC에서 쓰던 규칙 그대로 작업을 맡길 수 있습니다.

> [!TIP]
> 처음이거나 새 PC라면 [초기 설정](docs/setup.md)부터 따라 하세요. 필요한 도구, 받는 위치, 로컬 동기화, 클라우드 설정, 문제 해결이 순서대로 있습니다.

## 구조

```
agent-home/
├─ AGENTS.md                     # 이 저장소 안내 + 공통 규칙(소통·작업 방식, 코딩, 문서, 커밋과 PR)의 원본
├─ CLAUDE.md                     # @AGENTS.md (Claude Code가 AGENTS.md를 읽게 함)
├─ .agents/skills/               # 스킬 원본: new-project, research, update-docs, translate-chapter, review-translation, archive-issue (Codex)
├─ .github/                      # 이 저장소 CI, PR 템플릿(새 프로젝트에도 복사)
├─ .codex/hooks.json             # 훅 (Codex). 두 도구 모두 templates/ci/agent_hooks.py를 부름
├─ .claude/
│  ├─ settings.json              # 권한 (비밀값 파일 읽기 금지)과 훅 (Claude Code)
│  ├─ skills/                    # .agents/skills와 같은 사본 (Claude Code)
│  └─ rules/                     # 해당 파일을 다룰 때 읽히는 규칙 (Claude Code는 자동, Codex는 AGENTS.md의 표를 보고 읽음)
│     ├─ code.md                 # 코드·의존성·CI 파일: 읽기 쉬운 코드, 설계, 오류 처리, 테스트, 스크립트, 보안
│     ├─ writing-docs.md         # .md: 폴더 README, 문서 구성, 실행 계획, 문서 쓰는 법
│     ├─ translation.md          # 번역 (.md, .ipynb)
│     └─ lang/                   # java, python, typescript, dart, go
├─ CHANGELOG.md                  # 변경 이력 (프로젝트에 반영할 때 무엇이 바뀌었는지)
├─ docs/
│  ├─ setup.md                   # 초기 설정 안내
│  └─ adr/                       # 설계 결정 기록 (왜 이 구조인지)
├─ glossary/                     # *-ko 저장소에서 모은 분야별 용어집
├─ templates/                    # 프로젝트에 넣는 파일의 원본 (README에 폴더별 용도)
│  ├─ AGENTS.project.md          # 각 프로젝트의 AGENTS.md 저장소 안내 부분
│  ├─ CLAUDE.project.md          # 각 프로젝트의 CLAUDE.md (@AGENTS.md)
│  ├─ lint/                      # 언어별 린트·포맷·계층 검사 설정, .editorconfig, .gitattributes, .gitignore
│  ├─ docs/                      # README, 폴더 README, CHANGELOG, ADR, 실행 계획·개선 목록 템플릿
│  ├─ ci/                        # 저장소 검사·훅 스크립트와 테스트, GitHub Actions (공통 + lang/ 언어별 빌드·테스트)
│  ├─ agent-settings/            # 각 프로젝트의 .claude/settings.json, .codex/hooks.json (훅 포함)
│  └─ translation-repo/          # 새 번역 저장소용 README·NOTICE·TRANSLATION.md와 번역 PR 확인 항목
├─ scripts/
│  ├─ README.md                  # 스크립트별 용도와 확인 명령
│  ├─ new_project.py             # 규칙·검사·문서 틀을 깐 새 프로젝트 만들기
│  ├─ test_new_project.py        # 모든 언어·번역 조합으로 만든 프로젝트가 검사를 통과하는지 확인
│  ├─ sync_rules.py              # 공통 규칙·스킬·검사 도구를 프로젝트, 사용자 설정, .claude/skills로 복사
│  └─ test_sync_rules.py         # sync_rules.py 테스트
└─ notes/                        # 조사·초안 결과물
```

## 쓰는 법

### 이 저장소에서 바로 맡기기

클라우드 세션을 이 저장소로 열고 스킬을 씁니다. 연결과 환경 설정은 [초기 설정의 클라우드 세션 설정](docs/setup.md#5-클라우드-세션-설정)을 봅니다.

- `/research <주제>`: 조사해서 `notes/`에 정리
- 번역·코딩 작업은 아래처럼 그 저장소로 세션을 엽니다.

### 새 프로젝트 시작하기

**로컬 PC에서** 이 저장소를 열고 `new-project` 스킬로 시작합니다. 클라우드 세션은 세션에 넣은 저장소 밖에 새 저장소를 만들지 않아서 쓸 수 없습니다.

먼저 최신 규칙을 받습니다. 스크립트는 GitHub이 아니라 이 PC에 받아 둔 agent-home 폴더의 파일을 복사합니다.

```bash
git -C C:/00.PROJECT/agent-home pull
```

Claude Code에서는 다음처럼 부릅니다. Codex에서는 `$new-project`로 스킬을 고르고 같은 내용을 적습니다.

```
/new-project my-app python 할 일 목록 CLI
```

로컬 구축, GitHub 협업 설정, 배포 검증은 각각 완료 여부를 기록합니다. 설치·실행·검사 명령은 생성된 README의 시작하기에서 관리합니다.

첫 실행 계획은 분석 → 설계 → 구현 → 테스트 → 운영 및 유지보수 → 산출물 관리 순서로 작성합니다. 대표 사용자 행동과 설계 이유를 먼저 정하고 다음 도구를 사용합니다.

1. `scripts/new_project.py`로 새 폴더에 린트 설정, `.gitignore`, CI(공통 + 언어별), README·AGENTS.md·CLAUDE.md·CHANGELOG, 첫 실행 계획과 목록, 공통 규칙·언어 규칙·스킬·검사·훅을 깔고 `git init` 합니다.
2. 언어 공식 도구(Spring Initializr, `uv init`, Vite, `flutter create`, `go mod init`)로 뼈대를 만듭니다. 이미 깐 파일은 덮어쓰지 않습니다.
3. 첫 실행 계획(`docs/exec-plans/active/0001-initial-setup.md`)을 따라 README와 AGENTS.md를 채우고 첫 기능과 테스트를 만듭니다. 첫 ADR이나 다음 실행 계획이 필요해지면 [문서 템플릿](templates/docs/)을 복사해 작성합니다.
4. 로컬 검사가 모두 통과하면 첫 커밋을 합니다. GitHub 협업이 범위에 있으면 확인을 받은 뒤 푸시하고 CI와 기본 브랜치 보호를 확인합니다. GitHub 저장소에는 병합된 PR의 브랜치를 자동으로 지우는 설정을 켭니다.
5. 프로젝트에서 사용하는 도구로 새 프로젝트를 열어 훅을 확인합니다. Claude Code와 Codex를 모두 쓰면 각각 확인합니다.

스크립트만 따로 쓸 수도 있습니다. 기본은 미리보기라 만들 파일만 보여 주고, `--apply`를 붙여야 만듭니다. 번역 저장소는 `--translation`, 다른 상위 폴더는 `--path`를 붙입니다.

```bash
python -I scripts/new_project.py --name my-app --language python --description "할 일 목록 CLI"
```

규칙이나 템플릿을 고치면 `scripts/test_new_project.py`가 모든 언어·번역 조합으로 프로젝트를 만들어 저장소 검사가 통과하는지 CI에서 확인합니다.

새 프로젝트의 규칙은 만들 때 복사한 **사본**입니다. 프로젝트에서 고친 규칙은 그 프로젝트에만 적용되고 agent-home은 바뀌지 않습니다. 원본을 고친 뒤 반영하는 법과 주의점은 [초기 설정의 규칙을 고친 뒤](docs/setup.md#규칙을-고친-뒤)를 봅니다.

### 기존 프로젝트에 적용하기

클라우드 세션에는 **세션에 넣은 저장소의 파일만** 있고 내 PC의 `~/.claude/`, `~/.codex/`는 따라가지 않습니다. 그래서 프로젝트 저장소에도 규칙이 있어야 합니다.

1. 대상 경로와 언어를 정하고 미리보기로 바뀔 파일을 확인합니다. 번역 프로젝트는 미리보기부터 `--translation`을 붙이고, 일반 프로젝트는 이 옵션을 생략합니다. 아래는 Python 번역 프로젝트의 예입니다. 공통 규칙은 프로젝트 `AGENTS.md`의 `agent-home:common-rules` 표시 사이에 들어갑니다(표시가 없으면 맨 아래에 붙음). 코드·문서 작성 규칙과 언어 규칙, `update-docs` 스킬, 검사·훅 스크립트도 함께 들어갑니다.
   ```bash
   python -I scripts/sync_rules.py --target ../my-app --lang python --translation
   ```
2. 목록을 확인한 뒤 미리보기에 사용한 명령 끝에 `--apply`만 붙여 반영합니다.
   ```bash
   python -I scripts/sync_rules.py --target ../my-app --lang python --translation --apply
   ```
3. 도구가 "확인 필요"로 알려 준 것을 처리합니다. 원래 있던 `CLAUDE.md`에는 맨 위에 `@AGENTS.md` 줄을 넣습니다. 고친 흔적이 있는 예전 규칙 사본(`.claude/rules/basics.md` 등)은 지우지 않고 남겨 두므로, 프로젝트만의 내용을 `AGENTS.md` 위쪽으로 옮긴 뒤 직접 지웁니다.
4. `AGENTS.md` 위쪽(표시 밖)에 저장소 안내를 채웁니다. 형식은 `templates/AGENTS.project.md`를 봅니다.
5. 언어에 맞는 `templates/lint/` 설정과 `templates/ci/`의 GitHub Actions를 넣고, 끝내기 전 훅이 돌릴 명령을 `.agent-checks.json`에 적습니다. 이 파일은 도구가 만들지 않으며, 없으면 테스트가 돌지 않습니다([갱신·보존 범위](docs/setup.md#원본과-사본)).
6. Codex를 쓴다면 그 프로젝트에서 훅을 한 번 승인합니다([훅](docs/setup.md#훅)).

이 저장소가 규칙의 **원본**입니다. 규칙을 고칠 땐 여기서 고친 뒤 같은 명령으로 프로젝트에 다시 반영합니다. 프로젝트에 반영한 agent-home 커밋은 `.agent-home-version`에서 확인합니다([설정 가이드](docs/setup.md#원본과-사본)).

### 로컬 PC에서도 같은 규칙 쓰기

공통 규칙과 스킬을 사용자 설정(`~/.claude/`, `~/.codex/AGENTS.md`, `~/.agents/skills/`)에 넣으면 이 PC의 모든 프로젝트에서 Claude Code와 Codex가 같은 규칙을 따릅니다. 훅은 들어가지 않으므로 [프로젝트마다](docs/setup.md#프로젝트마다-필요한-파일) 넣습니다. 자세한 내용은 [초기 설정](docs/setup.md#3-로컬-pc에-규칙-적용)을 봅니다.

```bash
python -I scripts/sync_rules.py --user --apply
```

## 비밀값

API 키·토큰은 이 저장소에 넣지 않습니다. 클라우드에서는 환경 설정의 **Network secrets**에 넣습니다(환경 변수는 그 환경을 쓰는 사람이 모두 볼 수 있음). `.env`는 `.gitignore`에 들어 있습니다.
