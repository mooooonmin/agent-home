#!/usr/bin/env python3
"""Claude Code와 Codex가 함께 쓰는 훅입니다. 같은 폴더(보통 scripts/)에 repo_checks.py와 함께 둡니다.

  pre-bash          셸 명령을 실행하기 전: 기본 브랜치(main, master)에 바로 커밋하거나 푸시하는 명령을 막습니다.
                    앞선 cd, git -C, sh -c, $(...)를 따라가고 heredoc 본문은 건너뜁니다. 커밋이 하나도 없는 새 저장소의
                    첫 커밋과, 원격 브랜치를 하나도 모르는 새 저장소의 첫 푸시는 막지 않습니다.
                    셸 문장을 읽어 판단하는 보조 장치라 완벽하지 않습니다. GitHub 저장소 규칙으로도 기본 브랜치를 보호하세요.
                    같은 폴더에 repo_checks.py가 있으면 커밋 제목도 봅니다: `git commit -m "제목"`처럼 제목이 명령에
                    그대로 있으면 커밋 전에, `git push` 전에는 아직 올리지 않은 커밋의 제목을 검사합니다.
                    heredoc·$(...)·파일로 준 제목은 읽지 않으므로, 커밋과 푸시를 한 명령으로 하면 CI에서 잡힙니다.
  stop CHECK [...]  응답을 끝내기 전: 검사할 변경이 있거나 변경 범위를 확인할 수 없으면 `python -I CHECK ...`를
                    저장소 루트에서 돌리고, 실패하면 끝내지 않고 고치게 합니다. 이미 한 번 막았으면(stop_hook_active)
                    다시 막지 않습니다.
                    저장소 루트에 .agent-checks.json이 있으면 그 안의 포맷·린트·테스트 명령도 돌립니다. 설정의
                    requires와 tests.by_path에 지정하지 않은 문서(*.md)만
                    바뀌었거나 requires 파일(예: pyproject.toml)이 아직 없으면 건너뜁니다. 도구가 없거나 제한 시간을
                    넘기면 통과로 치지 않고 "미확인"으로 보고하게 합니다.

두 도구 모두 훅 입력(JSON)을 표준 입력으로 주고, 종료 코드 2와 표준 오류의 이유를 "막기"로 처리합니다.
훅 자체가 망가져도(입력이 JSON이 아님, git 없음) 작업을 막지 않도록 그때는 0으로 끝냅니다.
다만 .agent-checks.json을 읽을 수 없으면 검사가 조용히 꺼지지 않도록 막고 알립니다.
표준 라이브러리만 씁니다.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

PROTECTED_BRANCHES = frozenset({"main", "master"})
EXIT_ALLOW = 0
EXIT_BLOCK = 2
# heredoc 시작(`<<EOF`, `<<-'EOF'`). here-string(`<<<`)은 제외합니다.
HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
SHELL_PUNCTUATION = "();<>|&"
SEGMENT_BREAK_CHARS = set(";&|()")
FALLBACK_SEPARATORS = re.compile(r"&&|\|\||[;|&\n()]")
ENV_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
DIRECTORY_COMMANDS = frozenset({"cd", "pushd"})
NESTED_SHELLS = frozenset({"sh", "bash", "zsh", "dash"})
GIT_PROGRAMS = frozenset({"git", "git.exe"})
# `-m`, `-am`처럼 메시지 값을 받는 짧은 옵션 묶음
MESSAGE_FLAG = re.compile(r"-[A-Za-z]*m")
GIT_OPTIONS_WITH_VALUE = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"})
PUSH_EVERYTHING = frozenset({"--all", "--mirror", "--branches"})
PUSH_OPTIONS_WITH_VALUE = frozenset({"-o", "--push-option", "--repo", "--receive-pack", "--exec"})
PROJECT_CHECKS_FILE = ".agent-checks.json"
# 훅 설정(agent-settings)의 Stop 제한 시간 600초 안에서 저장소 검사까지 끝나게 합니다.
# 훅이 먼저 끊기면 두 도구 모두 막지 않으므로, 여기서 먼저 끊고 알려야 합니다.
PROJECT_CHECKS_TIMEOUT_SECONDS = 480
MAX_OUTPUT_CHARS = 4000  # 실패 이유는 보통 출력 끝에 있음
DOCUMENT_SUFFIX = ".md"
TITLE_RULE = "커밋 제목이 커밋 규칙(공통 규칙: 커밋과 PR)에 맞지 않습니다."
BRANCH_RULE = "기본 브랜치에 바로 커밋·푸시하지 않습니다(공통 규칙: 브랜치와 PR). 작업 브랜치를 만들어 PR로 올리세요."


@dataclass(frozen=True)
class GitCall:
    directory: str | None  # 앞선 cd와 git -C 로 바뀐 폴더(훅 cwd 기준). 그대로면 None
    subcommand: str
    args: tuple[str, ...]


@dataclass(frozen=True)
class RepoState:
    branch: str | None  # 분리된 HEAD면 None
    has_commits: bool
    remote_branches: frozenset[str] = frozenset()  # 이 저장소가 아는 원격 브랜치, 예: "origin/main"


@dataclass(frozen=True)
class ProjectChecks:
    requires: str  # 이 파일이 생기기 전(언어 뼈대를 만들기 전)에는 돌리지 않음
    commands: tuple[tuple[str, ...], ...]
    full_test: tuple[str, ...] | None = None
    by_path: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def test_commands(self, root: Path, paths: set[str] | None) -> list[tuple[str, ...]]:
        if self.full_test is None:
            return []
        if not paths or paths & {PROJECT_CHECKS_FILE, self.requires} or not paths <= self.by_path.keys():
            return [self.full_test]
        if any(not (root / path).is_file() for path in paths):
            return [self.full_test]
        return list(dict.fromkeys(self.by_path[path] for path in sorted(paths)))


def strip_heredocs(command: str) -> str:
    """heredoc 본문(예: 커밋 메시지)만 지우고, 끝 표시 뒤의 명령은 남깁니다."""
    lines = command.split("\n")
    kept, index = [], 0
    while index < len(lines):
        line = lines[index]
        kept.append(line)
        index += 1
        for match in HEREDOC.finditer(line):  # 한 줄에 heredoc이 여럿이면 본문이 차례로 옴
            terminator = match.group(2)
            while index < len(lines) and lines[index].strip() != terminator:
                index += 1
            index += 1  # 끝 표시 줄
    return "\n".join(kept)


def newlines_to_separators(command: str) -> str:
    """따옴표 밖의 줄바꿈을 `;`로 바꿔, 여러 줄 명령을 명령 단위로 나눌 수 있게 합니다."""
    out, quote, escaped = [], None, False
    for char in command:
        if escaped:
            escaped = False
        elif char == "\\" and quote != "'":
            escaped = True
        elif quote:
            quote = None if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == "\n":
            char = ";"
        out.append(char)
    return "".join(out)


def is_segment_break(token: str) -> bool:
    return all(c in SHELL_PUNCTUATION for c in token) and bool(SEGMENT_BREAK_CHARS & set(token))


def command_segments(command: str) -> list[list[str]]:
    """명령을 `;`, `&&`, `||`, `|`, `&`, 괄호, 줄바꿈 단위로 나눈 토큰 목록. 따옴표 안은 나누지 않습니다."""
    text = strip_heredocs(command)
    lexer = shlex.shlex(newlines_to_separators(text), posix=True, punctuation_chars=SHELL_PUNCTUATION)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:  # 따옴표가 닫히지 않은 명령은 단순하게 나눔
        return [part.split() for part in FALLBACK_SEPARATORS.split(text) if part.split()]
    segments, current = [], []
    for token in tokens:
        if is_segment_break(token):
            segments.append(current)
            current = []
        else:
            current.append(token)
    segments.append(current)
    return [segment for segment in segments if segment]


def join_directory(base: str | None, path: str) -> str:
    return path if base is None else os.path.join(base, path)  # 절대 경로면 path가 그대로 남음


def git_calls(command: str, directory: str | None = None) -> list[GitCall]:
    calls = []
    for tokens in command_segments(command):
        while tokens and ENV_ASSIGNMENT.match(tokens[0]):
            tokens = tokens[1:]
        if not tokens:
            continue
        program = Path(tokens[0]).name.lower()
        if program in DIRECTORY_COMMANDS and len(tokens) > 1:
            directory = join_directory(directory, tokens[1])
            continue
        if program in NESTED_SHELLS and len(tokens) > 2 and tokens[1] == "-c":
            calls += git_calls(tokens[2], directory)
            continue
        if program not in GIT_PROGRAMS:
            continue
        target, index = directory, 1
        while index < len(tokens) and tokens[index].startswith("-"):
            option = tokens[index]
            if option in GIT_OPTIONS_WITH_VALUE and index + 1 < len(tokens):
                target = join_directory(target, tokens[index + 1]) if option == "-C" else target
                index += 2
            else:
                index += 1
        if index < len(tokens):
            calls.append(GitCall(target, tokens[index], tuple(tokens[index + 1 :])))
    return calls


def push_targets(args: tuple[str, ...], current_branch: str | None) -> set[str]:
    """`git push`가 바꿀 원격 브랜치 이름들. 모든 브랜치를 올리는 옵션이면 기본 브랜치를 포함합니다."""
    if PUSH_EVERYTHING & set(args):
        return set(PROTECTED_BRANCHES)
    positional, skip_next = [], False
    for arg in args:
        if skip_next:
            skip_next = False
        elif arg in PUSH_OPTIONS_WITH_VALUE:
            skip_next = True
        elif not arg.startswith("-"):
            positional.append(arg)
    refspecs = positional[1:]  # 첫 번째는 원격 이름이나 주소
    if not refspecs:
        return {current_branch} if current_branch else set()
    targets = set()
    for refspec in refspecs:
        destination = refspec.lstrip("+").split(":", 1)[-1]
        if destination in ("HEAD", "@"):
            destination = current_branch or ""
        targets.add(destination.removeprefix("refs/heads/"))
    return targets


def blocked_reason(call: GitCall, state: RepoState) -> str | None:
    if call.subcommand == "commit" and state.branch in PROTECTED_BRANCHES and state.has_commits:
        return f"`{state.branch}` 브랜치에 바로 커밋하려고 합니다. {BRANCH_RULE}"
    if call.subcommand == "push":
        protected = push_targets(call.args, state.branch) & PROTECTED_BRANCHES
        # 원격 브랜치를 하나도 모르는 저장소(방금 만든 새 저장소)의 첫 푸시만 허용합니다.
        # 원격 이름·주소와 관계없이 판단해, 일부 브랜치만 받은 clone에서도 막히게 합니다.
        if protected and state.remote_branches:
            return f"`{', '.join(sorted(protected))}` 브랜치로 바로 푸시하려고 합니다. {BRANCH_RULE}"
    return None


def load_repo_checks():
    """같은 폴더의 repo_checks.py. 없으면 커밋 제목은 검사하지 않습니다."""
    path = Path(__file__).with_name("repo_checks.py")
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("repo_checks", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def commit_message(args: tuple[str, ...]) -> str | None:
    """명령에 그대로 적힌 커밋 메시지. `-F`, heredoc, $(...)처럼 명령만으로 알 수 없으면 None."""
    for index, arg in enumerate(args):
        if (arg == "--message" or MESSAGE_FLAG.fullmatch(arg)) and index + 1 < len(args):
            message = args[index + 1]
        elif arg.startswith("--message="):
            message = arg.partition("=")[2]
        elif arg.startswith("-m") and len(arg) > 2:
            message = arg[2:]
        else:
            continue
        return None if "$(" in message or "`" in message else message
    return None


def commit_title_reason(call: GitCall, directory: Path, checks) -> str | None:
    if call.subcommand == "commit":
        message = commit_message(call.args)
        title = message.strip().split("\n")[0].strip() if message else ""
        problem = checks.commit_title_problem(title) if title else None
        return f"{TITLE_RULE} {problem}: {title}" if problem else None
    problems = checks.check_commit_titles(directory)  # push: 아직 올리지 않은 커밋
    if not problems:
        return None
    return f"{TITLE_RULE} 푸시하기 전에 고치세요.\n" + "\n".join(problems)


def git_output(directory: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args], cwd=directory, capture_output=True, check=False,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    if "-z" in args:
        return result.stdout.decode("utf-8", errors="surrogateescape")
    return result.stdout.decode("utf-8", errors="replace").strip()


def read_repo_state(directory: Path) -> RepoState:
    return RepoState(
        branch=git_output(directory, "symbolic-ref", "--quiet", "--short", "HEAD"),
        has_commits=git_output(directory, "rev-parse", "--verify", "--quiet", "HEAD") is not None,
        remote_branches=frozenset(
            (git_output(directory, "for-each-ref", "--format=%(refname:short)", "refs/remotes") or "").split()
        ),
    )


def pre_bash(payload: dict) -> int:
    command = (payload.get("tool_input") or {}).get("command")
    if not isinstance(command, str):
        return EXIT_ALLOW
    cwd = Path(payload.get("cwd") or os.getcwd())
    checks = load_repo_checks()
    for call in git_calls(command):
        if call.subcommand not in ("commit", "push"):
            continue
        directory = cwd / call.directory if call.directory else cwd
        reason = blocked_reason(call, read_repo_state(directory))
        if not reason and checks:
            reason = commit_title_reason(call, directory, checks)
        if reason:
            print(reason, file=sys.stderr)
            return EXIT_BLOCK
    return EXIT_ALLOW


def local_base(root: Path) -> str | None:
    if git_output(root, "remote") == "":
        branch = git_output(root, "symbolic-ref", "--quiet", "HEAD")
        bases = git_output(root, "for-each-ref", "--format=%(refname)", "refs/heads/main", "refs/heads/master")
        if branch and branch != bases and bases in ("refs/heads/main", "refs/heads/master"):
            return bases
    return None


def changed_files(root: Path, base: str | None) -> set[str] | None:
    """작업 트리·인덱스와 아직 반영하지 않은 작업 커밋의 파일."""
    if base:
        committed = ("diff", "--name-only", "--no-renames", "-z", f"{base}...HEAD")
    else:
        committed = ("log", "--ignore-missing", "--format=", "-m", "--name-only", "--no-renames", "-z", "HEAD", "--not", "--remotes")
    queries = (
        ("diff", "--name-only", "--no-renames", "-z"),
        ("diff", "--name-only", "--no-renames", "-z", "--cached"),
        ("ls-files", "--others", "--exclude-standard", "-z"),
        committed,
    )
    paths = set()
    for query in queries:
        output = git_output(root, *query)
        if output is None:
            return None
        paths.update(name for name in output.split("\0") if name)
    return paths


def parse_command(command: object) -> tuple[str, ...]:
    if not isinstance(command, list) or not command or not all(isinstance(part, str) and part for part in command):
        raise ValueError(f"명령은 비어 있지 않은 문자열 목록이어야 합니다: {command!r}")
    return tuple(command)


def load_project_checks(root: Path) -> ProjectChecks | None:
    """.agent-checks.json을 읽습니다. 없으면 None, 모양이 틀리면 ValueError."""
    path = root / PROJECT_CHECKS_FILE
    if not path.is_file():
        return None
    config = json.loads(path.read_text(encoding="utf-8-sig"))  # Windows 편집기가 붙인 BOM 허용
    requires = config.get("requires") if isinstance(config, dict) else None
    commands = config.get("commands") if isinstance(config, dict) else None
    if not isinstance(requires, str) or not requires:
        raise ValueError('"requires"에 파일 이름이 필요합니다')
    if not isinstance(commands, list) or (not commands and "tests" not in config):
        raise ValueError('"commands"에 명령 목록이 필요합니다')
    common = tuple(parse_command(command) for command in commands)
    if "tests" not in config:
        return ProjectChecks(requires, common)
    tests = config["tests"]
    if not isinstance(tests, dict) or not isinstance(tests.get("by_path"), dict):
        raise ValueError('"tests"에 전체 테스트 명령(full)과 경로별 명령 목록(by_path)이 필요합니다')
    return ProjectChecks(requires, common, parse_command(tests.get("full")),
                         {path: parse_command(command) for path, command in tests["by_path"].items()})


def project_environment(root: Path) -> dict[str, str]:
    """프로젝트 가상환경의 도구를 먼저 찾고, 감시 모드 대신 한 번만 도는(CI) 환경."""
    venv = root / ".venv" / ("Scripts" if os.name == "nt" else "bin")
    search_path = os.pathsep.join([str(venv), os.environ.get("PATH", "")])
    return {**os.environ, "PATH": search_path, "CI": "true", "PYTHONUTF8": "1"}


def find_program(root: Path, name: str, search_path: str) -> str | None:
    if "/" not in name:
        return shutil.which(name, path=search_path)
    path = root / name  # 예: ./gradlew. Windows에서는 같은 폴더의 gradlew.bat을 찾음
    return shutil.which(path.name, path=str(path.parent))


def kill_tree(process: subprocess.Popen) -> None:
    """자식(테스트 실행기, Gradle 등)까지 끝냅니다."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True, check=False)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:  # 그사이 스스로 끝남
            pass
    process.wait()


