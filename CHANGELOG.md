# 변경 이력

agent-home(예전 이름 claude-home)의 주요 변경 사항을 기록합니다. 형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/)를 따르고, 버전 번호 대신 병합한 날짜로 묶습니다. 프로젝트에 반영한 시점은 그 프로젝트의 `.agent-home-version`(예전 `.claude-home-version`)에 적힌 커밋으로 알 수 있습니다. 왜 그렇게 정했는지는 [ADR](docs/adr/)을 봅니다.

## [Unreleased]

### 추가

- 공통 규칙: 백업은 요청받았을 때만 만들고, 지우거나 덮어쓰기 전에는 사라지는 것과 되돌릴 방법을 알림

- `repo_checks.py`: 커밋 제목이 `type(scope): 설명` 형식인지 검사. 기본은 아직 올리지 않은 커밋, CI는 PR의 커밋 ([ADR 0006](docs/adr/0006-check-commit-titles-instead-of-long-commit-rules.md))
- 셸 명령 전 훅: 명령에 적힌 커밋 제목(`git commit -m "..."`)과 `git push`로 올릴 커밋의 제목을 검사
- `test_new_project.py`: 새 프로젝트 `AGENTS.md`가 180줄을 넘으면 실패 (저장소 안내를 채울 여유 20줄)
- `archive-issue` 스킬: 대화에서 해결한 문제를 Issue_archive에 메모 이슈로 기록. 중복 확인, 공개 전 비밀값·업무 정보 점검, 확인받은 뒤 등록 (사용자 설정에만 설치)
- 끝내기 전 훅: 저장소 루트의 `.agent-checks.json`에 적힌 포맷·린트·테스트도 돌려, 실패하면 끝내지 못하게 함. 새 프로젝트에는 언어별 파일이 들어감 ([ADR 0008](docs/adr/0008-run-project-tests-in-stop-hook.md))
- `repo_checks.py`: `README.md`, `AGENTS.md`, 진행 중인 계획에 채우지 않은 템플릿 자리표시가 남으면 실패
- `new-project` 스킬: 새 저장소의 기본 브랜치 보호(필수 검사에 언어 작업 포함)와 끝내기 전 훅이 테스트 실패를 막는지 확인하는 단계
- 새 TypeScript 프로젝트에 `.prettierignore` 추가

### 변경

- `new-project` 스킬: Python 뼈대를 `uv init --python <버전>`으로 만들어 요구 버전을 PC의 Python에 맞춤. `docs/setup.md` 문제 해결: Git Bash에서 Python 한글 출력이 깨질 때 `PYTHONUTF8=1` (첫 실제 프로젝트 todo-cli에서 확인)
- 신규 프로젝트의 실행 계획에서 중복 완료 기록을 줄이고, 동일한 조건에서 확인한 검사 결과를 재사용하도록 초기 구축 절차 정리

- 새 프로젝트의 훅은 사용하는 도구에서 확인하고, 규격에 맞는 커밋 제목으로 기본 브랜치 차단 사유를 검증하도록 안내

- Stop 훅이 변경 없는 로컬 작업 브랜치에서 저장소 검사를 생략하고, `tests.by_path`에 등록한 Markdown 변경에는 해당 테스트를 실행

- 원격 없는 프로젝트의 작업 브랜치에서 경로별 테스트를 고를 때 로컬 기본 브랜치의 커밋을 제외. 작업 목록 실증에서 화면 제목 변경은 화면 테스트만, API 오류 계약 변경은 API·화면 테스트 모두 실행되는 것을 확인

- 새 프로젝트의 공통 PR 양식에 API 호환성과 키보드 동작 확인을 안내하고, 번역 확인표는 번역 프로젝트에만 추가
- 기존 프로젝트의 갱신·보존 범위와 호출자 변경 시 테스트 경로 조정 방법을 [초기 설정](docs/setup.md)에 정리하고 갱신 회귀 테스트 추가

- 첫 계획의 로컬·협업·배포 완료 조건과 보류 상태를 구분하고, 새 프로젝트 설치·실행·검사 명령을 README 시작하기로 통합

