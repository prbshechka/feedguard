"""Source-only releases for explicitly listed, locally testable commits."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

def command(*args, cwd=None, capture=False):
    return subprocess.run(args, cwd=cwd, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None).stdout

def entries():
    for item in json.loads(Path(".github/releases.json").read_text()):
        tag = item["tag"]
        target = item["target"] or os.environ["GITHUB_SHA"]
        if not re.fullmatch(r"v\d+\.\d+\.\d+", tag) or not re.fullmatch(r"[0-9a-f]{40}", target):
            raise ValueError("Expected a semantic version and full commit SHA")
        command("git", "merge-base", "--is-ancestor", target, "HEAD")
        source = command("git", "show", f"{target}:feedguard/__init__.py", capture=True)
        declarations = [node for node in ast.parse(source).body if isinstance(node, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == "__version__" for t in node.targets)]
        if len(declarations) != 1 or ast.literal_eval(declarations[0].value) != tag[1:]:
            raise ValueError(f"Version mismatch for {tag}")
        check = subprocess.run(["git", "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}"],
                               text=True, capture_output=True)
        if check.returncode == 0 and check.stdout.strip() != target:
            raise ValueError(f"Existing tag {tag} targets a different commit")
        yield item, target

def verify():
    for item, target in entries():
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            with (path / "source.tar").open("wb") as archive:
                subprocess.run(["git", "archive", "--format=tar", target], check=True, stdout=archive)
            command("tar", "-xf", str(path / "source.tar"), "-C", str(path))
            command(sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v", cwd=root)
            command(sys.executable, "-m", "feedguard", "--version", cwd=root)
        print(f"Verified {item['tag']}", flush=True)

def publish():
    repo = os.environ["GITHUB_REPOSITORY"]
    for item, target in entries():
        tag = item["tag"]
        result = subprocess.run(["gh", "release", "view", tag, "--repo", repo],
                                capture_output=True, text=True)
        if result.returncode == 0:
            print(f"{tag}: release already exists; leaving untouched", flush=True)
            continue
        command("gh", "release", "create", tag, "--repo", repo, "--target", target,
                "--title", item["title"], "--notes", item["notes"])
        print(f"Published {tag}", flush=True)

if __name__ == "__main__":
    if sys.argv[1:] == ["verify"]:
        verify()
    elif sys.argv[1:] == ["publish"]:
        publish()
    else:
        raise SystemExit("Usage: source_release.py verify|publish")