def command_problem(root: Path, command: tuple[str, ...], deadline: float) -> str | None:
    shown = " ".join(command)
    if time.monotonic() >= deadline:
        return f"`{shown}`: 앞의 검사가 제한 시간을 다 써서 돌리지 못했습니다. 직접 돌려 확인하거나 '미확인'으로 보고하세요."
    environment = project_environment(root)
    program = find_program(root, command[0], environment["PATH"])
    if not program:
        return f"`{shown}`: {command[0]}을(를) 찾지 못해 돌리지 못했습니다. 설치하거나, 할 수 없으면 '미확인'으로 보고하세요."
    # 출력을 파이프가 아니라 파일로 받습니다. 뒤에 남는 자식(Gradle 데몬 등)이 파이프를 잡고 있으면 끝나지 않기 때문입니다.
    with tempfile.TemporaryFile() as output:
        try:
            process = subprocess.Popen(
                [program, *command[1:]], cwd=root, env=environment, stdin=subprocess.DEVNULL,
                stdout=output, stderr=subprocess.STDOUT, start_new_session=True,
            )
        except OSError as error:
            return f"`{shown}`: 실행하지 못했습니다({error}). 고치거나, 할 수 없으면 '미확인'으로 보고하세요."
        try:
            code = process.wait(timeout=max(deadline - time.monotonic(), 0))
        except subprocess.TimeoutExpired:
            kill_tree(process)
            return (f"`{shown}`: 모두 합쳐 {PROJECT_CHECKS_TIMEOUT_SECONDS}초 안에 끝나지 않아 끊었습니다. "
                    f"직접 돌려 확인하거나 '미확인'으로 보고하세요.")
        if code == 0:
            return None
        output.seek(0)
        text = output.read().decode("utf-8", errors="replace")[-MAX_OUTPUT_CHARS:]
    return f"`{shown}`: 실패했습니다(종료 코드 {code}).\n{text}"


