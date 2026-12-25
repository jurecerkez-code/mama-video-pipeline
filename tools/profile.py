"""Build the `mama` Hermes profile distribution and (re)install it on this machine.

One command, run from anywhere:

    python tools/profile.py

What it does, in order:
  1. copies skills/mama-video-auto/SKILL.md into the distribution, so the skill has one home
  2. rewrites the two model names and the address of Nebius in server/hermes/profile/config.yaml from the .env
  3. installs (or reinstalls) the profile `mama` from that folder
  4. writes the profile's .env with the one key it is allowed to have: NEBIUS_API_KEY
  5. on the server host also makes Jure's own `hermes` there usable without its wizard: the same model and key, and the
     skill mama-pipeline-ops, so he can ask it why a video is late. A model he chose himself stays
  6. verifies what landed: model, vision model, toolsets, skill

The distribution lives in this repo on purpose. That is what makes the skill and the
profile unable to drift apart, and `hermes profile install <folder>` works on any
machine that has this repo cloned (the server included).

Flags:
  --check      verify only, change nothing
  --no-install keep the files in sync but do not touch the installed profile
  --key        only bring a new NEBIUS_API_KEY from the .env to Hermes; the worker does it each time it starts
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "server" / "hermes" / "profile"
SKILL_SRC = ROOT / "skills" / "mama-video-auto" / "SKILL.md"
SKILL_DST = DIST / "skills" / "mama-video-auto" / "SKILL.md"
PROFILE = os.environ.get("MAMA_HERMES_PROFILE") or "mama"   # another name only for tools/try_hermes.py

DEFAULT_TEXT_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash-1017"
DEFAULT_VISION_MODEL = DEFAULT_TEXT_MODEL  # 14 Dec 2026: one model edits and looks (FACTS H15)
NEBIUS = "https://api.tokenfactory.nebius.com/v1"
address = lambda env: (env.get("NEBIUS_BASE_URL") or NEBIUS).rstrip("/")


def env_path() -> Path:
    """The pipeline's .env, found like server/pipeline/config.py finds it."""
    if os.environ.get("MAMA_ENV"):
        return Path(os.environ["MAMA_ENV"])
    if sys.platform != "win32" and Path("/etc/mama-pipeline/.env").is_file():
        return Path("/etc/mama-pipeline/.env")
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) / "mama-pipeline" if local else Path.home() / ".local" / "share" / "mama-pipeline"
    return base / ".env"


def read_env() -> dict[str, str]:
    path = env_path()
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def profile_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) / "hermes" if local else Path.home() / ".hermes"
    return base / "profiles" / PROFILE


def sync_files(env: dict[str, str]) -> tuple[str, str]:
    if not SKILL_SRC.is_file():
        raise SystemExit(f"skill missing: {SKILL_SRC}")
    SKILL_DST.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SKILL_SRC, SKILL_DST)

    text_model = env.get("LLM_TEXT_MODEL") or DEFAULT_TEXT_MODEL
    vision_model = env.get("LLM_VISION_MODEL") or text_model
    cfg_path = DIST / "config.yaml"
    cfg = cfg_path.read_text(encoding="utf-8")
    new = re.sub(r"(?m)^(  default: ).*$", lambda m: m.group(1) + text_model, cfg, count=1)
    new = re.sub(r"(?m)^(    model: ).*$", lambda m: m.group(1) + vision_model, new, count=1)
    new = re.sub(r"(?m)^(  base_url: ).*$", lambda m: m.group(1) + address(env), new, count=1)
    if new != cfg:
        cfg_path.write_text(new, encoding="utf-8")
    return text_model, vision_model


def install() -> None:
    cmd = ["hermes", "profile", "install", str(DIST), "--force", "-y"] + (["--name", PROFILE] if PROFILE != "mama" else [])
    print("$", " ".join(cmd))
    if not shutil.which("hermes"):
        raise SystemExit("Hermes nije instaliran na ovom računalu.")
    res = subprocess.run(cmd, capture_output=True, text=True)
    out = (res.stdout + res.stderr).strip()
    if out:
        print(out[-2000:])
    if res.returncode != 0:
        raise SystemExit(f"install failed with {res.returncode}")


def prune_skills() -> None:
    """The profile carries one skill. Install copies the bundled set in; drop it again so the
    prompt index stays tiny and nothing else competes with the editing rules."""
    sdir = profile_dir() / "skills"
    if not sdir.is_dir():
        return
    for child in sdir.iterdir():
        if child.name in {"mama-video-auto", "DESCRIPTION.md"}:
            continue
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)
        else:
            child.unlink(missing_ok=True)
    print("skills in profile:", [p.name for p in sdir.iterdir()])


