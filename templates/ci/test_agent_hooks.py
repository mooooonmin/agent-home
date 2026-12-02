"""agent_hooks.py 테스트. 저장소 상태와 Stop 훅은 임시 git 저장소를 만들어 확인합니다.

실행:  python3 -I -m unittest discover -s scripts -p "test_agent_hooks.py"
"""
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("agent_hooks", HERE / "agent_hooks.py")
hooks = importlib.util.module_from_spec(spec)
sys.modules["agent_hooks"] = hooks  # dataclass가 모듈을 찾을 수 있게 등록
spec.loader.exec_module(hooks)

KNOWN_REMOTE = frozenset({"origin/main", "origin/master", "origin/feat/x"})
ON_MAIN = hooks.RepoState(branch="main", has_commits=True, remote_branches=KNOWN_REMOTE)
ON_FEATURE = hooks.RepoState(branch="feat/x", has_commits=True, remote_branches=KNOWN_REMOTE)


def reason(command: str, state: hooks.RepoState) -> str | None:
    return next((r for call in hooks.git_calls(command) if (r := hooks.blocked_reason(call, state))), None)


class GitCallsTest(unittest.TestCase):
    def test_이어진_명령과_환경_변수와_C_옵션을_읽는다(self):
        calls = hooks.git_calls("cd app && GIT_TRACE=0 git -C sub commit -m '메시지' ; ls | git push origin x")
        self.assertEqual([(c.directory, c.subcommand) for c in calls], [(os.path.join("app", "sub"), "commit"), ("app", "push")])

    def test_heredoc_본문의_명령은_무시한다(self):
        command = "git commit -F - <<'EOF'\n제목\n\ngit push origin main 은 하지 않음\nEOF"
        self.assertEqual([c.subcommand for c in hooks.git_calls(command)], ["commit"])

    def test_heredoc_뒤에_오는_명령은_읽는다(self):
        command = "git commit -F - <<'EOF'\n제목\nEOF\ngit push origin main"
        self.assertEqual([c.subcommand for c in hooks.git_calls(command)], ["commit", "push"])

    def test_here_string은_heredoc으로_보지_않는다(self):
        command = "cat <<< EOF\ngit push origin main"
        self.assertEqual([c.subcommand for c in hooks.git_calls(command)], ["push"])

    def test_따옴표_안의_구분자와_줄바꿈은_나누지_않는다(self):
        calls = hooks.git_calls('git commit -m "a && b\ngit push origin main"')
        self.assertEqual([c.subcommand for c in calls], ["commit"])

    def test_cd와_여러_C_옵션을_따라간다(self):
        calls = hooks.git_calls("cd ../other && git -C repos -C app commit -m x")
        self.assertEqual(calls[0].directory, os.path.join("../other", "repos", "app"))

    def test_sh_c와_명령_치환_안의_git도_읽는다(self):
        for command in ('bash -c "git status && git push origin main"', "echo $(git push origin main)"):
            with self.subTest(command=command):
                self.assertIn("push", [c.subcommand for c in hooks.git_calls(command)])


