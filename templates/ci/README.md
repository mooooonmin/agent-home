# CI 템플릿

저장소 규칙을 로컬과 CI에서 같은 명령으로 검사합니다. 표준 라이브러리만 써서 설치할 것이 없습니다.

| 파일 | 용도 | 넣는 곳 |
|---|---|---|
| `repo_checks.py` | 생성물 커밋, 버전 고정, `latest` 태그, 충돌 표시, 셸 문법, 문서 링크, 공백 오류, 에이전트 지시 파일(`AGENTS.md` 줄 수·크기, `CLAUDE.md`의 `@AGENTS.md`, 스킬 원본과 사본 일치), 훅 스크립트 존재, `.gitattributes`·`.gitignore`의 중괄호 패턴, 채우지 않은 자리표시, 커밋 제목(기본은 아직 올리지 않은 커밋, `--commits 범위`를 주면 그 범위)을 한 번에 검사 | `scripts/` |
| `check_doc_links.py` | 문서 내부 링크·이미지·제목 앵커 검사 (`repo_checks.py`가 불러 씀) | `scripts/` |
| `test_checks.py` | 위 두 검사 도구의 테스트 | `scripts/` |
| `agent_hooks.py` | Claude Code·Codex 공통 훅: 기본 브랜치 직접 커밋·푸시 차단, 커밋·푸시 전 커밋 제목 검사(`repo_checks.py`를 불러 씀), 끝내기 전 저장소 검사와 `.agent-checks.json`의 포맷·린트·테스트 ([훅](../../docs/setup.md#훅)) | `scripts/` |
| `test_agent_hooks.py` | 훅 테스트 | `scripts/` |
| `checks.yml` | 저장소 검사 GitHub Actions. PR이면 기준 브랜치 이후 커밋의 제목도 검사 | `.github/workflows/` |
| `lang/<언어>.yml` | 언어별 빌드·포맷·린트·테스트 GitHub Actions (java, python, typescript, dart, go). 프로젝트 테스트가 하나도 없으면 실패 | `.github/workflows/` |

공유 프로젝트의 CI는 PR과 `main` 푸시마다 저장소 검사와 언어별 빌드·테스트를 실행합니다. 기본 브랜치 이름을 바꾸면 두 워크플로의 `on.push.branches`도 맞춥니다. 검사·훅 도구 자체 테스트는 해당 스크립트·테스트, 훅 설정, `.agent-checks.json`, 저장소 검사 워크플로가 바뀌었거나 기준 커밋을 읽을 수 없을 때 실행합니다.

새 프로젝트의 CI 구성은 [프로젝트 생성 스크립트](../../scripts/new_project.py)가 담당합니다. 검사·훅 스크립트와 테스트는 [동기화 스크립트](../../scripts/sync_rules.py)로 다시 반영합니다.

로컬에서 확인:

```bash
python -I scripts/repo_checks.py
python -I -m unittest discover -s scripts -p "test_checks.py"
python -I -m unittest discover -s scripts -p "test_agent_hooks.py"
```

자리표시 링크가 많은 폴더는 `--docs-exclude 폴더`로 문서 링크 검사에서만 빼고, 검사 자체가 필요 없는 폴더는 `--exclude 폴더`로 뺍니다. 검사 항목을 바꾸면 `test_checks.py`에도 테스트를 추가합니다.
