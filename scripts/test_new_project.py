"""new_project.py 테스트. 실제 agent-home 템플릿으로 임시 폴더에 프로젝트를 만들고,
만들어진 프로젝트에서 저장소 검사가 통과하는지 확인합니다. 규칙·템플릿을 고친 뒤 새 프로젝트가 깨지지 않게 하는 안전장치입니다.

실행:  python -I -m unittest discover -s scripts -p "test_*.py"
"""
import contextlib
import dataclasses
import importlib.util
import io
import json
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("new_project", HERE / "new_project.py")
new_project = importlib.util.module_from_spec(spec)
sys.modules["new_project"] = new_project  # dataclass가 모듈을 찾을 수 있게 등록
spec.loader.exec_module(new_project)

SOURCE = new_project.SOURCE_ROOT
TODAY = "2026-01-02"
# AGENTS.md 한도(200줄) 안에서 자리표시를 실제 내용으로 채울 여유 20줄을 남깁니다.
MAX_GENERATED_AGENTS_LINES = 180


def request_for(parent: Path, language: str, translation: bool = False) -> "new_project.ProjectRequest":
    return new_project.ProjectRequest("demo-app", language, "시험용 앱", translation, parent / "demo-app")


def run_in(project: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", *args], cwd=project, capture_output=True, text=True, encoding="utf-8")


def load_from(project: Path, name: str):
    spec = importlib.util.spec_from_file_location(f"project_{name}", project / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclass가 모듈을 찾을 수 있게 등록
    spec.loader.exec_module(module)
    return module


def project_errors(project: Path) -> list[str]:
    return load_from(project, "repo_checks").run_all(project, [])


class NewProjectTest(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.parent = Path(self._dir.name)

    def tearDown(self):
        self._dir.cleanup()

    def test_미리보기는_아무것도_만들지_않고_실제로_만들_파일과_같다(self):
        request = request_for(self.parent, "python")
        planned = {c.path for c in new_project.preview(SOURCE, request, TODAY).changes}
        self.assertFalse(request.target.exists())
        created = {c.path for c in new_project.create(SOURCE, request, TODAY).changes}
        self.assertEqual(planned, created)

    def test_모든_언어와_번역_조합에서_만든_프로젝트가_검사를_통과하고_저장소_안내를_채울_여유가_있다(self):
        for language in sorted(new_project.LANGUAGE_SETUPS):
            for translation in (False, True):
                with self.subTest(language=language, translation=translation):
                    parent = self.parent / f"{language}-{translation}"
                    parent.mkdir()
                    request = request_for(parent, language, translation)
                    plan = new_project.create(SOURCE, request, TODAY)
                    self.assertEqual(plan.warnings, [])
                    # 갓 만든 프로젝트에 남는 문제는 채워야 할 자리표시뿐이어야 합니다.
                    problems = [e for e in project_errors(request.target) if "자리표시" not in e]
                    self.assertEqual(problems, [])
                    lines = (request.target / "AGENTS.md").read_text(encoding="utf-8").count("\n")
                    self.assertLessEqual(lines, MAX_GENERATED_AGENTS_LINES)

    def test_공통_규칙의_커밋_type_목록과_검사의_목록이_같다(self):
        request = request_for(self.parent, "python")
        new_project.create(SOURCE, request, TODAY)
        agents = (request.target / "AGENTS.md").read_text(encoding="utf-8")
        line = next(line for line in agents.splitlines() if "type은 `" in line)
        listed = re.findall(r"`([a-z]+)`", line.split("type은", 1)[1].split("이고", 1)[0])
        self.assertEqual(tuple(listed), load_from(request.target, "repo_checks").COMMIT_TYPES)

    def test_번역_확인표는_번역_프로젝트의_공통_PR_양식_뒤에만_붙는다(self):
        path = ".github/pull_request_template.md"
        common = (SOURCE / path).read_text(encoding="utf-8")
        checklist = (SOURCE / "templates/translation-repo/pr-checklist.md").read_text(encoding="utf-8")
        self.assertNotIn("## 번역 확인", common)
        self.assertIn("## 번역 확인", checklist)
        for translation, expected in ((False, common), (True, common + "\n" + checklist)):
            with self.subTest(translation=translation):
                request = request_for(self.parent / str(translation), "python", translation)
                new_project.create(SOURCE, request, TODAY)
                self.assertEqual((request.target / path).read_text(encoding="utf-8"), expected)

    def test_기존_프로젝트_갱신은_미리보기대로_공통_파일만_바꾼다(self):
        request = request_for(self.parent, "python")
        new_project.create(SOURCE, request, TODAY)
        target = request.target
        sync = new_project.sync_rules
        agents = target / "AGENTS.md"
        local_guide = "# 프로젝트 전용 명령\n\n"
        old_block = f"{sync.BLOCK_START}\n예전 규칙\n{sync.BLOCK_END}\n"
        agents.write_text(local_guide + old_block, encoding="utf-8")
        old_files = [".claude/rules/code.md", "scripts/agent_hooks.py", ".agent-home-version"]
        for rel in old_files:
            (target / rel).write_text("old\n", encoding="utf-8")
        for rel in ("README.md", ".github/pull_request_template.md", ".github/workflows/checks.yml"):
            with (target / rel).open("a", encoding="utf-8") as stream:
                stream.write("\n# 프로젝트 전용 설정\n")
        for rel in (".claude/settings.json", ".codex/hooks.json", ".agent-checks.json"):
            path = target / rel
            config = json.loads(path.read_text(encoding="utf-8"))
            if rel == ".agent-checks.json":
                config["tests"]["by_path"]["tests/test_total.py"] = ["python", "-m", "pytest", "tests/test_total.py"]
            else:
                config["hooks"]["Stop"][0]["hooks"][0]["timeout"] = 900
            path.write_text(json.dumps(config, indent=4), encoding="utf-8")

        def snapshot():
            return {p: p.read_bytes() for p in target.rglob("*") if ".git" not in p.parts and p.is_file()}

        before = snapshot()
        preview = sync.plan_project(SOURCE, target, set())
        self.assertEqual(snapshot(), before)
        self.assertEqual({c.path for c in preview.changes}, {agents, *(target / rel for rel in old_files)})
        sync.apply(sync.plan_project(SOURCE, target, set()))
        self.assertEqual(snapshot(), {**before, **{c.path: c.content for c in preview.changes}})
        block = sync.extract_block((SOURCE / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(agents.read_text(encoding="utf-8"), local_guide + block + "\n")
        self.assertEqual((target / "scripts/agent_hooks.py").read_bytes(), (SOURCE / "templates/ci/agent_hooks.py").read_bytes())
        self.assertEqual(sync.plan_project(SOURCE, target, set()).changes, [])

    def test_채워야_할_자리표시를_검사가_하나도_놓치지_않는다(self):
        for translation in (False, True):
            request = request_for(self.parent / str(translation), "python", translation)
            request = dataclasses.replace(request, description=new_project.DESCRIPTION_PLACEHOLDER)
            new_project.create(SOURCE, request, TODAY)
            checks = load_from(request.target, "repo_checks")
            expected = set()
            for rel in ("AGENTS.md", "README.md", "docs/exec-plans/active/0001-initial-setup.md"):
                text = (request.target / rel).read_text(encoding="utf-8").split(new_project.sync_rules.BLOCK_START)[0]
                expected |= set(re.findall(r"<[^<>\n]*[가-힣][^<>\n]*>", text))
            self.assertTrue(expected)
            self.assertLessEqual(expected, set(checks.TEMPLATE_PLACEHOLDERS))

    def test_모든_언어에_끝내기_전_검사가_들어가고_훅이_읽을_수_있다(self):
        for language in sorted(new_project.LANGUAGE_SETUPS):
            with self.subTest(language=language):
                parent = self.parent / language
                parent.mkdir()
                request = request_for(parent, language)
                new_project.create(SOURCE, request, TODAY)
                checks = load_from(request.target, "agent_hooks").load_project_checks(request.target)
                setup = new_project.LANGUAGE_SETUPS[language]
                self.assertEqual(checks.commands, setup.checks)
                self.assertEqual(checks.full_test, setup.full_test)

    def test_복사한_검사_도구와_문서를_프로젝트_포매터와_린터에서_뺀다(self):
        ruff = tomllib.loads((SOURCE / "templates/lint/python/ruff.toml").read_text(encoding="utf-8"))
        synced = {f"scripts/{name}" for name in new_project.sync_rules.CHECK_SCRIPTS}
        self.assertEqual(synced, set(ruff["extend-exclude"]))
        ignored = (SOURCE / "templates/lint/typescript/.prettierignore").read_text(encoding="utf-8").split()
        for pattern in ("*.md", ".claude/", ".agents/", ".codex/", ".github/"):
            self.assertIn(pattern, ignored)

    def test_만든_프로젝트의_검사_도구와_훅_테스트가_통과한다(self):
        request = request_for(self.parent, "typescript")
        new_project.create(SOURCE, request, TODAY)
        for pattern in ("test_checks.py", "test_agent_hooks.py"):
            result = run_in(request.target, "-m", "unittest", "discover", "-s", "scripts", "-p", pattern)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_저장소_안내에_이름_설명_명령이_채워지고_공통_규칙이_붙는다(self):
        request = request_for(self.parent, "go")
        new_project.create(SOURCE, request, TODAY)
        agents = (request.target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertTrue(agents.startswith("# demo-app\n\n시험용 앱\n"))
        readme = (request.target / "README.md").read_text(encoding="utf-8")
        self.assertIn("go test -race ./...", readme)
        self.assertNotIn("go test -race ./...", agents)
        self.assertIn("README.md#시작하기", agents)
        self.assertIn(new_project.sync_rules.BLOCK_START, agents)
        for placeholder in ("<저장소 이름>", new_project.DESCRIPTION_PLACEHOLDER, "<테스트>", "번역 저장소라면"):
            self.assertNotIn(placeholder, agents)
        self.assertEqual(
            subprocess.run(["git", "symbolic-ref", "--short", "HEAD"], cwd=request.target,
                           capture_output=True, text=True).stdout.strip(),
            "main",
        )

    def test_번역_저장소에는_번역_규칙과_스킬을_넣는다(self):
        request = request_for(self.parent, "python", translation=True)
        new_project.create(SOURCE, request, TODAY)
        for rel in ("TRANSLATION.md", ".claude/rules/translation.md", ".agents/skills/translate-chapter/SKILL.md"):
            self.assertTrue((request.target / rel).is_file(), rel)
        self.assertIn("번역 저장소라면", (request.target / "AGENTS.md").read_text(encoding="utf-8"))

    def test_실행_계획_목록은_템플릿을_채워_만든다(self):
        request = request_for(self.parent, "python")
        new_project.create(SOURCE, request, TODAY)
        text = (request.target / "docs/exec-plans/README.md").read_text(encoding="utf-8")
        self.assertIn(f"| [초기 구축](active/0001-initial-setup.md) | 뼈대, 검사, 문서를 갖춘 첫 동작 버전 | {TODAY} |", text)
        self.assertNotIn("<제목>", text)
        plan = (request.target / "docs/exec-plans/active/0001-initial-setup.md").read_text(encoding="utf-8")
        stages = re.findall(r"^- \[ \] \d+\. \*\*(.+?)\*\*", plan, re.MULTILINE)
        self.assertEqual(stages, ["분석", "설계", "구현", "테스트", "운영 및 유지보수", "산출물 관리"])
        criteria = plan.split("## 완료 조건", 1)[1].split("## 검증", 1)[0]
        for label in ("로컬 구축", "협업 설정", "배포 검증", "해당 없음", "미확인"):
            self.assertIn(label, criteria)
        for rel in ("docs/adr", "docs/exec-plans/plan-template.md", "docs/exec-plans/completed",
                    "docs/exec-plans/tech-debt-tracker.md"):
            self.assertFalse((request.target / rel).exists(), rel)

    def test_템플릿_모양이_바뀌면_멈춘다(self):
        with self.assertRaises(ValueError):
            new_project.fill("# 바뀐 템플릿\n", {"<제목>": "초기 구축"})

    def test_비어_있지_않은_폴더에는_만들지_않는다(self):
        request = request_for(self.parent, "python")
        request.target.mkdir()
        (request.target / "keep.txt").write_text("기존 파일\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            new_project.create(SOURCE, request, TODAY)

    def test_잘못된_이름은_거절한다(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            new_project.parse_request(["--name", "../escape", "--language", "python"])


if __name__ == "__main__":
    unittest.main()