class BlockedReasonTest(unittest.TestCase):
    def test_main에서_커밋하면_막는다(self):
        self.assertIsNotNone(reason("git commit -m x", ON_MAIN))

    def test_첫_커밋은_main이라도_허용한다(self):
        self.assertIsNone(reason("git commit -m init", hooks.RepoState(branch="main", has_commits=False)))

    def test_작업_브랜치의_커밋과_푸시는_허용한다(self):
        self.assertIsNone(reason("git commit -m x && git push -u origin feat/x", ON_FEATURE))

    def test_main으로_가는_푸시를_막는다(self):
        for command in (
            "git push origin main", "git push origin HEAD:main", "git push origin +feat/x:refs/heads/master",
            "git push --all origin", "git push --set-upstream origin main",
        ):
            with self.subTest(command=command):
                self.assertIsNotNone(reason(command, ON_FEATURE))

    def test_main에서_대상_없이_푸시하면_막는다(self):
        self.assertIsNotNone(reason("git push", ON_MAIN))
        self.assertIsNotNone(reason("git push origin HEAD", ON_MAIN))

    def test_원격_브랜치를_모르는_새_저장소의_첫_푸시는_허용한다(self):
        new_repo = hooks.RepoState(branch="main", has_commits=True)
        self.assertIsNone(reason("git push -u origin main", new_repo))

    def test_main을_받지_않은_clone이나_주소로_푸시해도_막는다(self):
        single_branch = hooks.RepoState(branch="feat/x", has_commits=True, remote_branches=frozenset({"origin/feat/x"}))
        self.assertIsNotNone(reason("git push origin HEAD:main", single_branch))
        self.assertIsNotNone(reason("git push https://github.com/me/repo.git main", ON_FEATURE))

    def test_옵션_값은_대상으로_보지_않는다(self):
        self.assertIsNone(reason("git push -o main origin feat/x", ON_FEATURE))


class TempGitRepo:
    def __enter__(self):
        self._dir = tempfile.TemporaryDirectory()
        self.root = Path(self._dir.name)
        self.git("init", "-q", "-b", "main")
        return self

    def __exit__(self, *exc):
        self._dir.cleanup()

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.com", *args],
                       cwd=self.root, check=True, capture_output=True)

    def commit(self, name="README.md"):
        (self.root / name).write_text("# 시험\n", encoding="utf-8")
        self.git("add", name)
        self.git("commit", "-q", "-m", "init")

    def changed_files(self):
        return hooks.changed_files(self.root, hooks.local_base(self.root))


def run_main(argv, payload) -> tuple[int, str]:
    stderr = io.StringIO()
    with mock.patch("sys.stdin", io.StringIO(json.dumps(payload))), contextlib.redirect_stderr(stderr):
        return hooks.main(argv), stderr.getvalue()


