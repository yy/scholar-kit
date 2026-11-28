#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["sympy"]
# ///
"""SymPy verification helper for math derivations."""

import cmath
import random
import re
import sys

from sympy import (
    Integer,
    Symbol,
    sympify,
    simplify,
    expand,
    expand_log,
    diff,
    integrate,
    limit,
    series,
    solve,
)

# SymPy reserved symbols that conflict with common variable names
# E=Euler's number, I=imaginary unit, S=singleton, N=numeric eval, O=big-O
SYMPY_RESERVED = {"E", "I", "S", "N", "O"}

# Assumption flags accepted on the command line (`--positive x,n`)
ASSUMPTION_FLAGS = ("positive", "nonnegative", "real", "integer")

NUMERIC_SAMPLES = 20
NUMERIC_DIGITS = 30


def _make_local_dict(expr_str: str, assumptions: dict | None = None) -> dict:
    """Map names to Symbols: reserved names become plain variables, and
    names with assumptions become Symbols carrying them."""
    local_dict = {}
    for name in SYMPY_RESERVED:
        if re.search(r"\b" + name + r"\b", expr_str):
            local_dict[name] = Symbol(name)
    for name, kwargs in (assumptions or {}).items():
        local_dict[name] = Symbol(name, **kwargs)
    return local_dict


def safe_sympify(expr: str, assumptions: dict | None = None):
    """Sympify with handling for reserved symbol names and assumptions."""
    return sympify(expr, locals=_make_local_dict(expr, assumptions))


def _parse(exprs: list[str], var: str | None, assumptions: dict | None):
    """Parse expressions and a variable name against one shared symbol table."""
    local_dict = _make_local_dict(" ".join(exprs + [var or ""]), assumptions)
    parsed = [sympify(e, locals=local_dict) for e in exprs]
    v = local_dict.get(var, Symbol(var)) if var else None
    return parsed, v


def _assumption_note(assumptions: dict | None) -> str:
    if not assumptions:
        return ""
    parts = [f"{name} {' '.join(kw)}" for name, kw in assumptions.items()]
    return f" (assuming {', '.join(parts)})"


def _sample_value(sym: Symbol, rng: random.Random):
    """Random value consistent with a symbol's assumptions; real by default."""
    if sym.is_integer:
        low = 1 if sym.is_positive else 0 if sym.is_nonnegative else -10
        return Integer(rng.randint(low, 10))
    if sym.is_positive:
        return rng.uniform(0.1, 5)
    if sym.is_nonnegative:
        return rng.uniform(0, 5)
    return rng.uniform(-5, 5)


def numeric_check(e1, e2, samples: int = NUMERIC_SAMPLES, seed: int = 0):
    """Compare e1 and e2 at random points.

    Returns (tried, counterexample); counterexample is (point, lhs, rhs)
    or None. Points where either side is undefined or non-numeric are
    skipped, so `tried` can be less than `samples`.
    """
    rng = random.Random(seed)
    free = sorted((e1 - e2).free_symbols, key=str)
    tried = 0
    for _ in range(samples if free else 1):
        point = {sym: _sample_value(sym, rng) for sym in free}
        try:
            lhs = complex(e1.evalf(NUMERIC_DIGITS, subs=point))
            rhs = complex(e2.evalf(NUMERIC_DIGITS, subs=point))
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if not (cmath.isfinite(lhs) and cmath.isfinite(rhs)):
            continue
        tried += 1
        if abs(lhs - rhs) > 1e-12 * max(1.0, abs(lhs), abs(rhs)):
            return tried, (point, lhs, rhs)
    return tried, None


def _fmt(z: complex) -> str:
    return f"{z.real:.6g}" if abs(z.imag) < 1e-12 else f"{z:.6g}"


def check_equal(expr1: str, expr2: str, assumptions: dict | None = None) -> None:
    """Check if two expressions are equivalent: symbolically, else numerically."""
    (e1, e2), _ = _parse([expr1, expr2], None, assumptions)
    note = _assumption_note(assumptions)
    diff_result = simplify(e1 - e2)
    if diff_result == 0:
        print(f"✓ {expr1} = {expr2}{note}")
        return

    tried, counterexample = numeric_check(e1, e2)
    if counterexample:
        point, lhs, rhs = counterexample
        at = ", ".join(f"{sym}={_fmt(complex(val))}" for sym, val in point.items())
        print(f"✗ Not equal{note}. Difference: {diff_result}")
        print(f"  Counterexample: {at or 'constants'} gives {_fmt(lhs)} vs {_fmt(rhs)}")
    elif tried == 0:
        print(
            f"? Inconclusive{note}. SymPy left difference {diff_result}, "
            "and it could not be evaluated numerically."
        )
    else:
        free = (e1 - e2).free_symbols
        where = f"{tried} random points" if free else "numeric evaluation"
        unassumed = sorted(str(s) for s in free if str(s) not in (assumptions or {}))
        reals = f"; {', '.join(unassumed)} sampled as reals" if unassumed else ""
        print(
            f"≈ Numerically equal ({where}, {NUMERIC_DIGITS} digits){note}. "
            f"Not a symbolic proof{reals}."
        )
        print(f"  SymPy left difference: {diff_result}")


