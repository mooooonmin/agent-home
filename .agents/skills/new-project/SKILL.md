---
name: new-project
description: agent-home 규칙·검사·문서 틀을 깐 새 프로젝트를 만들고 초기 구축까지 진행
argument-hint: <이름> <java|python|typescript|dart|go> [한 줄 설명]
---

입력: $ARGUMENTS

`$ARGUMENTS`가 비어 있거나 그대로 보이면(Codex 등) 사용자 메시지에서 찾고, 없으면 묻습니다.

agent-home 기준으로 새 프로젝트를 만들고 체계적으로 시작합니다. **로컬 PC에서만** 씁니다. 클라우드 세션은 세션에 넣은 저장소 밖에 새 저장소를 만들지 않으므로, 클라우드에서 실행했다면 멈추고 그렇게 안내합니다. 사용자 결정이 필요한 사항은 함께 묻고, 진행 중에는 범위 변경이나 막힌 일을 알립니다.

## 1. 분석과 설계

- 이름, 언어, 한 줄 설명 중 빠진 것이 있으면 먼저 묻습니다.
- 목표가 모호하면 두세 가지만 묻습니다: 누가 쓰는지, 첫 버전에서 꼭 되어야 하는 것 하나, 하지 않을 것.
- 대표 사용자 행동과 기대 결과를 정한 뒤, 구현에 영향을 주는 규격과 기존 구성요소를 확인합니다. 첫 기능에 필요한 설계와 선택 이유를 정하고, 틀을 만든 뒤 첫 실행 계획에 옮깁니다.
- 이번 구축 범위에 GitHub 협업이나 배포가 포함되는지 확인해 첫 계획에 적습니다. 로컬 전용인 경우 원격 저장소 생성·푸시 단계를 건너뜁니다.
- 번역 저장소라면 `--translation`을 붙입니다.

## 2. 틀 깔기

스크립트(`scripts/new_project.py`, Python 3.11 이상)는 agent-home 저장소 안에 있습니다. 현재 폴더에 없으면 agent-home 위치를 묻고 그 경로의 스크립트를 씁니다(로컬 PC 기준 보통 `C:\00.PROJECT\agent-home`).

1. agent-home을 최신으로 받습니다. 스크립트는 GitHub이 아니라 이 PC의 agent-home 폴더에서 파일을 복사하기 때문입니다.
   ```bash
   git -C <agent-home 경로> status --short --branch
   ```
   `main`이고 커밋하지 않은 변경이 없으면 받습니다. 다른 브랜치이거나 변경이 있거나 받기에 실패하면, 사용자에게 알리고 그대로 진행할지 묻습니다.
   ```bash
   git -C <agent-home 경로> pull
   ```
2. 미리보기로 만들 파일을 확인합니다. 아무것도 만들지 않습니다.
   ```bash
   python -I scripts/new_project.py --name <이름> --language <언어> --description "<설명>"
   ```
3. 사용자에게 위치(기본: agent-home 옆 폴더, 바꾸려면 `--path`)와 파일 목록을 알리고, 같은 명령에 `--apply`를 붙여 만듭니다. 규칙·스킬·검사·훅 스크립트와 훅 설정도 이때 함께 들어가고 `git init -b main`까지 합니다.
4. 이후 작업은 새 폴더의 절대 경로에서 합니다.

## 3. 뼈대 만들기

언어 공식 도구로 뼈대를 만듭니다. **이미 있는 파일(README.md, .gitignore, 린트 설정)은 덮어쓰지 않습니다.** 도구가 덮어쓰려 하면 임시 폴더에 만든 뒤 없는 파일만 옮기고, 도구가 만든 `.gitignore` 항목은 기존 파일에 합칩니다.

