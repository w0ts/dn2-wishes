"""The static half of scripts/gate_affected.py (2026-12-27, the gate-cut plan, item A): what the gate's source says about
its steps, read from the text of a given revision (never imported, so an old revision can be read as it was).

- ship_gate.py: each emulator step's block (the lines that make its commands, its body and its later() call), so a
  change to ship_gate.py names the steps whose own block it touched; every other line of ship_gate.py is shared by
  every step.
- sharc_waverider_m5.py: each runner step's own lines (its `if "NAME" in steps:` block in main, and the step_* function
  that block calls), so a change there names the runner steps it touched; the rest is the runner's shared core.
- gate_sharc.py's GROUPS: a runner step's gate step (sharc:a+b).
- each step's harness scripts: those its block names, and the scripts they import, as the static map when no reuse
  record is at hand.
"""

from __future__ import annotations

import ast
import re


def _end(n: ast.AST) -> int:
    """a node's last line (ast gives it for every statement and expression parsed from text)"""
    return getattr(n, "end_lineno", None) or getattr(n, "lineno", 0)


def _str(n: ast.AST) -> str | None:
    """a string constant's value"""
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None

SCRIPT = re.compile(r"scripts/([A-Za-z0-9_/]+\.py)")
FAMILIES = ("LOADER_STEPS", "RECALL_STEPS", "F2_CHAIN_STEPS")


def _call_name(node: ast.AST) -> str | None:
    f = getattr(node, "func", None)
    return f.id if isinstance(f, ast.Name) else None


def _main(tree: ast.Module) -> ast.FunctionDef | None:
    return next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"), None)


def _assigned(tree: ast.AST, name: str) -> ast.AST | None:
    """the value of the last plain assignment NAME = ... anywhere in TREE"""
    found = None
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets):
            found = n.value
    return found


def _family_keys(tree: ast.Module, name: str) -> list[str]:
    """the keys of a module-level dict NAME (a dict literal, or a comprehension over one)"""
    v = _assigned(tree, name)
    if isinstance(v, ast.DictComp):
        v = v.generators[0].iter
        while isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute):
            v = v.func.value                    # {...}.items()
    if isinstance(v, ast.Dict):
        return [k.value for k in v.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
    return []


def family_ids(tree: ast.Module) -> dict[str, list[str]]:
    """{family name: its step ids}: LOADER_STEPS' cases are steps loader-CASE, the others' keys are steps"""
    out = {}
    for fam in FAMILIES:
        keys = _family_keys(tree, fam)
        out[fam] = [f"loader-{k}" for k in keys] if fam == "LOADER_STEPS" else keys
    return out


def _first_elems(value: ast.AST) -> list[str]:
    """the string first elements of a tuple/list of tuples"""
    out = []
    for e in getattr(value, "elts", []):
        if isinstance(e, (ast.Tuple, ast.List)) and e.elts and isinstance(e.elts[0], ast.Constant) \
                and isinstance(e.elts[0].value, str):
            out.append(e.elts[0].value)
    return out


def _sid_values(call: ast.Call, parents: dict, tree: ast.Module) -> list[str]:
    """the step ids a later() call can name: a literal, or the first element of the loop it runs in"""
    arg = call.args[0] if call.args else None
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        return [arg.value]
    if isinstance(arg, ast.Name):
        node = call
        while node in parents:
            node = parents[node]
            if isinstance(node, ast.For):
                tgt = node.target
                first = tgt.elts[0] if isinstance(tgt, ast.Tuple) and tgt.elts else tgt
                if isinstance(first, ast.Name) and first.id == arg.id:
                    it: ast.AST = node.iter
                    if isinstance(it, ast.Name):
                        it = _assigned(tree, it.id) or it
                    return _first_elems(it)
    return []


def ship_gate_blocks(src: str) -> tuple[list[tuple[int, int, list[str]]], dict[int, str]]:
    """ship_gate.py's text -> ([(first line, last line, step ids)] of each later() block, {line: step id} for the
    EMU table's rows). A block runs from the line after the previous block to the end of the statement of main's
    body (inside its try) that holds the later() call. A block whose id is not written out (a step made in a loop
    or a function) takes the ids of the step families it names (LOADER_STEPS ...) or the literals of known ids."""
    tree = ast.parse(src)
    main = _main(tree)
    if main is None:
        return [], {}
    parents = {c: p for p in ast.walk(main) for c in ast.iter_child_nodes(p)}
    body = next((n.body for n in main.body if isinstance(n, ast.Try)), main.body)
    fams = family_ids(tree)
    calls = sorted((n for n in ast.walk(main) if isinstance(n, ast.Call) and _call_name(n) == "later"),
                   key=lambda n: n.lineno)
    lines = src.splitlines()
    out: list[tuple[int, int, list[str]]] = []
    prev: int | None = None
    for k, c in enumerate(calls):
        top = next((s for s in body if s.lineno <= c.lineno <= _end(s)), None)
        nxt = calls[k + 1] if k + 1 < len(calls) else None
        end = _end(c) if (top is None or (nxt and nxt.lineno <= _end(top))) else _end(top)
        start = (prev + 1) if prev is not None else (top.lineno if top else c.lineno)
        ids = _sid_values(c, parents, tree)
        if not ids:
            text = "\n".join(lines[start - 1:end])
            ids = [i for fam, keys in fams.items() if fam in text for i in keys]
        out.append((start, end, ids))
        prev = end
    emu_rows: dict[int, str] = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "EMU" for t in n.targets):
            for e in getattr(n.value, "elts", []):
                sid = _str(e.elts[0]) if isinstance(e, ast.Tuple) and e.elts else None
                if sid:
                    for ln in range(e.lineno, _end(e) + 1):
                        emu_rows[ln] = sid
    return out, emu_rows