def project_check_problems(root: Path, paths: set[str] | None) -> list[str]:
    try:
        checks = load_project_checks(root)
    except (OSError, ValueError) as error:
        return [f"{PROJECT_CHECKS_FILE}을 읽을 수 없어 언어 검사·테스트를 돌리지 못했습니다: {error}"]
    if checks is None:
        return []
    if paths is not None:
        if checks.requires not in paths and not (root / checks.requires).is_file():
            return []
        paths = {path for path in paths
                 if path == checks.requires or path in checks.by_path or not path.endswith(DOCUMENT_SUFFIX)}
        if not paths:
            return []
    deadline = time.monotonic() + PROJECT_CHECKS_TIMEOUT_SECONDS
    commands = [*checks.commands, *checks.test_commands(root, paths)]
    problems = (command_problem(root, command, deadline) for command in commands)
    return [problem for problem in problems if problem]


def repo_check_problems(root: Path, check: list[str]) -> list[str]:
    # -X utf8: Windows에서도 검사 출력을 UTF-8로 받습니다. 없으면 cp949로 나와 읽다가 오류가 나고 이유가 사라짐.
    result = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", *check],
        cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    if result.returncode == 0:
        return []
    return [f"저장소 검사(python -I {' '.join(check)})가 실패했습니다.\n{result.stdout}{result.stderr}"]