def derive(expr: str, var: str = "x", assumptions: dict | None = None) -> None:
    """Compute derivative."""
    (e,), v = _parse([expr], var, assumptions)
    print(f"d/d{var}[{e}] = {simplify(diff(e, v))}")


def integrate_expr(expr: str, var: str = "x", assumptions: dict | None = None) -> None:
    """Compute integral."""
    (e,), v = _parse([expr], var, assumptions)
    print(f"∫ {e} d{var} = {integrate(e, v)}")


def simp(expr: str, assumptions: dict | None = None) -> None:
    """Simplify expression."""
    e = safe_sympify(expr, assumptions)
    print(f"Original:   {e}")
    print(f"Simplified: {simplify(e)}")
    print(f"Expanded:   {expand(e)}")
    # Try additional simplifications if relevant
    try:
        el = expand_log(e, force=True)
        if el != e:
            print(f"Log expand: {el}")
    except Exception:
        pass


def solve_expr(expr: str, var: str = "x", assumptions: dict | None = None) -> None:
    """Solve equation (expr = 0)."""
    (e,), v = _parse([expr], var, assumptions)
    print(f"Solutions to {e} = 0: {solve(e, v)}")


def limit_expr(
    expr: str,
    var: str = "x",
    point: str = "0",
    direction: str = "+",
    assumptions: dict | None = None,
) -> None:
    """Compute a limit. direction: '+' (default), '-', or '+-' (two-sided)."""
    (e, p), v = _parse([expr, point], var, assumptions)
    side = "" if p.is_infinite or direction == "+-" else direction
    print(f"lim {var}→{p}{side} {e} = {limit(e, v, p, dir=direction)}")


def series_expr(
    expr: str,
    var: str = "x",
    point: str = "0",
    order: str = "6",
    assumptions: dict | None = None,
) -> None:
    """Series expansion around a point (use 'oo' for asymptotics)."""
    (e, p), v = _parse([expr, point], var, assumptions)
    print(f"{e} = {series(e, v, p, int(order))}  ({var}→{p})")


COMMANDS = {
    # name: (function, min positional args, max positional args)
    "eq": (check_equal, 2, 2),
    "diff": (derive, 1, 2),
    "int": (integrate_expr, 1, 2),
    "simp": (simp, 1, 1),
    "solve": (solve_expr, 1, 2),
    "limit": (limit_expr, 1, 4),
    "series": (series_expr, 1, 4),
}

USAGE = """Usage: verify.py <command> <args...> [--positive x,y] [--nonnegative ...] [--real ...] [--integer ...]
Commands:
  eq EXPR1 EXPR2                  equality (symbolic, else numeric spot-check)
  diff EXPR [VAR]                 derivative
  int EXPR [VAR]                  indefinite integral
  simp EXPR                       simplify/expand
  solve EXPR [VAR]                solve EXPR = 0
  limit EXPR [VAR] [POINT] [DIR]  limit; POINT may be oo or -oo; DIR +, -, or +-
  series EXPR [VAR] [POINT] [N]   series to order N (default 6); POINT oo for asymptotics"""


def parse_argv(argv: list[str]) -> tuple[dict, list[str]]:
    """Split argv into {symbol: {assumption: True}} and positional args.

    Only the exact assumption flags are treated as options, so expressions
    that start with '-' (e.g. "-x") and points like "-oo" stay positional.
    """
    assumptions: dict = {}
    positional = []
    it = iter(argv)
    for arg in it:
        flag, _, inline = arg.removeprefix("--").partition("=")
        if not arg.startswith("--") or flag not in ASSUMPTION_FLAGS:
            positional.append(arg)
            continue
        names = inline or next(it, "")
        if not names:
            raise SystemExit(f"--{flag} needs symbol names, e.g. --{flag} x,n")
        for name in filter(None, (n.strip() for n in names.split(","))):
            assumptions.setdefault(name, {})[flag] = True
    return assumptions, positional


def main(argv: list[str]) -> int:
    assumptions, args = parse_argv(argv)
    if not args or args[0] not in COMMANDS:
        if args:
            print(f"Unknown command: {args[0]}")
        print(USAGE)
        return 1
    func, lo, hi = COMMANDS[args[0]]
    rest = args[1:]
    if not lo <= len(rest) <= hi:
        count = lo if lo == hi else f"{lo}–{hi}"
        print(f"{args[0]} takes {count} arguments, got {len(rest)}\n{USAGE}")
        return 1
    func(*rest, assumptions=assumptions or None)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
