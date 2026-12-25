"""Sculpts the models: python3 studio/build.py [name...] [--all]. Only what has changed is made again."""
from __future__ import annotations

import ast
import hashlib
import inspect
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import cache
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
#: Set STUDIO_ONLY to a few file names, such as "farm nature", to work on those alone.
ONLY = os.environ.get("STUDIO_ONLY", "").split()
FOLDERS = ("cast", "props")
RAW = HERE / ".raw"
sys.path[:0] = [str(HERE), str(HERE / "cast"), str(HERE / "props")]
KIT = "".join((HERE / f).read_text() for f in ("clay.py", "bake.py"))


def load() -> dict:
    for folder in FOLDERS:
        for file in sorted(f for f in (HERE / folder).glob("*.py") if not ONLY or f.stem in ONLY):
            import_module(file.stem)
    from workshop import TOYS

    return TOYS


@cache
def shared_part(file: Path) -> str:
    """Everything in a file that is not itself a model, so that a change to a helper makes its models again."""
    whole = file.read_text()
    models = [n for n in ast.parse(whole).body if isinstance(n, ast.FunctionDef) and any(isinstance(d, ast.Name) and d.id == "toy" for d in n.decorator_list)]
    lines = whole.splitlines()
    for n in models:
        first = min(d.lineno for d in n.decorator_list)
        lines[first - 1 : n.end_lineno] = [""] * (n.end_lineno - first + 1)
    text = "\n".join(lines)
    # A file may lean on another one in the same way.
    others = [HERE / folder / f"{n.module}.py" for n in ast.parse(whole).body if isinstance(n, ast.ImportFrom) and n.module for folder in ("", *FOLDERS)]
    return text + "".join(shared_part(other) for other in dict.fromkeys(others) if other.exists() and other != file)


def recipe(make) -> str:
    """Changes whenever the model would."""
    text = inspect.getsource(make)
    found = "".join(hashlib.sha1(f.read_bytes()).hexdigest() for f in sorted((HERE / "found").glob("*.npz")) if f'"{f.stem}"' in text)
    return hashlib.sha1((KIT + shared_part(Path(inspect.getsourcefile(make))) + make.__name__ + text + found).encode()).hexdigest()


def build(name: str) -> tuple[str, dict, float]:
    import bake
    import stance

    start = time.time()
    model = load()[name]()
    model.name = name
    mesh = bake.bake(model)
    stance.settle(model, mesh, bake.posed)
    (RAW / f"{name}.glb").write_bytes(bake.to_glb(model, mesh))
    (RAW / "small" / f"{name}.glb").write_bytes(bake.to_glb(model, bake.thinned(mesh)))
    kind = "prop" if len(model.bones) == 1 else "toy"
    return name, {"kind": kind, "yaw": model.yaw, **({"long": True} if "quad" in model.traits or "stretch" in model.traits else {}), **({"vast": True} if "vast" in model.traits else {}), **bake.measure(model, mesh)}, time.time() - start


def main() -> None:
    toys = load()
    (RAW / "small").mkdir(parents=True, exist_ok=True)
    book = RAW / "recipes.json"
    known = json.loads(book.read_text()) if book.exists() else {}
    asked = [a for a in sys.argv[1:] if not a.startswith("--")]
    unknown = [a for a in asked if a not in toys]
    if unknown:
        sys.exit(f"There is no model called {', '.join(unknown)}.")
    recipes = {name: recipe(make) for name, make in toys.items()}
    todo = [n for n in (asked or toys) if "--all" in sys.argv or known.get(n, {}).get("recipe") != recipes[n] or not (RAW / f"{n}.glb").exists()]
    failed = []
    with ProcessPoolExecutor(4) as pool:
        jobs = {pool.submit(build, n): n for n in todo}
        for job in as_completed(jobs):
            try:
                name, facts, seconds = job.result()
                known[name] = {"recipe": recipes[name], "facts": facts}
                print(f"{name}: {facts['triangles']} triangles, {seconds:.1f}s", flush=True)
            except Exception as problem:  # Carry on with the others, and say so at the end.
                failed.append(f"{jobs[job]}: {type(problem).__name__}: {problem}")
    known = {n: known[n] for n in sorted(known) if ONLY or n in toys}
    book.write_text(json.dumps(known))
    facts = ROOT / "src/data/models.json"
    # Models that were not made this time keep the facts they had.
    models = {n: f for n, f in json.loads(facts.read_text()).items() if ONLY or n in toys} | {n: k["facts"] for n, k in known.items()}
    facts.write_text("{\n" + ",\n".join(f'  "{n}": {json.dumps(models[n])}' for n in sorted(models)) + "\n}\n")
    made = [n for n in todo if not any(f.startswith(f"{n}:") for f in failed)]
    if made:
        subprocess.run(["node", str(HERE / "pack.mjs"), str(RAW), str(ROOT / "public/models"), *made], check=True, stdout=sys.stdout)
    if failed:
        sys.exit("Could not make:\n" + "\n".join(failed))


if __name__ == "__main__":
    main()