def stop(payload: dict, check: list[str]) -> int:
    if payload.get("stop_hook_active"):
        return EXIT_ALLOW
    root_text = git_output(Path(payload.get("cwd") or os.getcwd()), "rev-parse", "--show-toplevel")
    if not root_text or not check:
        return EXIT_ALLOW
    root = Path(root_text)
    if not (root / check[0]).is_file():
        return EXIT_ALLOW
    base = local_base(root)
    paths = changed_files(root, base)
    if paths == set():
        # 빈 커밋이나 변경을 되돌린 커밋도 제목 검사가 필요합니다.
        latest = git_output(root, "log", "--ignore-missing", "-1", "--format=%H", "HEAD", "--not", base or "--remotes", "--")
        if latest == "":
            return EXIT_ALLOW
    problems = repo_check_problems(root, check) + project_check_problems(root, paths)
    if not problems:
        return EXIT_ALLOW
    print(
        "끝내기 전 검사를 통과하지 못했습니다. 고친 뒤 마무리하세요. "
        "이번 변경과 상관없는 문제라면 그렇다고 보고하세요.\n" + "\n".join(problems),
        file=sys.stderr,
    )
    return EXIT_BLOCK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Claude Code·Codex 공통 훅")
    commands = parser.add_subparsers(dest="hook", required=True)
    commands.add_parser("pre-bash", help="셸 명령 실행 전 검사")
    stop_parser = commands.add_parser("stop", help="응답을 끝내기 전 저장소 검사")
    stop_parser.add_argument("check", nargs=argparse.REMAINDER, help="python -I 로 돌릴 검사 스크립트와 인자")
    args = parser.parse_args(argv)
    if hasattr(sys.stderr, "reconfigure"):  # Windows 콘솔에서도 한국어 이유가 깨지지 않게
        sys.stderr.reconfigure(encoding="utf-8")

    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return EXIT_ALLOW
    if not isinstance(payload, dict):
        return EXIT_ALLOW
    if args.hook == "pre-bash":
        return pre_bash(payload)
    return stop(payload, args.check)


if __name__ == "__main__":
    sys.exit(main())
