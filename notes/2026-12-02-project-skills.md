# 신규 프로젝트에 참고할 공개 스킬과 줄일 기본 설정

신규 프로젝트에는 분석·설계·구현·테스트·운영 및 유지보수·산출물 관리의 완료 기준을 남기고, 기술별 점검과 운영 문서의 깊이는 프로젝트 성격에 맞춰 선택하는 방안을 제안합니다. 비교 기준은 agent-home 커밋 `0473fba`입니다.

## 참고할 스킬

| 영역 | 원저자 구현에서 확인한 내용 | 적용 제안 |
|---|---|---|
| 분석·설계 | [obra의 brainstorming](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/brainstorming/SKILL.md)은 주어진 명세와 코드를 먼저 살피고, 미결정 사항을 질문하고, 설계 대안을 비교합니다. | 첫 실행 계획에 사용자 행동과 기대 결과를 한 줄로 적습니다. 외부 규격이나 되돌리기 어려운 선택이 있을 때 관련 문서와 선택 근거를 연결합니다. |
| 프론트엔드 | [Vercel의 React 성능 스킬](https://github.com/vercel-labs/agent-skills/blob/805687f34e8c10b420e3d11335a0ca2c3c90d992/skills/react-best-practices/SKILL.md)은 데이터 요청의 연쇄 대기와 번들 크기를 우선 점검합니다. | React·Next.js를 선택한 프로젝트에서 주요 화면의 요청 순서나 초기 전송량을 확인하고 변경 전후를 비교합니다. |
| 백엔드 데이터 계층 | [Supabase의 Postgres 스킬](https://github.com/supabase/agent-skills/blob/32912161e2732c3e5001c6811a76c1f8308ed0da/skills/supabase-postgres-best-practices/SKILL.md)은 느린 쿼리, 실행 계획, 연결 고갈과 잠금 문제를 다룹니다. | PostgreSQL을 쓰고 DB 병목이 의심될 때 대표 요청과 쿼리 실행 계획을 연결합니다. 다른 DB나 외부 API 지연은 해당 기술의 근거를 따로 봅니다. |
| 운영·유지보수 | [wshobson의 장애 대응 스킬](https://github.com/wshobson/agents/blob/be57c0b2e3c05c528ca6132b87410b385718775f/plugins/incident-response/skills/incident-runbook-templates/SKILL.md)은 이상 감지, 완화, 복구 확인, 롤백과 연락 경로를 담습니다. | 배포형 서비스에는 정상 확인 방법·복구 방법·담당자부터 적습니다. 장애 뒤 실제로 효과가 있었던 절차를 갱신합니다. |

## 제거·축소 후보

| 대상 | 판단 근거와 제안 |
|---|---|
| 일반 PR의 번역 확인란 | [생성기](../scripts/new_project.py)가 프로젝트 종류와 무관하게 [PR 양식](../.github/pull_request_template.md)을 복사합니다. 일반 프로젝트에서 번역 표를 제거하고 번역 모드에서만 붙입니다. 변경 이유·검증·리뷰 결과는 유지합니다. |
| 두 문서에 중복되는 명령과 구조 | [README 틀](../templates/docs/README.md)과 [AGENTS 틀](../templates/AGENTS.project.md)이 설치·실행·테스트와 폴더 구조를 함께 요구합니다. README 한 곳에서 관리하고 AGENTS에는 링크와 에이전트별 동작 확인 지침을 남깁니다. 생성기의 명령 삽입과 관련 테스트도 함께 조정해야 합니다. |
| 모든 프로젝트의 첫 ADR | [초기 계획](../scripts/new_project.py)은 첫 기능 구현 전에 채택 상태의 ADR을 요구합니다. 설계 단계와 근거 기록은 유지하되, 합의할 대안이나 변경 비용이 큰 결정이 있을 때 별도 ADR을 작성합니다. |
| 일률적인 인터페이스·생성자 주입 지침 | [코딩 규칙](../.claude/rules/code.md)은 필요한 만큼만 구현하라는 원칙과 인터페이스·생성자 주입 지침을 함께 둡니다. 교체할 구현이나 분리해야 할 입출력 경계가 있는 경우로 적용 범위를 좁힙니다. |
| GitHub CI를 모든 초기 구축의 완료 조건으로 지정 | [스킬](../.agents/skills/new-project/SKILL.md)은 GitHub 생성에 사용자 확인을 요구하고 [초기 계획](../scripts/new_project.py)은 CI 통과를 완료 조건으로 둡니다. 로컬 전용은 실제 실행·테스트 결과로 완료하고, 공유 저장소는 기존 PR·CI 검사를 유지합니다. 도입하려면 [공통 PR 규칙](../AGENTS.md)에도 로컬 전용의 적용 범위를 명시해야 합니다. |

## 유지할 것과 확인 범위

[동기화 코드](../scripts/sync_rules.py)에서 일반 프로젝트에 복사하는 스킬은 `update-docs`이며 번역 모드에서 번역 스킬을 추가합니다. 조사나 이슈 기록 스킬을 원본에서 삭제해도 일반 프로젝트의 기본 구성은 줄지 않습니다. [기존 검토 기록](2026-11-03-harness-engineering-review.md)에는 훅과 세션 인계 절차를 도입한 근거가 있습니다. 이들을 제거 후보에서 제외했습니다.

공개 스킬의 문서와 로컬 생성 코드·템플릿을 대조했습니다. 스킬을 설치하거나 프로젝트에서 성능·운영 효과를 측정하지 않았습니다. 실제 사용 빈도와 시간 절감 효과는 확인할 수 없습니다.
