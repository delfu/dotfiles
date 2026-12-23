"""Install the reviewed agent tools without importing accounts or approval state."""

import filecmp
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from . import ecc

AGENTS = Path(__file__).resolve().parents[1]
VISUALIZE_REV = "f64426ae1174c13d8d6399a131d97b6b77b20c8d"
ECC_SHA256 = "6ff5bf14f948fe02784b3926ca54ca1ec14ee8c580697bb5bd1a1c8735ec215e"
VISUALIZE_SHA256 = "7a88bb6397943129b08afa604062010b7e040806f33a2182614ca070b43026b4"


def unpack(archive, dest, checksum):
    digest = hashlib.sha256()
    with archive.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != checksum:
        raise ValueError(f"Unexpected archive checksum for {archive.name}")
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle:
            if member.isdir():
                continue
            relative = Path(member.name).relative_to(member.name.split("/")[0])
            if not member.isfile() or ".." in relative.parts or relative.is_absolute():
                raise ValueError("Invalid archive entry")
            target = dest / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.extractfile(member) as source, target.open("xb") as output:
                shutil.copyfileobj(source, output)
            if member.mode & 0o111:
                target.chmod(0o755)


def fetch(folder, repo, revision, checksum, dest):
    archive = folder / (repo.split("/")[-1] + ".tar.gz")
    print(f"Fetching {repo} at {revision}", flush=True)
    subprocess.run(
        [
            "curl",
            "-qfsS",
            "--max-time",
            "240",
            "--retry",
            "2",
            "-o",
            archive,
            f"https://codeload.github.com/{repo}/tar.gz/{revision}",
        ],
        check=True,
    )
    unpack(archive, dest, checksum)


def build_skills(folder, visualize):
    skills = folder / "skills"
    source = folder / "ecc"
    fetch(folder, "WorldFlowAI/everything-claude-code", ecc.REVISION, ECC_SHA256, source)
    ecc.build(source, skills)
    for shortcut in (AGENTS / "skills").glob("ecc-*"):
        shutil.copytree(shortcut, skills / shortcut.name)

    if not visualize:
        return skills

    studio = skills / "visualize-studio"
    fetch(folder, "Aaryan1524/Visualize", VISUALIZE_REV, VISUALIZE_SHA256, studio)
    subprocess.run(["git", "apply", "--no-index", AGENTS / "setup/visualize.patch"], cwd=studio, check=True)
    subprocess.run(
        # Keep executable wrappers usable when the staging directory moves.
        [
            "pnpm",
            "install",
            "--frozen-lockfile",
            "--ignore-scripts",
            "--prod=false",
            "--config.extend-node-path=false",
        ],
        cwd=studio,
        check=True,
        env={
            **os.environ,
            "npm_config_userconfig": os.devnull,
            "npm_config_registry": "https://registry.npmjs.org/",
        },
    )
    return skills


def hook_config(path, python, script):
    """Preserve unrelated hook groups, their order, and existing trust keys."""
    config = json.loads(path.read_text()) if path.exists() else {}
    groups = config.setdefault("hooks", {}).setdefault("PostToolUse", [])
    command = shlex.join([str(python), "-I", "-S", "-B", str(script)])
    hook = {
        "type": "command",
        "command": command,
        "timeout": 16,
        "statusMessage": "Checking local JavaScript and TypeScript edits",
    }
    for group in groups:
        for existing in group["hooks"]:
            if group.get("matcher") == "^apply_patch$" and existing.get("command") == command:
                return None
            if "ecc-checks.py" in existing.get("command", ""):
                raise ValueError(f"Review the existing ECC hook in {path} before replacing it")
    groups.append({"matcher": "^apply_patch$", "hooks": [hook]})
    return json.dumps(config, indent=2) + "\n"


def install(home, dry_run, visualize=True):
    shared = home / ".agents"
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser().absolute()
    extra = " and Visualize Studio" if visualize else ""
    print(f"Install 26 ECC skills{extra} in {shared / 'skills'}")
    print(f"Install shared instructions, 9 agents and local edit checks for {codex}")
    if dry_run:
        return
    if visualize:
        if not shutil.which("node") or not shutil.which("pnpm"):
            raise SystemExit("Install Node.js 24+ and pnpm 10, or add --skip-visualize.")
        major = subprocess.check_output(["node", "-p", "process.versions.node.split('.')[0]"], text=True)
        if int(major) < 24 or not subprocess.check_output(["pnpm", "--version"], text=True).startswith("10."):
            raise SystemExit("Use Node.js 24+ and pnpm 10, or add --skip-visualize.")

    hooks = codex / "hooks.json"
    script = codex / "hooks/ecc-checks.py"
    python = Path(shutil.which("python3") or sys.executable)
    config = hook_config(hooks, python, script) if sys.platform == "darwin" else None
    shared.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=shared, prefix=".restore-") as tmp:
        folder = Path(tmp)
        skills = build_skills(folder, visualize)
        targets = {shared / "skills" / item.name: item for item in skills.iterdir()}
        for agent in (AGENTS / "codex/agents").glob("ecc-*.toml"):
            targets[codex / "agents" / agent.name] = agent
        targets[shared / "AGENTS.md"] = AGENTS / "AGENTS.md"
        targets[shared / "rules/react.md"] = AGENTS / "rules/react.md"
        if sys.platform == "darwin":
            helper = (AGENTS / "codex/hooks/ecc-checks.py").read_text()
            if not Path("/opt/homebrew/bin/node").exists() and shutil.which("node"):
                helper = helper.replace("'/opt/homebrew/bin/node'", repr(shutil.which("node")))
            targets[script] = folder / script.name
            targets[script].write_text(helper)
            if config:
                targets[hooks] = folder / hooks.name
                targets[hooks].write_text(config)
                targets[hooks].chmod(0o600)

        # Only the named entries are managed. Keep the previous copy on conflicts.
        link = codex / "AGENTS.md"
        target = shared / "AGENTS.md"
        if not link.is_symlink() or link.resolve() != target.resolve():
            targets[link] = folder / "link"
            targets[link].symlink_to(target)
        replace_files(shared, targets)
    if sys.platform == "darwin":
        print("Review the ECC PostToolUse entry in Codex /hooks. Trust is local to this machine.")


def same_entry(source, dest):
    """Compare packaged files and pnpm links without following symlinks."""
    if source.is_symlink() or dest.is_symlink():
        return source.is_symlink() and dest.is_symlink() and os.readlink(source) == os.readlink(dest)
    if source.is_file():
        if not dest.is_file():
            return False
        # pnpm writes the temporary install path and time into these two files.
        if source.parent.name == "node_modules" and source.name in {
            ".modules.yaml",
            ".pnpm-workspace-state-v1.json",
        }:
            return True
        return filecmp.cmp(source, dest, shallow=False)
    if not dest.is_dir() or set(os.listdir(source)) != set(os.listdir(dest)):
        return False
    return all(same_entry(child, dest / child.name) for child in source.iterdir())


def replace_files(shared, targets):
    backup = None
    for dest, source in targets.items():
        if same_entry(source, dest):
            continue
        if dest.exists() or dest.is_symlink():
            if backup is None:
                backup = Path(tempfile.mkdtemp(prefix=".previous-", dir=shared))
                print(f"Previous entries saved in {backup}")
            shutil.move(str(dest), str(backup / (dest.parent.name + "-" + dest.name)))
        dest.parent.mkdir(parents=True, exist_ok=True)
        if source.is_symlink():
            dest.symlink_to(os.readlink(source))
        elif source.is_dir():
            shutil.move(str(source), str(dest))
        else:
            shutil.copy2(source, dest)
