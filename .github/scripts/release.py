"""Publish the version declared in app/version.py after CI has built its assets."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys


STABLE_VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


def read_version(path=Path("app/version.py")):
    for statement in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(statement, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "__version__" for target in statement.targets):
            version = ast.literal_eval(statement.value)
            if isinstance(version, str) and STABLE_VERSION.fullmatch(version):
                return version
            break
    raise ValueError("app/version.py must declare a stable __version__ = 'X.Y.Z'.")


def command(*arguments):
    result = subprocess.run(arguments, capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(f"{arguments[0]} failed: {result.stderr.strip()[:1000]}")
    return result.stdout


def list_releases():
    repository = os.environ["GH_REPO"]
    pages = json.loads(command("gh", "api", "--paginate", "--slurp", f"repos/{repository}/releases"))
    return [release for page in pages for release in page]


def release_state(version, releases):
    """Return (publish, existing draft); never replace a published release."""
    tag = "v" + version
    existing = next((release for release in releases if release["tag_name"] == tag), None)
    if existing and not existing["draft"]:
        return False, False
    wanted = tuple(map(int, version.split(".")))
    for release in releases:
        published = release["tag_name"].removeprefix("v")
        if not release["draft"] and not release["prerelease"] and STABLE_VERSION.fullmatch(published):
            if tuple(map(int, published.split("."))) >= wanted:
                raise ValueError("The application version must be newer than every published stable release.")
    return True, existing is not None


def verify_tag(tag, sha):
    # fetch-depth: 0 includes existing tags. Refuse to attach a build from a
    # different commit to a tag that has already been used.
    result = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}"],
                            capture_output=True, text=True, check=False)
    if result.returncode == 0 and result.stdout.strip() != sha:
        raise ValueError(f"Tag {tag} belongs to another commit. Bump __version__ before publishing this build.")
    if result.returncode not in (0, 1):
        raise RuntimeError("Could not check the existing version tag.")
    return result.returncode == 0


def run(mode):
    version = read_version()
    tag, sha = "v" + version, os.environ["GITHUB_SHA"]
    ref = os.environ["GITHUB_REF"]
    if ref != "refs/heads/main" and ref != "refs/tags/" + tag:
        raise ValueError("Publish from main or from a version tag matching app/version.py.")
    releases = list_releases()
    publish, draft = release_state(version, releases)
    if publish:
        tag_exists = verify_tag(tag, sha)
        if draft and not tag_exists:
            existing = next(release for release in releases if release["tag_name"] == tag)
            if existing["target_commitish"] != sha:
                raise ValueError("The existing draft targets another commit. Bump __version__ before publishing this build.")
    if mode == "prepare":
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
            output.write(f"should_publish={str(publish).lower()}\n")
        print(f"{tag}: {'ready to build and publish' if publish else 'already published; skipping'}")
        return
    if not publish:
        print(f"{tag} is already published; leaving its assets unchanged.")
        return
    assets = [Path("dist/SeeSyst-windows-x64.exe"), Path("dist/SeeSyst-windows-x64.exe.sha256")]
    if not all(path.is_file() and path.stat().st_size for path in assets):
        raise ValueError("Both the Windows executable and checksum must exist before publishing.")
    if draft:
        command("gh", "release", "upload", tag, *map(str, assets), "--clobber")
    else:
        # gh creates a missing tag at this exact tested commit. Publication
        # happens here, without relying on another tag-push workflow event.
        command("gh", "release", "create", tag, *map(str, assets), "--target", sha,
                "--draft", "--title", f"SeeSyst {tag}", "--generate-notes")
    command("gh", "release", "edit", tag, "--draft=false", "--latest")
    print(f"Published {tag} with its Windows executable and checksum.")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("prepare", "publish"):
        raise SystemExit("Usage: release.py prepare|publish")
    try:
        run(sys.argv[1])
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(f"Release failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from None