| 언어 | 도구 | 이어서 할 일 |
|---|---|---|
| java | Spring Initializr(start.spring.io, Gradle·Java 17) 또는 `gradle init` | `templates/lint/java/spotless.gradle`을 `build.gradle`에 붙이고 `ArchitectureTest.java`를 테스트 폴더에 넣어 패키지 이름을 맞춤 |
| python | `uv init --python <버전>` 또는 `pyproject.toml` 직접 작성 (`src/` 구조). `<버전>`은 `python --version`의 주·부 버전(예: `3.12`). 빼면 uv가 PC의 Python과 관계없이 자기 기본값(예: `>=3.13`)을 적어, 그보다 낮은 PC의 Python으로는 설치되지 않음 | 계층이 있으면 `templates/lint/python/importlinter.toml` 적용, 개발 의존성은 `requirements-dev.txt`에 `==`로 고정 |
| typescript | 용도에 맞는 공식 생성기(Vite 등) | `templates/lint/typescript/tsconfig.strict.json` 항목을 `tsconfig.json`에 합치고 ESLint·Prettier 설치 |
| dart | `flutter create --project-name <이름> .` (기존 파일은 덮어쓰지 않음) | 생성된 `analysis_options.yaml`이 우리 것으로 남았는지 확인 |
| go | `go mod init <모듈 경로>` | `cmd/`, `internal/` 구조로 시작 |

뼈대가 생기면 끝내기 전 훅이 `.agent-checks.json`의 포맷·린트·테스트를 돌립니다. 고른 도구에 맞게 명령을 설정하고(예: `uv run`, 계층 검사 `lint-imports`), 5단계에서 첫 기능과 함께 검증합니다. CI(`.github/workflows/<언어>.yml`)도 같은 도구를 쓰게 맞춥니다.

파일을 내려받거나 패키지를 설치하기 전에는 무엇을 받는지 알리고 확인을 받습니다.

## 4. 문서 채우기

`docs/exec-plans/active/0001-initial-setup.md`의 단계를 따라가며 체크합니다.

- **ADR**: 큰 설계 결정이 생기면 agent-home의 `templates/docs/adr/0001-template.md`를 새 프로젝트의 `docs/adr/0001-<제목>.md`로 복사합니다. 선택지와 채택 이유를 채운 뒤 README와 AGENTS.md에 링크합니다.
- **README**: 시작하기(설치·실행·테스트 명령)와 구조를 실제 내용으로 채웁니다.
- **AGENTS.md**: 작업별로 먼저 읽을 문서 표, README 시작하기 링크와 실제 동작 확인 방법을 채웁니다. 맨 아래 공통 규칙 부분(`agent-home:common-rules` 표시 사이)은 고치지 않습니다. `CLAUDE.md`는 `@AGENTS.md` 줄을 그대로 둡니다.
- 자리표시(`<...>`)가 남지 않게 합니다. `README.md`, `AGENTS.md`, 진행 중인 계획에 남으면 저장소 검사가 실패합니다. 아직 정할 수 없는 것은 실행 계획의 "결정과 남은 문제"로 옮깁니다.

## 5. 첫 기능과 검증

- 첫 계획의 검증 표에 대표 사용자 행동과 기대 결과를 적습니다. 그 동작을 테스트로 표현하고, 구현 전에 실행해 해당 기능이 없어서 실패하는지 확인합니다. 필요한 만큼 구현한 뒤 같은 테스트를 다시 실행해 결과를 채웁니다.
- 기능 소스와 테스트 파일 경로별로 직접 영향받는 단위·통합 테스트를 확인합니다. 해당 경로를 바꿨을 때 필요한 검사를 모두 실행하는 명령을 `.agent-checks.json`의 `tests.by_path`에 등록하고 직접 실행합니다. Java에서는 선별 명령으로도 필요한 컴파일과 포맷 검사가 수행되는지 확인합니다. 영향 범위를 확정하기 어려운 경로와 공통 코드·설정은 전체 검사로 둡니다.
- README 시작하기의 검사 중 아직 확인하지 않은 명령을 실행합니다. 같은 코드·설정·환경에서 이미 확인한 범위는 그 결과를 검증 표에 사용하고, 이후 변경은 영향받는 범위를 다시 확인합니다.
- 돌리지 못한 검사는 "미확인"으로 남기고 이유를 적습니다.

## 6. 커밋과 GitHub