def write_profile_env(env: dict[str, str]) -> None:
    key = env.get("NEBIUS_API_KEY", "").strip()
    pdir = profile_dir()
    pdir.mkdir(parents=True, exist_ok=True)
    target = pdir / ".env"
    if not key and target.is_file():
        for line in target.read_text(encoding="utf-8").splitlines():
            if line.startswith("NEBIUS_API_KEY="):
                key = line.split("=", 1)[1].strip()
    body = (
        "# Profile mama. One key only: the editing model and the vision model both run on Nebius.\n"
        f"NEBIUS_API_KEY={key}\n"
    )
    target.write_text(body, encoding="utf-8")
    print(f"wrote {pdir / '.env'}", "(empty key, fill the pipeline .env first)" if not key else "")


def renew_key(env: dict[str, str]) -> None:
    """Hermes keeps its own copy of the key and would go on with the old one after Jure changed it in the .env: the model check was green
    and every video failed. The profile's copy everywhere, Jure's own Hermes only on the server, and only where this key stands already."""
    key = env.get("NEBIUS_API_KEY", "").strip()
    own_too = [profile_dir().parents[1] / ".env"] if env_path().parent == Path("/etc/mama-pipeline") else []
    for target in [profile_dir() / ".env", *own_too]:
        old = target.read_text(encoding="utf-8").splitlines() if key and target.is_file() else []
        new = [f"NEBIUS_API_KEY={key}" if line.startswith("NEBIUS_API_KEY=") else line for line in old]
        if new != old:
            target.write_text("\n".join(new) + "\n", encoding="utf-8")
            print("new Nebius key:", target)


def own(env: dict[str, str], model: str) -> None:
    """The default Hermes of the server's user. Provider "auto" is what the installer leaves behind (tried 25 Dec 2026)."""
    ask = lambda *a: subprocess.run(["hermes", "config", *a], capture_output=True, text=True).stdout.strip()
    home, key = profile_dir().parents[1], env.get("NEBIUS_API_KEY", "").strip()
    skill = home / "skills" / "mama-pipeline-ops"
    skill.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "skills" / "mama-pipeline-ops" / "SKILL.md", skill / "SKILL.md")
    if ask("get", "model.provider") != "auto" or not key:
        return
    for k, v in (("default", model), ("provider", "nebius-token-factory"), ("base_url", address(env)), ("api_mode", "chat_completions")):
        ask("set", f"model.{k}", v)
    target = home / ".env"
    kept = [l for l in target.read_text(encoding="utf-8").splitlines() if not l.startswith("NEBIUS_API_KEY=")] if target.is_file() else []
    target.touch(mode=0o600)
    target.write_text("\n".join(kept + [f"NEBIUS_API_KEY={key}"]) + "\n", encoding="utf-8")
    print("hermes for Jure: model and key set")


def show() -> None:
    pdir = profile_dir()
    print("profile dir:", pdir)
    cfg = pdir / "config.yaml"
    if cfg.is_file():
        text = cfg.read_text(encoding="utf-8")
        m = re.search(r"(?m)^  default: (.*)$", text)
        v = re.search(r"(?m)^    model: (.*)$", text)
        print("  text model:  ", m.group(1) if m else "?")
        print("  vision model:", v.group(1) if v else "?")
    skill = pdir / "skills" / "mama-video-auto" / "SKILL.md"
    print("  skill:       ", "installed" if skill.is_file() else "MISSING")
    denv = pdir / ".env"
    if denv.is_file():
        keys = [
            line.split("=", 1)[0]
            for line in denv.read_text(encoding="utf-8").splitlines()
            if "=" in line and not line.strip().startswith("#")
        ]
        print("  .env keys:   ", keys)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--no-install", action="store_true")
    ap.add_argument("--key", action="store_true")
    args = ap.parse_args()

    env = read_env()
    if args.key:
        renew_key(env)
        return 0
    print("pipeline env:", env_path(), "(found)" if env else "(missing)")

    if args.check:
        show()
        return 0

    text_model, vision_model = sync_files(env)
    print("distribution synced:", DIST)
    print("  text model:  ", text_model)
    print("  vision model:", vision_model)

    if not args.no_install:
        install()
        prune_skills()
        write_profile_env(env)
        renew_key(env)
        if env_path().parent == Path("/etc/mama-pipeline"):
            own(env, text_model)

    print()
    show()
    return 0


if __name__ == "__main__":
    sys.exit(main())