def ship_gate_names(src: str) -> dict[str, str]:
    """{a reuse record's name (the gate's or the cache's, as written in a later() call): its step id}, for the
    names that are literals (records made before 2026-12-27 carry no step id of their own)"""
    tree = ast.parse(src)
    main = _main(tree)
    out: dict[str, str] = {}
    if main is None:
        return out
    parents = {c: p for p in ast.walk(main) for c in ast.iter_child_nodes(p)}

    def literal(e):
        try:
            v = ast.literal_eval(e)
        except ValueError:
            if isinstance(e, ast.Name):
                v = _assigned(main, e.id)
                try:
                    return ast.literal_eval(v) if v is not None else None
                except ValueError:
                    return None
            return None
        return v if isinstance(v, str) else None

    for n in ast.walk(main):
        if isinstance(n, ast.Call) and _call_name(n) == "later" and len(n.args) >= 3:
            ids = _sid_values(n, parents, tree)
            if len(ids) == 1:
                for e in n.args[1:3]:
                    v = literal(e)
                    if v:
                        out[v] = ids[0]
    for e in getattr(_assigned(tree, "EMU"), "elts", []):
        if isinstance(e, ast.Tuple) and len(e.elts) == 2:
            try:
                sid, name = ast.literal_eval(e.elts[0]), ast.literal_eval(e.elts[1])
            except ValueError:
                continue
            out.setdefault(name, sid)
    out["unit tests"] = "unit"
    return out


def emu_ids(src: str) -> list[str]:
    """every step id ship_gate.py's EMU table, its families and its blocks name"""
    tree = ast.parse(src)
    ids = []
    for e in getattr(_assigned(tree, "EMU"), "elts", []):
        sid = _str(e.elts[0]) if isinstance(e, ast.Tuple) and e.elts else None
        if sid:
            ids.append(sid)
    for keys in family_ids(tree).values():
        ids += keys
    for _s, _e, b in ship_gate_blocks(src)[0]:
        ids += b
    return list(dict.fromkeys(ids))


def runner_default(m5_src: str) -> list[str]:
    m = re.search(r'add_argument\("--steps", default="([^"]+)"', m5_src)
    return m.group(1).split(",") if m else []


def sharc_parts(gate_sharc_src: str, m5_src: str) -> dict[str, list[str]]:
    """{gate step id 'sharc:a+b': [runner steps]}, as gate_sharc.parts() makes them"""
    want = runner_default(m5_src)
    groups = ast.literal_eval(_assigned(ast.parse(gate_sharc_src), "GROUPS") or ast.Tuple(elts=[]))
    parts = [[s for s in g if s in want] for g in groups]
    parts = [g for g in parts if g]
    left = [s for s in want if not any(s in g for g in parts)]
    if left:
        parts.append(left)
    return {"sharc:" + "+".join(p): p for p in parts}