- 첫 커밋은 `main`에 `chore: 프로젝트 초기 구성`으로 합니다(빈 저장소라 기준 브랜치가 없음). 커밋 본문은 공통 규칙(커밋과 PR)의 양식을 따릅니다.
- 아래 원격 설정은 GitHub 협업이 범위에 있을 때 진행합니다. 저장소 생성(공개/비공개)과 푸시는 **사용자에게 확인을 받은 뒤** 합니다.
- 저장소를 만든 직후 병합된 PR의 브랜치가 자동으로 지워지게 설정합니다. 저장소를 만들겠다는 확인에 이 설정도 포함해서 묻습니다.
  ```bash
  gh repo edit <owner>/<이름> --delete-branch-on-merge
  ```
  설정이 바뀌었는지 `gh api repos/<owner>/<이름> --jq .delete_branch_on_merge`로 확인합니다(`true`).
- 푸시한 뒤 CI(`checks`, 언어 워크플로) 결과를 확인하고 실행 계획에 적습니다.
- CI가 한 번 돈 뒤 기본 브랜치 보호를 켭니다(agent-home의 `docs/setup.md` "GitHub 저장소 규칙"). **저장소 설정을 바꾸므로 확인을 받은 뒤** 하고, 필수 검사에는 `repository`와 언어 워크플로의 작업을 함께 넣습니다. CI가 통과하면 에이전트가 병합하므로, 언어 작업이 빠지면 테스트가 실패한 PR도 병합될 수 있습니다. 비공개 저장소이고 GitHub Free라 켤 수 없으면 실행 계획의 "남은 문제"에 적습니다.

## 7. 훅 확인

**6단계의 첫 커밋 뒤에** 확인합니다. 빈 저장소에서는 첫 커밋을 허용합니다. 실행 계획의 검증 표에 확인한 도구와 각 훅의 결과를 적습니다.

1. 현재 프로젝트의 같은 훅과 설정으로 로컬 훅 테스트를 아직 확인하지 않았다면 실행합니다.
   ```bash
   python -I -m unittest discover -s scripts -p "test_agent_hooks.py"
   ```
2. 프로젝트에서 사용하는 도구로 새 프로젝트를 엽니다. Codex에서는 `/hooks`에서 두 훅을 승인합니다. 두 도구를 모두 사용하면 각각의 세션에서 아래 두 훅을 확인합니다.
3. 각 세션의 `main`에서 다음 명령을 실행하고 차단 사유가 기본 브랜치 직접 커밋인지 확인합니다. `--dry-run`이므로 커밋은 생기지 않습니다.
   ```bash
   git commit --dry-run --allow-empty -m "chore(hook): 브랜치 보호 확인"
   ```
4. 같은 세션의 작업 브랜치에서 실패하는 테스트를 잠시 두고 응답을 끝내게 해, 끝내기 전 훅이 테스트 실패를 보여 주며 막는지 확인한 뒤 되돌립니다.
5. 막히지 않으면 `python`이 PATH에 있는지, 훅 설정이 있는지 확인합니다(agent-home의 `docs/setup.md` "훅" 절과 문제 해결).

## 끝내며

운영 및 유지보수 범위를 확인하고, 검증 결과는 첫 실행 계획의 검증 표에 한 번만 적습니다. 로컬 구축·협업 설정·배포 검증 결과를 구분합니다. 범위 밖은 이유와 함께 `해당 없음`, 범위 안에서 보류한 확인은 `미확인`으로 적습니다. 산출물은 최종 커밋·검증 결과·담당 문서로 연결합니다. 완료 조건을 충족하면 계획을 `docs/exec-plans/completed/`로 옮기고 `docs/exec-plans/README.md`의 링크를 완료 표로 옮깁니다. 다음 계획은 실제 작업이 생길 때 agent-home의 `templates/docs/exec-plans/plan-template.md`로 작성합니다.

만든 위치, 통과한 검사, 훅 확인 결과(또는 다음 세션에서 확인할 것), 남은 결정(실행 계획의 남은 문제)을 짧게 보고합니다.