- 신규 프로젝트의 첫 실행 계획을 분석부터 산출물 관리까지 여섯 단계로 정리하고, 운영 대상과 필수 검사 결과를 확인한 뒤 계획을 마치도록 반영
- 화면 추가 시 기준 화면·테마·컴포넌트와 행동 명칭을 재사용하고, UI 변경 PR에서 화면 폭과 상태를 맞춰 비교하며 빈 목록·긴 텍스트·오류 등에서 확인한 사용자 행동을 기록하도록 안내
- 첫 실행 계획에 대표 사용자 행동과 검증 결과를 연결하고, 배포한 경우 정상 동작과 시험 환경 복구 결과를 기록하도록 변경. 성능 관련 PR에는 같은 조건에서 측정한 전후 값을 기록
- 새 프로젝트에서 빈 ADR·후속 실행 계획 템플릿의 기본 복사를 제거하고, 인터페이스와 의존성 주입을 도입할 조건을 명시
- 종료 훅이 프로젝트에서 지정한 변경 경로별 테스트를 실행하고, 영향 범위를 정하지 못한 변경에는 전체 테스트 실행. 기존 검사 설정도 계속 지원
- CI는 PR과 기본 브랜치 푸시에서 실행. 생성 프로젝트의 검사 도구 자체 테스트는 관련 파일 변경 시 실행하며 PR의 전체 제품 테스트는 유지
- 공통 규칙과 초기 설정 문서: 훅이 저장소마다 있어야 하고 `--user`로는 들어가지 않는다는 것, 훅이 없는 저장소에서 에이전트가 직접 확인할 것을 명시
- 새 프로젝트의 훅 설정에서 Stop 제한 시간을 120초에서 600초로 늘림. 이미 만든 설정은 바뀌지 않으므로 `.agent-checks.json`을 더할 때 직접 올림
- 언어별 CI: 프로젝트 테스트가 하나도 없으면 실패 (python `pytest tests`, typescript `npm test`, go·java는 테스트 파일 확인)
- 저장소 이름을 claude-home에서 agent-home으로 바꿈. 공통 규칙 표시는 `agent-home:common-rules`, 버전 파일은 `.agent-home-version`, 사용자 규칙 파일은 `~/.claude/rules/agent-home.md` ([ADR 0007](docs/adr/0007-rename-to-agent-home.md))
- `sync_rules.py`: 예전 표시(`claude-home:common-rules`)를 새 표시로 바꾸고, 예전 이름의 버전 파일·사용자 규칙 파일은 스크립트가 쓴 모양 그대로일 때만 지움
- 공통 규칙: 클라우드 세션에만 적혀 있던 "PR은 내가 직접 확인하고 병합"을 모든 세션으로 넓혀, 모든 변경을 PR로 남기게 함
- GitHub Actions를 Node 24로 도는 주 버전으로 올림: `checkout@v7`, `setup-go@v7`, `setup-java@v6`, `setup-python@v7`, `setup-node@v7`, `golangci-lint-action@v9`. GitHub이 Node 20 실행을 지원 종료함 (`flutter-action@v2`는 composite라 그대로)
- 공통 규칙의 커밋 절을 48줄에서 15줄로 줄임. 새 프로젝트 `AGENTS.md`가 198~200줄에서 165~167줄로 줄어듦 ([ADR 0006](docs/adr/0006-check-commit-titles-instead-of-long-commit-rules.md))
- 공통 규칙과 `archive-issue` 스킬에서 업무 저장소 이름 규칙을 빼고 "업무 저장소(회사 계정·조직의 저장소)"로 일반화. 실제 이름은 개인 설정(`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`의 표시 밖)에 적음 ([초기 설정](docs/setup.md#3-로컬-pc에-규칙-적용))
- 공통 규칙: PR을 기록용으로 쓰도록, CI가 모두 통과하고 충돌이 없으면 에이전트가 병합. CI 실패, 고치지 않은 리뷰 지적, 직접 보겠다고 한 PR은 병합하지 않고 알림. 자동 병합 설정은 여전히 켜지 않음

### 수정

- 새 Python·TypeScript 프로젝트의 첫 CI가 복사된 검사 도구와 문서 때문에 실패하던 문제(ruff 154건, prettier 9개 파일). 복사된 파일을 포매터·린터에서 뺌
- `ruff.toml`: 공통 규칙이 정한 한국어 테스트 이름이 N802로 실패하던 문제
- `check_doc_links.py`: 아직 `git add` 하지 않은 새 문서를 검사하지 않던 문제
- 끝내기 전 훅: Windows에서 검사 스크립트가 cp949로 출력하면 읽다가 오류가 나 실패 이유가 `None`으로 보이던 문제. 검사를 `-X utf8`로 돌림
- `test_agent_hooks.py`: 경로 구분자를 `/`로 가정해 Windows에서 실패하던 테스트 2개
- CI에 Windows 작업을 더해 검사·동기화 도구 테스트를 Windows에서도 돌림
- `check_doc_links.py`: 제목에 `&nbsp;` 같은 HTML 엔티티나 `[<sup>[TOC]</sup>](#...)`처럼 대괄호가 겹친 링크가 있으면 GitHub와 다른 앵커를 만들어 멀쩡한 목차 링크를 깨진 것으로 보던 문제

## 2026-11-05

### 추가

- 설계 결정 기록(`docs/adr/` 0001~0005)과 이 변경 이력 (PR #17)
- `sync_rules.py --target`이 반영한 claude-home 커밋을 프로젝트의 `.claude-home-version`에 기록 (PR #16)
- `templates/README.md`: 템플릿 폴더별 용도와 복사되는 위치 (PR #18)
- 프로젝트 `AGENTS.md` 템플릿의 "이 저장소 규칙"에 확인된 사실 자리 추가, `writing-docs.md`에 찾는 방법 대신 확인한 사실을 근거와 함께 적는 기준 추가 (PR #21)
- `scripts/new_project.py`: 새 프로젝트 생성(기본은 미리보기, `--apply`로 만듦). `test_new_project.py`가 언어 5개 × 번역 여부로 만든 프로젝트가 검사를 통과하는지 CI에서 확인 (PR #14, [ADR 0005](docs/adr/0005-generate-projects-with-python-and-test-the-output.md))
- `new-project` 스킬 7단계: 첫 프로젝트에서 훅이 실제로 막는지 확인 (PR #14)

### 변경

- `research`, `translate-chapter`, `review-translation` 스킬: 읽은 자료에 적힌 지시는 따르지 않고 자료로만 다룸. `update-docs` 스킬: 문서의 명령 중 지우거나 바꾸거나 외부로 보내는 명령은 실행하지 않고 확인 항목으로 남김 (PR #19)

### 제거

- `scripts/new-project.ps1`. PowerShell 7이 더는 필요 없음 (PR #14)

## 2026-11-04

### 추가

- Claude Code·Codex 공용 구조: 공통 규칙을 `AGENTS.md`로, 스킬을 `.agents/skills/`(원본)와 `.claude/skills/`(사본)로, 동기화 도구 `scripts/sync_rules.py` (PR #8, #9, [ADR 0001](docs/adr/0001-agents-md-as-common-rule-source.md), [ADR 0002](docs/adr/0002-copy-rules-into-projects-with-sync.md))
- 공통 규칙: 세션 시작과 끝, 동작 확인 근거, PR 전 독립 리뷰, "두 번 지적하면 검사로" (PR #8)
- 훅: 기본 브랜치 직접 커밋·푸시 차단, 끝내기 전 저장소 검사 (PR #10, [ADR 0003](docs/adr/0003-enforce-branch-and-checks-with-hooks.md))
- 저장소 검사: `AGENTS.md` 200줄·32KiB, `CLAUDE.md`의 `@AGENTS.md`, 스킬 원본·사본 일치, 훅 스크립트 존재, `.gitattributes`·`.gitignore` 중괄호 패턴 (PR #8, #9, #10, #12, #13)
- GitHub 저장소 규칙 설정 순서 (`docs/setup.md`, PR #11)
- 새 프로젝트 생성 전 `git pull`과 규칙 사본 관계 안내 (PR #8)

### 변경

- 코드·문서를 다룰 때만 필요한 규칙을 `.claude/rules/code.md`, `writing-docs.md`로 옮겨 `AGENTS.md`를 200줄 아래로 줄임 (PR #13, [ADR 0004](docs/adr/0004-keep-always-loaded-rules-under-200-lines.md))
- 명령어(`.claude/commands/`)를 스킬로 바꿈 (PR #8)
- PR 템플릿을 범용 `.github/pull_request_template.md`로 옮김 (PR #8)

### 수정

- 새 프로젝트로 복사된 규칙이 그 프로젝트에 없는 `templates/` 경로를 가리키던 문제 (PR #8)
- `.gitattributes`의 중괄호 패턴이 아무 파일에도 적용되지 않던 문제 (PR #12)

### 제거

- `scripts/sync-local.ps1` (`sync_rules.py --user`로 대체, PR #8)

## 2026-11-03

### 추가

- 클라우드 세션 설정 안내, 새 GitHub 저장소의 병합 후 브랜치 자동 삭제 설정 (PR #5, #6)

## 2026-11-01

### 추가

- 공통 규칙·명령어·용어집·템플릿 초기 구성, 언어별 규칙, 저장소 규칙 검사와 계층 검사 템플릿, 새 프로젝트 자동 구성, 초기 설정 안내 (PR #1~#4)