class RepoHookTest(unittest.TestCase):
    def test_stop_로컬_작업_브랜치에서_변경이_생겨야_저장소_검사를_실행한다(self):
        with TempGitRepo() as repo:
            (repo.root / "check.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
            repo.git("add", "check.py")
            repo.git("commit", "-qm", "init")
            repo.git("switch", "-qc", "feature")
            payload = {"cwd": str(repo.root)}
            self.assertEqual(run_main(["stop", "check.py"], payload)[0], hooks.EXIT_ALLOW)
            repo.git("commit", "--allow-empty", "-qm", "bad")
            self.assertEqual(run_main(["stop", "check.py"], payload)[0], hooks.EXIT_BLOCK)
            repo.commit("README.md")
            self.assertEqual(run_main(["stop", "check.py"], payload)[0], hooks.EXIT_BLOCK)

    def test_저장소_상태를_읽는다(self):
        with TempGitRepo() as repo:
            self.assertEqual(hooks.read_repo_state(repo.root), hooks.RepoState(branch="main", has_commits=False))
            repo.commit()
            self.assertEqual(hooks.read_repo_state(repo.root), hooks.RepoState(branch="main", has_commits=True))

    def test_pre_bash는_막을_때_종료_코드_2와_이유를_낸다(self):
        with TempGitRepo() as repo:
            repo.commit()
            payload = {"tool_name": "Bash", "tool_input": {"command": "git commit -m x"}, "cwd": str(repo.root)}
            code, message = run_main(["pre-bash"], payload)
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("main", message)

    def test_JSON이_아닌_입력은_막지_않는다(self):
        with mock.patch("sys.stdin", io.StringIO("not json")):
            self.assertEqual(hooks.main(["pre-bash"]), hooks.EXIT_ALLOW)

    def test_stop은_바뀐_파일이_있고_검사가_실패하면_막는다(self):
        with TempGitRepo() as repo:
            repo.commit()
            (repo.root / "check.py").write_text("import sys\nprint('문제 1개')\nsys.exit(1)\n", encoding="utf-8")
            code, message = run_main(["stop", "check.py"], {"cwd": str(repo.root)})
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("문제 1개", message)

    def test_stop은_이미_한_번_막았으면_다시_막지_않는다(self):
        with TempGitRepo() as repo:
            (repo.root / "check.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
            code, _ = run_main(["stop", "check.py"], {"cwd": str(repo.root), "stop_hook_active": True})
            self.assertEqual(code, hooks.EXIT_ALLOW)

    def test_stop은_커밋했지만_올리지_않은_변경도_검사한다(self):
        with TempGitRepo() as repo:
            (repo.root / "check.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
            repo.git("add", "check.py")
            repo.git("commit", "-q", "-m", "검사 추가")
            self.assertEqual(run_main(["stop", "check.py"], {"cwd": str(repo.root)})[0], hooks.EXIT_BLOCK)

    def test_stop은_바뀐_것도_올리지_않은_커밋도_없거나_검사_도구가_없으면_넘어간다(self):
        with TempGitRepo() as repo:
            (repo.root / "check.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
            repo.git("add", "check.py")
            repo.git("commit", "-q", "-m", "검사 추가")
            repo.git("update-ref", "refs/remotes/origin/main", "HEAD")  # 푸시한 것처럼
            self.assertEqual(run_main(["stop", "check.py"], {"cwd": str(repo.root)})[0], hooks.EXIT_ALLOW)
            (repo.root / "new.txt").write_text("바뀜\n", encoding="utf-8")
            self.assertEqual(run_main(["stop", "missing.py"], {"cwd": str(repo.root)})[0], hooks.EXIT_ALLOW)


class ProjectChecksHookTest(unittest.TestCase):
    """끝내기 전에 .agent-checks.json의 언어 검사·테스트를 돌리는지 확인합니다."""

    def configure(self, repo, *commands, requires="app.toml", tests=None):
        config = {"requires": requires, "commands": [list(command) for command in commands]}
        if tests is not None:
            config["tests"] = tests
        (repo.root / hooks.PROJECT_CHECKS_FILE).write_text(json.dumps(config), encoding="utf-8")
        (repo.root / "app.toml").write_text("", encoding="utf-8")

    def stop(self, repo) -> tuple[int, str]:
        (repo.root / "check.py").write_text("", encoding="utf-8")  # 통과하는 저장소 검사
        return run_main(["stop", "check.py"], {"cwd": str(repo.root)})

    def test_로컬_작업_브랜치는_기준_커밋을_제외하고_미커밋과_커밋_변경을_모은다(self):
        with TempGitRepo() as repo:
            repo.commit("setup.py")
            repo.git("tag", "main")
            self.assertEqual(repo.changed_files(), {"setup.py"})
            repo.git("switch", "-qc", "feature")
            repo.commit("view.html")
            (repo.root / "api.py").touch()
            self.assertEqual(repo.changed_files(), {"view.html", "api.py"})
            repo.git("switch", "-q", "main")
            repo.commit("base.py")
            repo.git("switch", "-q", "feature")
            repo.git("merge", "-q", "--no-edit", "refs/heads/main")
            self.assertEqual(repo.changed_files(), {"view.html", "api.py"})
            repo.git("remote", "add", "origin", str(repo.root.parent / "unused.git"))
            self.assertEqual(repo.changed_files(), {"setup.py", "base.py", "view.html", "api.py"})

    def test_테스트가_실패하면_명령과_출력을_보여_주고_막는다(self):
        with TempGitRepo() as repo:
            self.configure(repo, [sys.executable, "-c", "print('1 failed'); raise SystemExit(1)"])
            code, message = self.stop(repo)
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("1 failed", message)

    def test_모두_통과하면_막지_않는다(self):
        with TempGitRepo() as repo:
            self.configure(repo, [sys.executable, "-c", "pass"])
            self.assertEqual(self.stop(repo), (hooks.EXIT_ALLOW, ""))

    def test_변경한_경로가_모두_등록되어야_해당_테스트만_실행한다(self):
        with TempGitRepo() as repo:
            def marker(name):
                return [sys.executable, "-c", f"print('{name}'); raise SystemExit(1)"]

            cases = {"one.py": marker("one"), "two.py": marker("two"), "again.py": marker("one")}
            self.configure(repo, marker("lint"), tests={"full": marker("full"), "by_path": cases})
            (repo.root / "check.py").touch()
            (repo.root / "one.py").touch()
            repo.git("add", "-A")
            repo.git("commit", "-qm", "init")
            repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
            (repo.root / "two.py").touch()
            repo.git("add", "two.py")
            repo.git("commit", "-qm", "add two")
            (repo.root / "again.py").touch()
            (repo.root / "CHANGELOG.md").touch()
            (repo.root / "one.py").write_text("changed", encoding="utf-8")
            code, output = self.stop(repo)
            self.assertEqual(code, hooks.EXIT_BLOCK)
            for name in ("lint", "one", "two"):
                self.assertEqual(output.count(f"print('{name}')"), 1)
            self.assertNotIn("print('full')", output)

            (repo.root / "shared.py").touch()
            output = self.stop(repo)[1]
            self.assertIn("print('full')", output)
            self.assertNotIn("print('two')", output)
            (repo.root / "shared.py").unlink()
            repo.git("rm", "-f", "one.py")
            self.assertIn("print('full')", self.stop(repo)[1])

    def test_공통_명령이_없이_전체_테스트만_등록할_수_있다(self):
        with TempGitRepo() as repo:
            self.configure(repo, tests={"full": [sys.executable, "-c", "raise SystemExit(3)"], "by_path": {}})
            self.assertIn("종료 코드 3", self.stop(repo)[1])

    def test_이름을_바꾼_파일은_이전_경로까지_포함한다(self):
        with TempGitRepo() as repo:
            repo.commit("shared.py")
            repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
            repo.git("mv", "shared.py", "new.py")
            self.assertEqual(repo.changed_files(), {"shared.py", "new.py"})
            repo.git("commit", "-qm", "rename")
            self.assertEqual(repo.changed_files(), {"shared.py", "new.py"})

    def test_첫_커밋_전에도_스테이징과_미추적_파일을_읽는다(self):
        with TempGitRepo() as repo:
            (repo.root / " first.py").touch()
            repo.git("add", " first.py")
            (repo.root / "second.py").touch()
            self.assertEqual(repo.changed_files(), {" first.py", "second.py"})

    def test_경로_조회를_일부만_성공하면_전체_테스트를_실행한다(self):
        with TempGitRepo() as repo:
            repo.commit()
            self.configure(repo, tests={"full": [sys.executable, "-c", "raise SystemExit(4)"], "by_path": {}})
            with mock.patch.object(hooks, "git_output", side_effect=["readme.md\0", None]):
                paths = hooks.changed_files(repo.root, None)
            self.assertIsNone(paths)
            with mock.patch.object(hooks, "changed_files", return_value=paths):
                self.assertIn("종료 코드 4", self.stop(repo)[1])

    def test_저장소_검사와_언어_검사의_실패를_함께_알린다(self):
        with TempGitRepo() as repo:
            self.configure(repo, [sys.executable, "-c", "print('lang-failed'); raise SystemExit(1)"])
            (repo.root / "check.py").write_text("print('repo-failed')\nraise SystemExit(1)\n", encoding="utf-8")
            code, message = run_main(["stop", "check.py"], {"cwd": str(repo.root)})
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("repo-failed", message)
            self.assertIn("lang-failed", message)

    def test_뼈대_파일이_아직_없으면_돌리지_않는다(self):
        with TempGitRepo() as repo:
            self.configure(repo, [sys.executable, "-c", "raise SystemExit(1)"], requires="missing.toml")
            self.assertEqual(self.stop(repo)[0], hooks.EXIT_ALLOW)

    def test_기존_뼈대_파일을_삭제하거나_이름을_바꾸면_전체_검사를_실행한다(self):
        with TempGitRepo() as repo:
            self.configure(repo, ["missing-linter-for-test"],
                           tests={"full": [sys.executable, "-c", "raise SystemExit(4)"], "by_path": {}})
            (repo.root / "check.py").touch()
            repo.git("add", "-A")
            repo.git("commit", "-qm", "init")
            repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
            (repo.root / "app.toml").unlink()
            self.assertIn("종료 코드 4", self.stop(repo)[1])
            repo.git("restore", "app.toml")
            repo.git("mv", "app.toml", "new.toml")
            repo.git("commit", "-qm", "rename")
            code, output = self.stop(repo)
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("미확인", output)
            self.assertIn("종료 코드 4", output)

    def test_문서만_바뀌었으면_돌리지_않는다(self):
        with TempGitRepo() as repo:
            self.configure(repo, [sys.executable, "-c", "raise SystemExit(1)"])
            (repo.root / "check.py").write_text("", encoding="utf-8")
            repo.git("add", "-A")
            repo.git("commit", "-q", "-m", "init")
            repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
            (repo.root / "한글 문서.md").write_text("# 문서\n", encoding="utf-8")
            self.assertEqual(self.stop(repo)[0], hooks.EXIT_ALLOW)

    def test_등록한_Markdown을_바꾸면_해당_테스트만_실행한다(self):
        with TempGitRepo() as repo:
            self.configure(repo, tests={
                "full": [sys.executable, "-c", "raise SystemExit(3)"],
                "by_path": {"screen.md": [sys.executable, "-c", "raise SystemExit(7)"]},
            })
            (repo.root / "check.py").touch()
            (repo.root / "screen.md").touch()
            repo.git("add", "-A")
            repo.git("commit", "-qm", "init")
            repo.git("switch", "-qc", "feature")
            (repo.root / "screen.md").write_text("# 화면\n", encoding="utf-8")
            code, message = self.stop(repo)
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("종료 코드 7", message)
            self.assertNotIn("종료 코드 3", message)

    def test_커밋했지만_올리지_않은_코드도_돌린다(self):
        with TempGitRepo() as repo:
            self.configure(repo, [sys.executable, "-c", "raise SystemExit(1)"])
            (repo.root / "check.py").write_text("", encoding="utf-8")
            repo.git("add", "-A")
            repo.git("commit", "-q", "-m", "init")
            self.assertEqual(self.stop(repo)[0], hooks.EXIT_BLOCK)

    def test_도구가_없으면_통과로_치지_않고_미확인으로_알리게_한다(self):
        with TempGitRepo() as repo:
            self.configure(repo, ["no-such-tool-for-test"])
            code, message = self.stop(repo)
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("no-such-tool-for-test", message)
            self.assertIn("미확인", message)

    def test_제한_시간을_넘으면_끊고_알린다(self):
        with TempGitRepo() as repo, mock.patch.object(hooks, "PROJECT_CHECKS_TIMEOUT_SECONDS", 1):
            self.configure(
                repo, [sys.executable, "-c", "import time; time.sleep(30)"],
                [sys.executable, "-c", "open('second-ran', 'w').close()"],
            )
            code, message = self.stop(repo)
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertEqual(message.count("미확인"), 2)
            self.assertFalse((repo.root / "second-ran").exists())  # 제한 시간 뒤에는 시작하지 않음

    def test_설정을_읽을_수_없으면_조용히_넘어가지_않는다(self):
        with TempGitRepo() as repo:
            for text in ("{", "[]", '{"requires": "a", "commands": "pytest"}', '{"requires": "a", "commands": [[]]}',
                         '{"requires": "a", "commands": [], "tests": {"by_path": {}}}',
                         '{"requires": "a", "commands": [], "tests": {"full": ["x"], "by_path": {"a": []}}}'):
                with self.subTest(text=text):
                    (repo.root / hooks.PROJECT_CHECKS_FILE).write_text(text, encoding="utf-8")
                    code, message = self.stop(repo)
                    self.assertEqual(code, hooks.EXIT_BLOCK)
                    self.assertIn(hooks.PROJECT_CHECKS_FILE, message)

    def test_BOM이_붙은_설정도_읽는다(self):
        with TempGitRepo() as repo:
            text = '{"requires": "a", "commands": [["x"]]}'
            (repo.root / hooks.PROJECT_CHECKS_FILE).write_text(text, encoding="utf-8-sig")
            self.assertEqual(hooks.load_project_checks(repo.root).commands, (("x",),))

    def test_프로젝트_가상환경의_도구를_먼저_쓴다(self):
        with TempGitRepo() as repo:
            folder = repo.root / ".venv" / ("Scripts" if os.name == "nt" else "bin")
            folder.mkdir(parents=True)
            tool = folder / ("mytool.bat" if os.name == "nt" else "mytool")
            tool.write_text("@exit 3\n" if os.name == "nt" else "#!/bin/sh\nexit 3\n", encoding="utf-8")
            tool.chmod(0o755)
            self.configure(repo, ["mytool"])
            code, message = self.stop(repo)
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("종료 코드 3", message)

    def test_저장소_안의_래퍼_스크립트를_찾는다(self):
        with TempGitRepo() as repo:
            wrapper = repo.root / ("gradlew.bat" if os.name == "nt" else "gradlew")
            wrapper.write_text("@exit 4\n" if os.name == "nt" else "#!/bin/sh\nexit 4\n", encoding="utf-8")
            wrapper.chmod(0o755)
            self.configure(repo, ["./gradlew", "build"])
            self.assertIn("종료 코드 4", self.stop(repo)[1])


class CommitTitleHookTest(unittest.TestCase):
    """같은 폴더의 repo_checks.py로 커밋 제목을 검사합니다."""

    def pre_bash(self, repo, command):
        payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(repo.root)}
        return run_main(["pre-bash"], payload)

    def test_명령에_적힌_커밋_제목을_읽는다(self):
        cases = {
            ("-m", "docs: 안내 추가"): "docs: 안내 추가",
            ("-am", "fix: x"): "fix: x",
            ("--message=feat: y",): "feat: y",
            ("-mchore: z",): "chore: z",
            ("-m", "$(cat <<'EOF'"): None,
            ("-F", "msg.txt"): None,
        }
        for args, expected in cases.items():
            with self.subTest(args=args):
                self.assertEqual(hooks.commit_message(args), expected)

    def test_작업_브랜치에서_형식이_틀린_제목으로_커밋하면_막는다(self):
        with TempGitRepo() as repo:
            repo.commit()
            repo.git("checkout", "-q", "-b", "work")
            code, message = self.pre_bash(repo, 'git add -A && git commit -m "Update README.md"')
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("Update README.md", message)
            self.assertEqual(self.pre_bash(repo, 'git commit -m "docs: README 추가"')[0], hooks.EXIT_ALLOW)

    def test_푸시_전에_올리지_않은_커밋의_제목을_검사한다(self):
        with TempGitRepo() as repo:
            repo.commit()  # 제목 "init"
            repo.git("update-ref", "refs/remotes/origin/main", "HEAD")  # 이미 올린 커밋
            repo.git("checkout", "-q", "-b", "work")
            self.assertEqual(self.pre_bash(repo, "git push -u origin work")[0], hooks.EXIT_ALLOW)
            repo.git("commit", "-q", "--allow-empty", "-m", "wip")
            code, message = self.pre_bash(repo, "git push -u origin work")
            self.assertEqual(code, hooks.EXIT_BLOCK)
            self.assertIn("wip", message)


if __name__ == "__main__":
    unittest.main()