def m5_blocks(m5_src: str) -> list[tuple[int, int, set[str]]]:
    """sharc_waverider_m5.py's text -> [(first, last, runner steps)]: main's `if "NAME" in steps:` blocks (NAME), and
    each top-level step_* function (the runner steps whose block calls it). Lines in none of them are shared."""
    tree = ast.parse(m5_src)
    lines = m5_src.splitlines()
    blocks: list[tuple[int, int, set[str]]] = []
    dispatch: list[tuple[str, str]] = []        # (runner step, its block's text)
    main = _main(tree)
    for n in ast.walk(main) if main else ():
        if isinstance(n, ast.If) and isinstance(n.test, ast.Compare) and len(n.test.ops) == 1 \
                and isinstance(n.test.ops[0], ast.In) and _str(n.test.left) \
                and isinstance(n.test.comparators[0], ast.Name) and n.test.comparators[0].id == "steps":
            name = _str(n.test.left) or ""
            end = _end(n.body[-1])
            blocks.append((n.lineno, end, {name}))
            dispatch.append((name, "\n".join(lines[n.lineno - 1:end])))
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name.startswith("step_"):
            users = {name for name, text in dispatch if re.search(rf"\b{n.name}\(", text)}
            if users:
                blocks.append((n.lineno, _end(n), users))
    return blocks


def module_file(mod: str, exists) -> str | None:
    """a module name -> its file in the tree (scripts/, scripts/emulib/, src/), EXISTS(path) says which are there"""
    rel = mod.replace(".", "/")
    for cand in (f"scripts/{rel}.py", f"scripts/{rel}/__init__.py", f"src/{rel}.py", f"src/{rel}/__init__.py"):
        if exists(cand):
            return cand
    return None


def imports_of(src: str) -> list[str]:
    """the modules a script's text imports (import, from, importlib.import_module("x"))"""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            out.append(n.module)
            out += [f"{n.module}.{a.name}" for a in n.names]
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "import_module" \
                and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            out.append(n.args[0].value)
    return out


def harness_closure(start: list[str], read, exists, memo: dict | None = None) -> tuple[set[str], set[str]]:
    """the scripts START (tree paths) and every script of scripts/ they import, transitively -> (scripts, the src/
    modules those scripts import directly). READ(path) -> text or None; dnfw's own imports are not followed. MEMO:
    {path: its imported files} kept between calls (one parse a script)"""
    memo = {} if memo is None else memo
    seen, mods, todo = set(), set(), list(start)
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        if f not in memo:
            text = read(f)
            memo[f] = None if text is None else [p for p in (module_file(m, exists) for m in imports_of(text)) if p]
        if memo[f] is None:
            continue
        seen.add(f)
        for path in memo[f]:
            if path.startswith("scripts/"):
                todo.append(path)
            else:
                mods.add(path)
    return seen, mods


def block_scripts(text: str) -> list[str]:
    """the scripts a block of ship_gate.py names (scripts/x.py)"""
    return sorted({"scripts/" + m for m in SCRIPT.findall(text)})


C_KEYWORDS = {"if", "for", "while", "switch", "return", "sizeof", "static", "inline", "const", "struct", "union",
              "unsigned", "signed", "void", "int", "char", "short", "long", "else", "case", "default", "break"}
C_DEF = re.compile(r"^[A-Za-z_][\w \t\*]*?\b([A-Za-z_]\w*)\s*\([^;]*$")
ASM_DEF = re.compile(r"^\s*\.globl\s+([A-Za-z_]\w*)|^([A-Za-z_]\w*):")
DEFINE = re.compile(r"^\s*#\s*define\s+([A-Za-z_]\w*)")
HUNK_CTX = re.compile(r"\b([A-Za-z_]\w*)\s*\(")


def changed_symbols(path: str, header_ctx: list[str], lines: list[str]) -> set[str]:
    """the firmware symbols a diff of PATH touched: the functions its hunks sit in (git's hunk headers), and the
    functions, labels and #defines its changed lines define. Only names with an underscore and 5 characters or more
    (the firmware's own: mk2_type, vc_one_voice, WT_VOICES): a plain word (snapshot, store) is in every harness."""
    out = set()
    for ctx in header_ctx:
        m = HUNK_CTX.search(ctx)
        if m and m.group(1) not in C_KEYWORDS:
            out.add(m.group(1))
    for ln in lines:
        for rx in (C_DEF, ASM_DEF, DEFINE):
            m = rx.match(ln)
            if m:
                name = next(g for g in m.groups() if g) if m.groups() else m.group(0)
                if name not in C_KEYWORDS:
                    out.add(name)
    return {s for s in out if len(s) >= 5 and "_" in s.strip("_")}
