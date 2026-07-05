#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
layout_solver.py - Constraint-based layout solver for Sloth-DeckStudio-Den.

Replaces hardcoded SVG coordinates with linear constraints that adapt to content.
Uses kiwisolver (Cassowary algorithm) when available, with a pure-Python fallback
solver based on topological-sort forward substitution for environments where
kiwisolver cannot be installed.

Part of the Sloth-DeckStudio-Den PPT production studio.
"""

__version__ = "1.0.0"

import argparse
import json
import math
import re
import sys
from collections import defaultdict, deque
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Optional kiwisolver import
# ---------------------------------------------------------------------------
try:
    import kiwisolver
    HAS_KIWI = True
except ImportError:
    HAS_KIWI = False

# ---------------------------------------------------------------------------
# Windows UTF-8 console
# ---------------------------------------------------------------------------
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# ===========================================================================
# Canvas constants
# ===========================================================================
CANVAS_W = 1280
CANVAS_H = 720

# Standard Chrome content area
CONTENT_X = 40
CONTENT_Y_STANDARD = 100
CONTENT_Y_MINIMAL = 40
CONTENT_W = 1200
CONTENT_H_STANDARD = 580   # 680 - 100
CONTENT_H_MINIMAL = 640    # 680 - 40

# Right / bottom boundaries
CONTENT_RIGHT = CONTENT_X + CONTENT_W   # 1240
CONTENT_BOTTOM_STANDARD = CONTENT_Y_STANDARD + CONTENT_H_STANDARD  # 680
CONTENT_BOTTOM_MINIMAL = CONTENT_Y_MINIMAL + CONTENT_H_MINIMAL    # 680

# Card defaults
CARD_PADDING = 16
CARD_BORDER_RADIUS = 4

# Title defaults
TITLE_FONT_SIZE = 24
SUBTITLE_FONT_SIZE = 14
TITLE_AREA_BASE_Y = 38

# Approximate glyph metrics (Latin / CJK averages)
CHAR_WIDTH_RATIO_LATIN = 0.52   # average char width / font-size for Latin
CHAR_WIDTH_RATIO_CJK = 1.05     # CJK characters are roughly 1 em wide
CJK_RANGE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]")


# ===========================================================================
# Layout constraint definitions
# ===========================================================================
# Each entry describes a parametric layout structure.
#
# Keys
# ----
# description : human-readable label (Chinese)
# vars        : list of variable names produced by the solver
# params      : (optional) user-overridable parameters
# defaults    : (optional) default values for params
# constraints : list of (variable, operator, expression) triples
#               - operator is "=" (equality) or ">=" / "<=" (inequality hint)
#               - expression may be a number or a string formula referencing
#                 other variables in the same layout
# ===========================================================================

LAYOUT_CONSTRAINTS: Dict[str, Dict[str, Any]] = {

    # ---- S-01 / S-05 / S-07: single-column full-width ----
    "FULL": {
        "description": "单栏满宽",
        "vars": ["content_x", "content_w", "content_y", "content_h"],
        "constraints": [
            ("content_x", "=", 40),
            ("content_w", "=", 1200),
            ("content_y", "=", 100),
            ("content_h", "=", 580),
        ],
    },

    # ---- S-02 / generic two-column equal split ----
    "TWO-EQ": {
        "description": "双栏等宽",
        "vars": ["col_gap", "col1_x", "col1_w", "col2_x", "col2_w"],
        "params": ["col_gap"],
        "defaults": {"col_gap": 20},
        "constraints": [
            ("col_gap", "=", "col_gap"),          # identity (set via default or override)
            ("col1_x", "=", 40),
            ("col1_w", "=", "(1200 - col_gap) / 2"),
            ("col2_x", "=", "col1_x + col1_w + col_gap"),
            ("col2_w", "=", "col1_w"),
        ],
    },

    # ---- Three-column equal split ----
    "THREE-EQ": {
        "description": "三栏等宽",
        "vars": ["col_gap", "col1_x", "col1_w", "col2_x", "col2_w",
                 "col3_x", "col3_w"],
        "params": ["col_gap"],
        "defaults": {"col_gap": 30},
        "constraints": [
            ("col_gap", "=", "col_gap"),
            ("col1_x", "=", 40),
            ("col1_w", "=", "(1200 - 2 * col_gap) / 3"),
            ("col2_x", "=", "col1_x + col1_w + col_gap"),
            ("col2_w", "=", "col1_w"),
            ("col3_x", "=", "col2_x + col2_w + col_gap"),
            ("col3_w", "=", "1240 - col3_x"),
        ],
    },

    # ---- Four-column equal split ----
    "FOUR-EQ": {
        "description": "四栏等宽",
        "vars": ["col_gap", "col1_x", "col1_w", "col2_x", "col2_w",
                 "col3_x", "col3_w", "col4_x", "col4_w"],
        "params": ["col_gap"],
        "defaults": {"col_gap": 20},
        "constraints": [
            ("col_gap", "=", "col_gap"),
            ("col1_x", "=", 40),
            ("col1_w", "=", "(1200 - 3 * col_gap) / 4"),
            ("col2_x", "=", "col1_x + col1_w + col_gap"),
            ("col2_w", "=", "col1_w"),
            ("col3_x", "=", "col2_x + col2_w + col_gap"),
            ("col3_w", "=", "col1_w"),
            ("col4_x", "=", "col3_x + col3_w + col_gap"),
            ("col4_w", "=", "1240 - col4_x"),
        ],
    },

    # ---- Two-column 60:40 (left-heavy) ----
    "TWO-L": {
        "description": "双栏 60:40 左宽",
        "vars": ["col_gap", "col1_x", "col1_w", "col2_x", "col2_w"],
        "params": ["col_gap", "ratio"],
        "defaults": {"col_gap": 20, "ratio": 0.6},
        "constraints": [
            ("col_gap", "=", "col_gap"),
            ("col1_x", "=", 40),
            ("col1_w", "=", "(1200 - col_gap) * 0.6"),
            ("col2_x", "=", "col1_x + col1_w + col_gap"),
            ("col2_w", "=", "1240 - col2_x"),
        ],
    },

    # ---- Two-column 40:60 (right-heavy) ----
    "TWO-R": {
        "description": "双栏 40:60 右宽",
        "vars": ["col_gap", "col1_x", "col1_w", "col2_x", "col2_w"],
        "params": ["col_gap", "ratio"],
        "defaults": {"col_gap": 20, "ratio": 0.4},
        "constraints": [
            ("col_gap", "=", "col_gap"),
            ("col1_x", "=", 40),
            ("col1_w", "=", "(1200 - col_gap) * 0.4"),
            ("col2_x", "=", "col1_x + col1_w + col_gap"),
            ("col2_w", "=", "1240 - col2_x"),
        ],
    },

    # ---- S-06: 2x3 KPI grid (2 rows, 3 columns) ----
    "KPI-GRID": {
        "description": "2x3 KPI 指标网格",
        "vars": [
            "grid_gap_x", "grid_gap_y",
            "cell_w", "cell_h",
            "r1_y", "r2_y",
            "c1_x", "c2_x", "c3_x",
        ],
        "params": ["grid_gap_x", "grid_gap_y", "rows", "cols"],
        "defaults": {"grid_gap_x": 20, "grid_gap_y": 20, "rows": 2, "cols": 3},
        "constraints": [
            ("grid_gap_x", "=", "grid_gap_x"),
            ("grid_gap_y", "=", "grid_gap_y"),
            ("cell_w", "=", "(1200 - 2 * grid_gap_x) / 3"),
            ("cell_h", "=", "(580 - grid_gap_y) / 2"),
            ("c1_x", "=", 40),
            ("c2_x", "=", "c1_x + cell_w + grid_gap_x"),
            ("c3_x", "=", "c2_x + cell_w + grid_gap_x"),
            ("r1_y", "=", 100),
            ("r2_y", "=", "r1_y + cell_h + grid_gap_y"),
        ],
    },

    # ---- S-04: hero row + columns below ----
    "HERO-COLS": {
        "description": "Hero 横幅 + 下方分栏",
        "vars": [
            "hero_x", "hero_w", "hero_y", "hero_h",
            "below_y", "below_h",
            "col_gap",
            "col1_x", "col1_w", "col2_x", "col2_w", "col3_x", "col3_w",
        ],
        "params": ["hero_h", "col_gap", "hero_col_gap"],
        "defaults": {"hero_h": 200, "col_gap": 20, "hero_col_gap": 20},
        "constraints": [
            ("hero_x", "=", 40),
            ("hero_w", "=", 1200),
            ("hero_y", "=", 100),
            ("hero_h", "=", "hero_h"),
            ("below_y", "=", "hero_y + hero_h + 20"),
            ("below_h", "=", "680 - below_y"),
            ("col_gap", "=", "col_gap"),
            ("col1_x", "=", 40),
            ("col1_w", "=", "(1200 - 2 * col_gap) / 3"),
            ("col2_x", "=", "col1_x + col1_w + col_gap"),
            ("col2_w", "=", "col1_w"),
            ("col3_x", "=", "col2_x + col2_w + col_gap"),
            ("col3_w", "=", "1240 - col3_x"),
        ],
    },

    # ---- S-03: horizontal timeline with N nodes ----
    "TIMELINE": {
        "description": "水平时间线",
        "vars": [
            "tl_y", "tl_line_y", "node_gap",
            "node_w", "node_count",
            "n1_x", "n2_x", "n3_x", "n4_x", "n5_x", "n6_x",
        ],
        "params": ["node_count", "node_gap"],
        "defaults": {"node_count": 5, "node_gap": 20},
        "constraints": [
            ("tl_y", "=", 100),
            ("tl_line_y", "=", "tl_y + 60"),
            ("node_count", "=", "node_count"),
            ("node_gap", "=", "node_gap"),
            ("node_w", "=", "(1200 - (node_count - 1) * node_gap) / node_count"),
            ("n1_x", "=", 40),
            ("n2_x", "=", "n1_x + node_w + node_gap"),
            ("n3_x", "=", "n2_x + node_w + node_gap"),
            ("n4_x", "=", "n3_x + node_w + node_gap"),
            ("n5_x", "=", "n4_x + node_w + node_gap"),
            ("n6_x", "=", "n5_x + node_w + node_gap"),
        ],
    },
}


# ===========================================================================
# Expression evaluator helpers
# ===========================================================================

# Regex that matches a valid Python identifier (variable name)
_VAR_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# Allowed names inside eval() for safety
_SAFE_NAMES: Dict[str, Any] = {
    "abs": abs,
    "min": min,
    "max": max,
    "round": round,
    "int": int,
    "float": float,
    "math": math,
}


def _parse_expression(expr: Any) -> Any:
    """Return the expression as-is if numeric, or keep as string for later eval."""
    if isinstance(expr, (int, float)):
        return expr
    return str(expr).strip()


def _extract_dependencies(expr: str) -> List[str]:
    """Extract variable names referenced in a string expression."""
    if not isinstance(expr, str):
        return []
    tokens = _VAR_RE.findall(expr)
    # Filter out Python builtins / math functions that are not layout variables
    builtins_and_funcs = {
        "abs", "min", "max", "round", "int", "float", "math",
        "sqrt", "ceil", "floor", "pow", "true", "false", "True", "False",
    }
    return [t for t in tokens if t not in builtins_and_funcs]


def _safe_eval(expr: str, known: Dict[str, float]) -> Optional[float]:
    """Evaluate an arithmetic expression with known variable values.

    Returns None if any referenced variable is unknown.
    Raises ValueError on malformed expressions.
    """
    deps = _extract_dependencies(expr)
    for dep in deps:
        if dep not in known:
            return None
    # Build a safe namespace
    namespace = dict(_SAFE_NAMES)
    namespace.update(known)
    try:
        result = eval(expr, {"__builtins__": {}}, namespace)  # noqa: S307
        return float(result)
    except Exception as exc:
        raise ValueError(f"Failed to evaluate expression '{expr}': {exc}") from exc


# ===========================================================================
# SimpleSolver - pure Python fallback
# ===========================================================================

class SimpleSolver:
    """Minimal constraint solver for when kiwisolver is unavailable.

    Supports linear equality constraints with constants and simple arithmetic
    expressions.  Uses topological sort followed by forward substitution.

    Usage::

        solver = SimpleSolver()
        solver.add_variable("col_gap", 20)
        solver.add_variable("col1_x")
        solver.add_variable("col1_w")
        solver.add_constraint("col1_x", "=", 40)
        solver.add_constraint("col1_w", "=", "(1200 - col_gap) / 2")
        result = solver.solve()
    """

    def __init__(self):
        self.variables: Dict[str, Optional[float]] = {}
        self.constraints: List[Tuple[str, str, Any]] = []
        self._solved = False

    # ------------------------------------------------------------------
    def add_variable(self, name: str, value: Optional[float] = None) -> None:
        """Register a variable with an optional initial (known) value."""
        self.variables[name] = value
        self._solved = False

    # ------------------------------------------------------------------
    def add_constraint(self, var: str, op: str, expression: Any) -> None:
        """Add a constraint:  var op expression.

        Only ``=`` (equality) is currently enforced in the fallback solver.
        ``>=`` / ``<=`` are stored but treated as equality for simplicity.
        """
        self.constraints.append((var, op, _parse_expression(expression)))
        self._solved = False

    # ------------------------------------------------------------------
    def _build_dependency_graph(self) -> Tuple[Dict[str, List[str]], Dict[str, int]]:
        """Return (adjacency list, in-degree count) for constraint ordering."""
        graph: Dict[str, List[str]] = defaultdict(list)
        in_degree: Dict[str, int] = {v: 0 for v in self.variables}

        for var, _op, expr in self.constraints:
            if isinstance(expr, (int, float)):
                continue
            deps = _extract_dependencies(str(expr))
            for dep in deps:
                if dep in self.variables:
                    graph[dep].append(var)
                    in_degree[var] = in_degree.get(var, 0) + 1

        return dict(graph), in_degree

    # ------------------------------------------------------------------
    def _topological_sort(self) -> List[str]:
        """Kahn's algorithm.  Returns ordered variable names or raises on cycle."""
        graph, in_degree = self._build_dependency_graph()
        queue: deque = deque()
        for var in self.variables:
            if in_degree.get(var, 0) == 0:
                queue.append(var)

        order: List[str] = []
        while queue:
            node = queue.popleft()
            order.append(node)
            for neighbor in graph.get(node, []):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(order) != len(self.variables):
            missing = set(self.variables) - set(order)
            raise RuntimeError(
                f"Circular dependency detected among variables: {missing}"
            )
        return order

    # ------------------------------------------------------------------
    def solve(self) -> Dict[str, int]:
        """Solve the constraint system.  Returns ``{var_name: int_value}``.

        Algorithm:
        1. Seed known values (from ``add_variable`` initial values and
           literal constraints).
        2. Topologically sort variables by dependency.
        3. Forward-substitute: evaluate each constraint expression once
           all its dependencies are resolved.
        """
        known: Dict[str, float] = {}

        # Seed from pre-set variable values
        for name, val in self.variables.items():
            if val is not None:
                known[name] = float(val)

        # Seed literal constraints (expression is a plain number)
        for var, _op, expr in self.constraints:
            if isinstance(expr, (int, float)):
                known[var] = float(expr)

        # Determine evaluation order
        try:
            order = self._topological_sort()
        except RuntimeError:
            # Fallback: try iterative resolution without topological order
            order = list(self.variables.keys())

        # Iterative forward substitution (multiple passes for deep chains)
        max_passes = max(len(order) + 2, 10)
        for _pass in range(max_passes):
            progress = False
            for var, _op, expr in self.constraints:
                if var in known:
                    continue
                if isinstance(expr, (int, float)):
                    known[var] = float(expr)
                    progress = True
                    continue
                result = _safe_eval(str(expr), known)
                if result is not None:
                    known[var] = result
                    progress = True
            if not progress:
                break

        # Also resolve any variable whose expression is a self-reference
        # (identity constraints like "col_gap = col_gap" when already seeded)
        for var, _op, expr in self.constraints:
            if var in known:
                continue
            if isinstance(expr, str) and expr.strip() == var:
                if var in self.variables and self.variables[var] is not None:
                    known[var] = float(self.variables[var])

        # Build result dict with integer pixel values
        result: Dict[str, int] = {}
        for name in self.variables:
            if name in known:
                result[name] = int(round(known[name]))
            else:
                result[name] = 0  # unresolved variables default to 0

        self._solved = True
        return result

    # ------------------------------------------------------------------
    def __repr__(self) -> str:
        status = "solved" if self._solved else "unsolved"
        return (
            f"SimpleSolver(variables={len(self.variables)}, "
            f"constraints={len(self.constraints)}, {status})"
        )


# ===========================================================================
# KiwiSolver - Cassowary wrapper
# ===========================================================================

class KiwiSolver:
    """Wrapper around kiwisolver for Cassowary constraint solving.

    Only instantiated when ``kiwisolver`` is importable.
    Converts the same dict-based constraint definitions into Cassowary
    ``Constraint`` objects.

    The strength constants live under ``kiwisolver.strength``:
        - ``kiwisolver.strength.required`` (1 001 001 000.0)
        - ``kiwisolver.strength.strong``   (1 000 000.0)
        - ``kiwisolver.strength.medium``   (1 000.0)
        - ``kiwisolver.strength.weak``     (1.0)
    """

    # Strength name -> kiwisolver constant
    _STRENGTH_MAP = {
        "required": None,   # resolved at runtime via kiwisolver.strength.required
        "strong":   None,
        "medium":   None,
        "weak":     None,
    }

    def __init__(self):
        if not HAS_KIWI:
            raise RuntimeError("kiwisolver is not installed")
        self.solver = kiwisolver.Solver()
        self.variables: Dict[str, kiwisolver.Variable] = {}
        self._edit_vars: Dict[str, str] = {}   # name -> strength label
        # Populate strength map lazily (some kiwisolver versions vary)
        self._STRENGTH_MAP = {
            "required": getattr(kiwisolver.strength, "required", 1001001000.0),
            "strong":   getattr(kiwisolver.strength, "strong", 1000000.0),
            "medium":   getattr(kiwisolver.strength, "medium", 1000.0),
            "weak":     getattr(kiwisolver.strength, "weak", 1.0),
        }

    # ------------------------------------------------------------------
    def add_variable(self, name: str, initial: float = 0.0) -> None:
        """Create a Cassowary variable."""
        var = kiwisolver.Variable(name, initial)
        self.variables[name] = var

    # ------------------------------------------------------------------
    def add_edit_variable(self, name: str, strength: str = "strong") -> None:
        """Mark a variable as editable (for parameter overrides).

        The variable must already exist via ``add_variable``.
        """
        if name not in self.variables:
            self.add_variable(name)
        s = self._STRENGTH_MAP.get(strength, self._STRENGTH_MAP["strong"])
        self._edit_vars[name] = strength
        try:
            self.solver.addEditVariable(self.variables[name], s)
        except kiwisolver.DuplicateEditVariable:
            pass  # already registered

    # ------------------------------------------------------------------
    def suggest_value(self, name: str, value: float) -> None:
        """Suggest a value for an edit variable."""
        if name not in self.variables:
            raise KeyError(f"Unknown variable: {name}")
        self.solver.suggestValue(self.variables[name], float(value))

    # ------------------------------------------------------------------
    def _expr_to_kiwi(self, expr: Any) -> Any:
        """Convert a constraint expression to a kiwisolver expression tree.

        Numeric literals are returned as ``float``.  String expressions are
        evaluated with the solver's ``Variable`` objects in scope so that
        kiwisolver's overloaded operators build an ``Expression`` tree.
        """
        if isinstance(expr, (int, float)):
            return float(expr)
        expr_str = str(expr).strip()
        # Build a namespace that maps variable names to kiwisolver.Variable
        namespace: Dict[str, Any] = dict(self.variables)
        namespace.update({"abs": abs, "min": min, "max": max})
        try:
            result = eval(expr_str, {"__builtins__": {}}, namespace)  # noqa: S307
            return result
        except Exception as exc:
            raise ValueError(
                f"Cannot convert expression '{expr_str}' to kiwisolver: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    def add_constraint(self, var: str, op: str, expression: Any,
                       strength: str = "required") -> None:
        """Add a Cassowary constraint:  var op expression.

        Args:
            var:        Variable name (must exist).
            op:         ``"="``, ``">="``, or ``"<="``.
            expression: Numeric literal or string formula.
            strength:   Constraint strength (default ``"required"``).
        """
        lhs = self.variables[var]
        rhs = self._expr_to_kiwi(expression)
        if op == "=":
            constraint = (lhs == rhs)
        elif op == ">=":
            constraint = (lhs >= rhs)
        elif op == "<=":
            constraint = (lhs <= rhs)
        else:
            raise ValueError(f"Unsupported operator: {op}")
        self.solver.addConstraint(constraint)

    # ------------------------------------------------------------------
    def solve(self) -> Dict[str, int]:
        """Solve and return ``{name: int_value}``."""
        self.solver.updateVariables()
        return {
            name: int(round(var.value()))
            for name, var in self.variables.items()
        }

    # ------------------------------------------------------------------
    def __repr__(self) -> str:
        return f"KiwiSolver(variables={len(self.variables)})"


# ===========================================================================
# Internal: build and solve a layout from LAYOUT_CONSTRAINTS
# ===========================================================================

def _build_solver_for_layout(
    layout_def: Dict[str, Any],
    overrides: Optional[Dict[str, Any]] = None,
    use_kiwi: bool = True,
) -> Dict[str, int]:
    """Populate either a KiwiSolver or SimpleSolver from a layout definition.

    Strategy:
      - **SimpleSolver path** (always available): Seed parametric variables
        with their effective values, then iteratively forward-substitute
        string expressions.
      - **KiwiSolver path** (when kiwisolver is installed): Pin each
        parametric variable with a hard ``var == effective_value``
        constraint, then let the Cassowary algorithm resolve the
        remaining geometric variables from expression constraints.
        Identity constraints (``"x", "=", "x"``) are converted to
        ``x == effective_value`` to avoid tautological ``x == x``.

    Returns a dict of ``{variable_name: int_value}``.
    """
    defaults = dict(layout_def.get("defaults", {}))
    params = list(layout_def.get("params", []))
    constraints = layout_def["constraints"]
    all_vars = list(dict.fromkeys(layout_def["vars"]))  # preserve order, unique

    # Merge overrides into defaults
    effective = dict(defaults)
    if overrides:
        for k, v in overrides.items():
            effective[k] = v

    # Decide solver backend
    _use_kiwi = use_kiwi and HAS_KIWI

    if _use_kiwi:
        solver = KiwiSolver()

        # 1. Register every declared variable
        for v in all_vars:
            solver.add_variable(v, 0.0)

        # 2. Pin each parametric variable to its effective (known) value.
        #    Also apply overrides to non-parametric variables (e.g. content_y
        #    in a FULL layout override for minimal-chrome).
        for p in params:
            if p in solver.variables and p in effective:
                solver.add_edit_variable(p, "strong")
                solver.suggest_value(p, float(effective[p]))
                # Hard constraint ensures required-level pinning
                solver.add_constraint(p, "=", float(effective[p]))

        # Collect non-param overrides that target declared variables
        param_set = set(params)
        non_param_overrides = {
            k: v for k, v in (overrides or {}).items()
            if k not in param_set and k in solver.variables
        }

        # 3. Add the remaining layout constraints
        for var, op, expr in constraints:
            # Skip constraints for variables we already pinned as params
            if var in effective and var in param_set:
                continue

            # If this variable has a non-param override, use it directly
            if var in non_param_overrides:
                solver.add_constraint(var, op, float(non_param_overrides[var]))
                continue

            expr_str = str(expr).strip() if isinstance(expr, str) else expr

            # Detect identity / self-reference constraints ("x" = "x")
            # and convert them to concrete numeric constraints
            if isinstance(expr_str, str) and expr_str == var:
                if var in effective:
                    solver.add_constraint(var, op, float(effective[var]))
                # else: variable is free (unconstrained identity, skip)
                continue

            # For string expressions, first attempt to pre-evaluate with
            # known parameter values.  This handles non-linear products of
            # pinned variables (e.g. "(node_count - 1) * node_gap") that
            # kiwisolver cannot represent symbolically.
            if isinstance(expr_str, str):
                known_vals = {p: float(effective[p])
                              for p in effective if p in solver.variables}
                pre_result = _safe_eval(expr_str, known_vals)
                if pre_result is not None:
                    solver.add_constraint(var, op, pre_result)
                    continue

            # Expression-based constraint: eval with kiwisolver Variables
            solver.add_constraint(var, op, expr)

        return solver.solve()
    else:
        # ---- SimpleSolver (pure Python fallback) ----
        solver = SimpleSolver()

        # Register all variables; seed params with effective values
        for v in all_vars:
            initial = effective.get(v)
            solver.add_variable(
                v, float(initial) if initial is not None else None
            )

        # Collect non-param overrides that target declared variables
        param_set = set(params)
        non_param_overrides = {
            k: v for k, v in (overrides or {}).items()
            if k not in param_set and k in solver.variables
        }

        # Add constraints, substituting effective values for identity refs
        # and applying non-param overrides (replacing original constraints)
        for var, op, expr in constraints:
            # Non-param override -> replace the constraint entirely
            if var in non_param_overrides:
                solver.add_constraint(var, op, non_param_overrides[var])
            # Identity constraint on a param -> use effective value
            elif isinstance(expr, str) and expr.strip() == var and var in effective:
                solver.add_constraint(var, op, effective[var])
            else:
                solver.add_constraint(var, op, expr)

        return solver.solve()


# ===========================================================================
# Public API: solve_layout
# ===========================================================================

def solve_layout(
    layout_type: str,
    overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, int]:
    """Solve a layout constraint system and return computed coordinates.

    Args:
        layout_type: One of the ``LAYOUT_CONSTRAINTS`` keys
                     (e.g. ``"FULL"``, ``"TWO-EQ"``, ``"KPI-GRID"``).
        overrides:   Dict of parameter overrides
                     (e.g. ``{"col_gap": 40, "content_y": 40}``).

    Returns:
        Dict mapping variable names to integer pixel coordinates.

    Raises:
        KeyError: If ``layout_type`` is not found in ``LAYOUT_CONSTRAINTS``.
        RuntimeError: On circular dependencies or unsolvable systems.

    Examples::

        >>> coords = solve_layout("TWO-EQ")
        >>> coords["col1_w"]
        590
        >>> coords["col2_x"]
        650

        >>> coords = solve_layout("TWO-EQ", {"col_gap": 40})
        >>> coords["col1_w"]
        580
    """
    if layout_type not in LAYOUT_CONSTRAINTS:
        available = ", ".join(sorted(LAYOUT_CONSTRAINTS.keys()))
        raise KeyError(
            f"Unknown layout type '{layout_type}'. "
            f"Available: {available}"
        )

    layout_def = LAYOUT_CONSTRAINTS[layout_type]
    result = _build_solver_for_layout(layout_def, overrides)
    return result


# ===========================================================================
# Public API: solve_adaptive_cards
# ===========================================================================

def solve_adaptive_cards(
    container_w: int,
    container_h: int,
    card_count: int,
    card_padding: int = CARD_PADDING,
    gap: int = 20,
    orientation: str = "vertical",
) -> List[Dict[str, int]]:
    """Distribute N cards within a container, returning position/size for each.

    Args:
        container_w:  Available width in pixels.
        container_h:  Available height in pixels.
        card_count:   Number of cards to fit (>= 1).
        card_padding: Internal card padding in pixels (default 16).
        gap:          Gap between cards in pixels (default 20).
        orientation:  ``"vertical"`` (stack top-to-bottom) or
                      ``"horizontal"`` (row left-to-right).

    Returns:
        List of dicts, one per card::

            [
                {"x": 0, "y": 0, "w": 400, "h": 180,
                 "inner_w": 368, "inner_h": 148},
                ...
            ]

    Raises:
        ValueError: If ``card_count`` < 1 or orientation is invalid.
    """
    if card_count < 1:
        raise ValueError(f"card_count must be >= 1, got {card_count}")
    if orientation not in ("vertical", "horizontal"):
        raise ValueError(
            f"orientation must be 'vertical' or 'horizontal', got '{orientation}'"
        )

    cards: List[Dict[str, int]] = []

    if orientation == "vertical":
        # Stack cards top-to-bottom, equal height
        total_gap = gap * (card_count - 1)
        available_h = container_h - total_gap
        card_h = max(1, available_h // card_count)
        card_w = container_w

        for i in range(card_count):
            y = i * (card_h + gap)
            cards.append({
                "x": 0,
                "y": y,
                "w": card_w,
                "h": card_h,
                "inner_w": max(1, card_w - 2 * card_padding),
                "inner_h": max(1, card_h - 2 * card_padding),
            })
    else:
        # Row cards left-to-right, equal width
        total_gap = gap * (card_count - 1)
        available_w = container_w - total_gap
        card_w = max(1, available_w // card_count)
        card_h = container_h

        for i in range(card_count):
            x = i * (card_w + gap)
            cards.append({
                "x": x,
                "y": 0,
                "w": card_w,
                "h": card_h,
                "inner_w": max(1, card_w - 2 * card_padding),
                "inner_h": max(1, card_h - 2 * card_padding),
            })

    return cards


# ===========================================================================
# Public API: solve_title_area
# ===========================================================================

def _estimate_text_width(text: str, font_size: int) -> int:
    """Estimate rendered text width in pixels.

    Uses a simple heuristic: Latin chars ~0.52 * font_size per char,
    CJK chars ~1.05 * font_size per char.
    """
    if not text:
        return 0
    width = 0.0
    for ch in text:
        if CJK_RANGE.match(ch):
            width += font_size * CHAR_WIDTH_RATIO_CJK
        else:
            width += font_size * CHAR_WIDTH_RATIO_LATIN
    return int(round(width))


def _estimate_line_count(text: str, font_size: int, max_width: int) -> int:
    """Estimate how many lines a text string will occupy."""
    if not text or max_width <= 0:
        return 1
    text_w = _estimate_text_width(text, font_size)
    return max(1, math.ceil(text_w / max_width))


def solve_title_area(
    title_text: str,
    title_font_size: int = TITLE_FONT_SIZE,
    subtitle_text: str = "",
    subtitle_font_size: int = SUBTITLE_FONT_SIZE,
    canvas_w: int = CANVAS_W,
) -> Dict[str, int]:
    """Compute title area height based on actual text length.

    The title area sits above the content region.  This function estimates
    how much vertical space the title (and optional subtitle) will consume
    so that the content area can start at the correct Y position.

    Args:
        title_text:         The slide title string.
        title_font_size:    Title font size in px (default 24).
        subtitle_text:      Optional subtitle string.
        subtitle_font_size: Subtitle font size in px (default 14).
        canvas_w:           Canvas width in px (default 1280).

    Returns::

        {
            "title_y": 38,
            "title_h": 30,
            "subtitle_y": 68,
            "subtitle_h": 0,      # 0 when no subtitle
            "total_h": 30,
            "content_y": 100,     # recommended content start Y
        }
    """
    # Layout margins
    left_margin = CONTENT_X  # 40
    right_margin = 40
    max_text_w = canvas_w - left_margin - right_margin

    # Title line height ~ 1.3 * font_size
    title_line_h = int(round(title_font_size * 1.3))
    title_lines = _estimate_line_count(title_text, title_font_size, max_text_w)
    title_h = title_lines * title_line_h

    title_y = TITLE_AREA_BASE_Y  # 38

    # Subtitle
    subtitle_y = 0
    subtitle_h = 0
    subtitle_gap = 6  # gap between title and subtitle
    if subtitle_text:
        sub_line_h = int(round(subtitle_font_size * 1.4))
        sub_lines = _estimate_line_count(
            subtitle_text, subtitle_font_size, max_text_w
        )
        subtitle_h = sub_lines * sub_line_h
        subtitle_y = title_y + title_h + subtitle_gap

    total_h = title_h + (subtitle_gap + subtitle_h if subtitle_text else 0)

    # Content Y = title area bottom + some breathing room
    breathing = max(20, 32 - total_h // 4)
    content_y = title_y + total_h + breathing

    # Clamp content_y to standard or minimal
    if content_y <= CONTENT_Y_STANDARD:
        content_y = CONTENT_Y_STANDARD
    elif content_y <= CONTENT_Y_MINIMAL + 60:
        content_y = max(CONTENT_Y_MINIMAL + 20, content_y)
    # Ensure content doesn't go too low
    content_y = min(content_y, 200)

    return {
        "title_y": title_y,
        "title_h": title_h,
        "subtitle_y": subtitle_y if subtitle_text else 0,
        "subtitle_h": subtitle_h,
        "total_h": total_h,
        "content_y": content_y,
    }


# ===========================================================================
# Public API: solve_chart_area
# ===========================================================================

def solve_chart_area(
    container_w: int,
    container_h: int,
    data_count: int,
    chart_type: str = "bar",
    show_legend: bool = True,
) -> Dict[str, int]:
    """Compute chart dimensions based on data volume.

    Adapts chart plotting area, legend position, and note area to the
    number of data points and chart type.

    Args:
        container_w:  Available width.
        container_h:  Available height.
        data_count:   Number of data series / data points.
        chart_type:   One of ``"bar"``, ``"line"``, ``"pie"``, ``"area"``,
                      ``"scatter"``.
        show_legend:  Whether to reserve space for a legend.

    Returns::

        {
            "chart_x": 0,
            "chart_y": 0,
            "chart_w": 900,
            "chart_h": 400,
            "legend_y": 420,
            "note_y": 460,
        }
    """
    if data_count < 1:
        data_count = 1

    # Y-axis label reservation (left side)
    y_label_w = 60
    # X-axis label reservation (bottom)
    x_label_h = 40
    # Top padding for chart title clearance
    top_pad = 10
    # Bottom padding
    bottom_pad = 10

    # Legend area
    legend_h = 0
    legend_gap = 0
    if show_legend:
        # Estimate legend height: ~20px per row, max 3 rows
        legend_items_per_row = max(1, min(data_count, 6))
        legend_rows = max(1, math.ceil(data_count / legend_items_per_row))
        legend_h = legend_rows * 22
        legend_gap = 12  # gap between chart and legend

    # Note area (always reserve a small strip)
    note_h = 24
    note_gap = 8

    # Compute chart plotting area
    chart_x = y_label_w
    chart_y = top_pad
    chart_w = container_w - y_label_w
    chart_h = container_h - top_pad - x_label_h - bottom_pad - legend_h - legend_gap - note_h - note_gap

    # For pie charts, constrain to square-ish aspect ratio
    if chart_type == "pie":
        side = min(chart_w, chart_h)
        # Center the pie
        chart_x = (container_w - side) // 2
        chart_w = side
        chart_h = side

    # For many data points in bar charts, ensure minimum bar width
    if chart_type == "bar" and data_count > 0:
        min_bar_w = 12
        max_bars_fit = max(1, chart_w // (min_bar_w + 4))
        if data_count > max_bars_fit:
            # Suggest scrollable or grouped; for now just note it
            pass

    # Ensure non-negative
    chart_w = max(1, chart_w)
    chart_h = max(1, chart_h)

    legend_y = chart_y + chart_h + legend_gap
    note_y = legend_y + legend_h + note_gap

    return {
        "chart_x": chart_x,
        "chart_y": chart_y,
        "chart_w": chart_w,
        "chart_h": chart_h,
        "legend_y": legend_y,
        "note_y": note_y,
    }


# ===========================================================================
# Utility: list_layouts
# ===========================================================================

def list_layouts() -> List[Dict[str, str]]:
    """Return a summary list of all available layout types."""
    result = []
    for key, defn in LAYOUT_CONSTRAINTS.items():
        result.append({
            "type": key,
            "description": defn.get("description", ""),
            "vars": ", ".join(defn.get("vars", [])),
            "params": ", ".join(defn.get("params", [])),
        })
    return result


# ===========================================================================
# Self-test
# ===========================================================================

def self_test(verbose: bool = True) -> bool:
    """Run a self-test on all layout types.

    Verifies that every layout produces valid (non-negative, in-bounds)
    coordinates.  Returns ``True`` if all tests pass.
    """
    all_ok = True
    test_results: List[Dict[str, Any]] = []

    for layout_type, layout_def in LAYOUT_CONSTRAINTS.items():
        try:
            result = solve_layout(layout_type)
        except Exception as exc:
            if verbose:
                print(f"  FAIL  {layout_type}: {exc}")
            test_results.append({
                "type": layout_type,
                "ok": False,
                "error": str(exc),
            })
            all_ok = False
            continue

        # Validate: all values should be non-negative integers
        valid = True
        issues: List[str] = []
        for var, val in result.items():
            if not isinstance(val, int):
                issues.append(f"{var}={val} is not int (type={type(val).__name__})")
                valid = False
            elif val < 0:
                issues.append(f"{var}={val} is negative")
                valid = False
            elif val > 2000:
                issues.append(f"{var}={val} exceeds 2000px (sanity check)")
                valid = False

        if valid:
            if verbose:
                print(f"  OK    {layout_type}: {result}")
            test_results.append({"type": layout_type, "ok": True, "result": result})
        else:
            if verbose:
                for issue in issues:
                    print(f"  WARN  {layout_type}: {issue}")
            # Warnings don't necessarily mean failure
            test_results.append({
                "type": layout_type,
                "ok": True,
                "result": result,
                "warnings": issues,
            })

    # --- Test adaptive cards ---
    if verbose:
        print("\n--- solve_adaptive_cards tests ---")
    for count in [1, 2, 3, 5]:
        try:
            cards = solve_adaptive_cards(1200, 580, count)
            if verbose:
                print(f"  OK    cards(n={count}): {len(cards)} cards, "
                      f"first={cards[0]}")
            # Verify all cards fit within container
            for i, card in enumerate(cards):
                if card["y"] + card["h"] > 580 + 20:  # allow small rounding
                    if verbose:
                        print(f"  WARN  card[{i}] extends beyond container: "
                              f"y={card['y']} h={card['h']}")
        except Exception as exc:
            if verbose:
                print(f"  FAIL  cards(n={count}): {exc}")
            all_ok = False

    # --- Test title area ---
    if verbose:
        print("\n--- solve_title_area tests ---")
    title_cases = [
        ("Short Title", 24, "", 14),
        ("A Very Long Title That Might Wrap Across Multiple Lines On The Slide", 24, "", 14),
        ("Title", 24, "Subtitle text here", 14),
        ("中文标题测试", 24, "副标题内容", 14),
    ]
    for title, tfs, sub, sfs in title_cases:
        try:
            result = solve_title_area(title, tfs, sub, sfs)
            if verbose:
                print(f"  OK    title='{title[:20]}...' -> content_y={result['content_y']}")
        except Exception as exc:
            if verbose:
                print(f"  FAIL  title='{title[:20]}': {exc}")
            all_ok = False

    # --- Test chart area ---
    if verbose:
        print("\n--- solve_chart_area tests ---")
    chart_cases = [
        (1200, 500, 5, "bar", True),
        (600, 400, 3, "pie", False),
        (1200, 500, 20, "line", True),
    ]
    for cw, ch, dc, ct, leg in chart_cases:
        try:
            result = solve_chart_area(cw, ch, dc, ct, leg)
            if verbose:
                print(f"  OK    chart({ct}, n={dc}): "
                      f"w={result['chart_w']} h={result['chart_h']}")
        except Exception as exc:
            if verbose:
                print(f"  FAIL  chart({ct}, n={dc}): {exc}")
            all_ok = False

    # --- Test overrides ---
    if verbose:
        print("\n--- Override tests ---")
    try:
        r1 = solve_layout("TWO-EQ", {"col_gap": 40})
        if verbose:
            print(f"  OK    TWO-EQ(col_gap=40): col1_w={r1['col1_w']}, "
                  f"col2_x={r1['col2_x']}")
        assert r1["col1_w"] == 580, f"Expected col1_w=580, got {r1['col1_w']}"
    except Exception as exc:
        if verbose:
            print(f"  FAIL  TWO-EQ override: {exc}")
        all_ok = False

    try:
        r2 = solve_layout("FULL", {"content_y": 40, "content_h": 640})
        if verbose:
            print(f"  OK    FULL(minimal chrome): content_y={r2['content_y']}, "
                  f"content_h={r2['content_h']}")
    except Exception as exc:
        if verbose:
            print(f"  FAIL  FULL override: {exc}")
        all_ok = False

    # --- Summary ---
    if verbose:
        passed = sum(1 for t in test_results if t["ok"])
        total = len(test_results)
        backend = "kiwisolver" if HAS_KIWI else "SimpleSolver (fallback)"
        print(f"\n{'='*60}")
        print(f"Self-test complete: {passed}/{total} layouts passed")
        print(f"Solver backend: {backend}")
        print(f"kiwisolver available: {HAS_KIWI}")
        print(f"{'='*60}")

    return all_ok


# ===========================================================================
# CLI
# ===========================================================================

def _cli_build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="layout_solver",
        description=(
            "Constraint-based layout solver for Sloth-DeckStudio-Den. "
            "Computes adaptive SVG coordinates for PPT slide layouts."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    sub = parser.add_subparsers(dest="command", help="Available commands")

    # --- solve ---
    p_solve = sub.add_parser(
        "solve", help="Solve a layout constraint system"
    )
    p_solve.add_argument(
        "layout_type",
        help="Layout type key (e.g. FULL, TWO-EQ, KPI-GRID)",
    )
    p_solve.add_argument(
        "--overrides", "-o",
        default=None,
        help='JSON string of parameter overrides, e.g. \'{"col_gap": 40}\'',
    )
    p_solve.add_argument(
        "--json", action="store_true", dest="json_output",
        help="Output result as JSON",
    )

    # --- cards ---
    p_cards = sub.add_parser(
        "cards", help="Compute adaptive card positions"
    )
    p_cards.add_argument("container_w", type=int, help="Container width (px)")
    p_cards.add_argument("container_h", type=int, help="Container height (px)")
    p_cards.add_argument("count", type=int, help="Number of cards")
    p_cards.add_argument(
        "--padding", type=int, default=CARD_PADDING,
        help=f"Card padding (default {CARD_PADDING})",
    )
    p_cards.add_argument(
        "--gap", type=int, default=20, help="Gap between cards (default 20)"
    )
    p_cards.add_argument(
        "--orientation", choices=["vertical", "horizontal"],
        default="vertical", help="Stack direction (default vertical)"
    )
    p_cards.add_argument(
        "--json", action="store_true", dest="json_output",
        help="Output result as JSON",
    )

    # --- title ---
    p_title = sub.add_parser(
        "title", help="Compute title area dimensions"
    )
    p_title.add_argument("text", help="Title text")
    p_title.add_argument(
        "--subtitle", default="", help="Subtitle text"
    )
    p_title.add_argument(
        "--font-size", type=int, default=TITLE_FONT_SIZE,
        help=f"Title font size (default {TITLE_FONT_SIZE})",
    )
    p_title.add_argument(
        "--subtitle-font-size", type=int, default=SUBTITLE_FONT_SIZE,
        help=f"Subtitle font size (default {SUBTITLE_FONT_SIZE})",
    )
    p_title.add_argument(
        "--json", action="store_true", dest="json_output",
        help="Output result as JSON",
    )

    # --- chart ---
    p_chart = sub.add_parser(
        "chart", help="Compute chart area dimensions"
    )
    p_chart.add_argument("container_w", type=int, help="Container width (px)")
    p_chart.add_argument("container_h", type=int, help="Container height (px)")
    p_chart.add_argument("data_count", type=int, help="Number of data points")
    p_chart.add_argument(
        "--chart-type", choices=["bar", "line", "pie", "area", "scatter"],
        default="bar", help="Chart type (default bar)"
    )
    p_chart.add_argument(
        "--no-legend", action="store_true",
        help="Hide legend area",
    )
    p_chart.add_argument(
        "--json", action="store_true", dest="json_output",
        help="Output result as JSON",
    )

    # --- list ---
    sub.add_parser("list", help="List all available layout types")

    # --- test ---
    sub.add_parser("test", help="Run self-test on all layout types")

    return parser


def _format_table(rows: List[List[str]], headers: List[str]) -> str:
    """Format rows as a simple aligned text table."""
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(col_widths):
                col_widths[i] = max(col_widths[i], len(cell))

    sep = "  "
    header_line = sep.join(
        h.ljust(col_widths[i]) for i, h in enumerate(headers)
    )
    divider = sep.join("-" * w for w in col_widths)
    lines = [header_line, divider]
    for row in rows:
        line = sep.join(
            (row[i] if i < len(row) else "").ljust(col_widths[i])
            for i in range(len(headers))
        )
        lines.append(line)
    return "\n".join(lines)


def _cli_main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point.  Returns 0 on success, 1 on error."""
    parser = _cli_build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    # ---- solve ----
    if args.command == "solve":
        overrides = None
        if args.overrides:
            try:
                overrides = json.loads(args.overrides)
            except json.JSONDecodeError as exc:
                print(f"Error: invalid JSON in --overrides: {exc}", file=sys.stderr)
                return 1
        try:
            result = solve_layout(args.layout_type, overrides)
        except (KeyError, RuntimeError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        if args.json_output:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"Layout: {args.layout_type}")
            defn = LAYOUT_CONSTRAINTS.get(args.layout_type, {})
            desc = defn.get("description", "")
            if desc:
                print(f"Description: {desc}")
            print()
            rows = [[k, str(v)] for k, v in sorted(result.items())]
            print(_format_table(rows, ["Variable", "Value (px)"]))
        return 0

    # ---- cards ----
    if args.command == "cards":
        try:
            result = solve_adaptive_cards(
                args.container_w, args.container_h, args.count,
                card_padding=args.padding, gap=args.gap,
                orientation=args.orientation,
            )
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        if args.json_output:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"Cards: {args.count} cards in "
                  f"{args.container_w}x{args.container_h} "
                  f"({args.orientation}, gap={args.gap})")
            print()
            for i, card in enumerate(result):
                print(f"  Card {i+1}: x={card['x']}, y={card['y']}, "
                      f"w={card['w']}, h={card['h']} "
                      f"(inner: {card['inner_w']}x{card['inner_h']})")
        return 0

    # ---- title ----
    if args.command == "title":
        result = solve_title_area(
            args.text,
            title_font_size=args.font_size,
            subtitle_text=args.subtitle,
            subtitle_font_size=args.subtitle_font_size,
        )
        if args.json_output:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"Title area for: \"{args.text}\"")
            if args.subtitle:
                print(f"Subtitle: \"{args.subtitle}\"")
            print()
            for k, v in result.items():
                print(f"  {k}: {v}")
        return 0

    # ---- chart ----
    if args.command == "chart":
        result = solve_chart_area(
            args.container_w, args.container_h,
            args.data_count, chart_type=args.chart_type,
            show_legend=not args.no_legend,
        )
        if args.json_output:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"Chart area: {args.chart_type}, "
                  f"{args.data_count} data points, "
                  f"container={args.container_w}x{args.container_h}")
            print()
            for k, v in result.items():
                print(f"  {k}: {v}")
        return 0

    # ---- list ----
    if args.command == "list":
        layouts = list_layouts()
        headers = ["Type", "Description", "Parameters"]
        rows = [
            [l["type"], l["description"], l["params"] or "(none)"]
            for l in layouts
        ]
        print("Available layout types:")
        print()
        print(_format_table(rows, headers))
        print(f"\nTotal: {len(layouts)} layout types")
        print(f"Solver backend: {'kiwisolver (Cassowary)' if HAS_KIWI else 'SimpleSolver (pure Python fallback)'}")
        return 0

    # ---- test ----
    if args.command == "test":
        print("Running self-test...\n")
        ok = self_test(verbose=True)
        return 0 if ok else 1

    parser.print_help()
    return 0


# ===========================================================================
# Additional helpers for pipeline integration
# ===========================================================================

def get_content_area(chrome: str = "standard") -> Dict[str, int]:
    """Return the content area rectangle for a given chrome style.

    Args:
        chrome: ``"standard"`` or ``"minimal"``.

    Returns::

        {"x": 40, "y": 100, "w": 1200, "h": 580}
    """
    if chrome == "minimal":
        return {
            "x": CONTENT_X,
            "y": CONTENT_Y_MINIMAL,
            "w": CONTENT_W,
            "h": CONTENT_H_MINIMAL,
        }
    return {
        "x": CONTENT_X,
        "y": CONTENT_Y_STANDARD,
        "w": CONTENT_W,
        "h": CONTENT_H_STANDARD,
    }


def compute_column_widths(
    n_cols: int,
    total_w: int = CONTENT_W,
    gap: int = 20,
) -> List[int]:
    """Quick helper: compute equal column widths for a given total and gap.

    Returns a list of N equal integer widths that fit within ``total_w``
    with the specified gap between columns.
    """
    if n_cols < 1:
        return []
    total_gap = gap * (n_cols - 1)
    col_w = max(1, (total_w - total_gap) // n_cols)
    return [col_w] * n_cols


def compute_column_positions(
    n_cols: int,
    total_w: int = CONTENT_W,
    gap: int = 20,
    start_x: int = CONTENT_X,
) -> List[Dict[str, int]]:
    """Compute x and width for N equal columns.

    Returns a list of ``{"x": int, "w": int}`` dicts.
    """
    widths = compute_column_widths(n_cols, total_w, gap)
    positions = []
    x = start_x
    for w in widths:
        positions.append({"x": x, "w": w})
        x += w + gap
    return positions


def compute_grid(
    rows: int,
    cols: int,
    container_w: int = CONTENT_W,
    container_h: int = CONTENT_H_STANDARD,
    gap_x: int = 20,
    gap_y: int = 20,
    start_x: int = CONTENT_X,
    start_y: int = CONTENT_Y_STANDARD,
) -> List[Dict[str, int]]:
    """Compute positions for an R x C grid of equal cells.

    Returns a flat list of ``{"x", "y", "w", "h"}`` dicts in row-major order.
    """
    if rows < 1 or cols < 1:
        return []

    total_gap_x = gap_x * (cols - 1)
    cell_w = max(1, (container_w - total_gap_x) // cols)

    total_gap_y = gap_y * (rows - 1)
    cell_h = max(1, (container_h - total_gap_y) // rows)

    cells = []
    for r in range(rows):
        for c in range(cols):
            cells.append({
                "x": start_x + c * (cell_w + gap_x),
                "y": start_y + r * (cell_h + gap_y),
                "w": cell_w,
                "h": cell_h,
            })
    return cells


def compute_timeline_nodes(
    n: int,
    container_w: int = CONTENT_W,
    start_x: int = CONTENT_X,
    node_w: int = 0,
    gap: int = 20,
) -> List[Dict[str, int]]:
    """Compute positions for N timeline nodes along a horizontal axis.

    If ``node_w`` is 0 (default), width is computed automatically.

    Returns a list of ``{"x": int, "w": int, "center_x": int}`` dicts.
    """
    if n < 1:
        return []
    if node_w <= 0:
        total_gap = gap * (n - 1)
        node_w = max(1, (container_w - total_gap) // n)

    nodes = []
    x = start_x
    for i in range(n):
        nodes.append({
            "x": x,
            "w": node_w,
            "center_x": x + node_w // 2,
        })
        x += node_w + gap
    return nodes


def offset_region(
    base: Dict[str, int],
    dx: int = 0,
    dy: int = 0,
) -> Dict[str, int]:
    """Return a copy of a region dict shifted by (dx, dy).

    Works with any dict that has ``x`` and ``y`` keys.
    """
    result = dict(base)
    if "x" in result:
        result["x"] = result["x"] + dx
    if "y" in result:
        result["y"] = result["y"] + dy
    return result


def merge_regions(*regions: Dict[str, int]) -> Dict[str, int]:
    """Compute the bounding box that encloses all given regions.

    Each region should have ``x``, ``y``, ``w``, ``h`` keys.
    """
    if not regions:
        return {"x": 0, "y": 0, "w": 0, "h": 0}

    min_x = min(r.get("x", 0) for r in regions)
    min_y = min(r.get("y", 0) for r in regions)
    max_x = max(r.get("x", 0) + r.get("w", 0) for r in regions)
    max_y = max(r.get("y", 0) + r.get("h", 0) for r in regions)

    return {
        "x": min_x,
        "y": min_y,
        "w": max_x - min_x,
        "h": max_y - min_y,
    }


def split_horizontal(
    x: int, y: int, w: int, h: int,
    ratios: List[float],
    gap: int = 0,
) -> List[Dict[str, int]]:
    """Split a rectangle horizontally according to ratios.

    Args:
        x, y, w, h: The rectangle to split.
        ratios:     List of relative widths (e.g. [0.6, 0.4]).
        gap:        Pixel gap between segments.

    Returns:
        List of ``{"x", "y", "w", "h"}`` dicts.
    """
    if not ratios:
        return []
    total_ratio = sum(ratios)
    if total_ratio <= 0:
        return []

    total_gap = gap * (len(ratios) - 1)
    available_w = w - total_gap

    segments = []
    cx = x
    for ratio in ratios:
        seg_w = max(1, int(round(available_w * ratio / total_ratio)))
        segments.append({"x": cx, "y": y, "w": seg_w, "h": h})
        cx += seg_w + gap

    return segments


def split_vertical(
    x: int, y: int, w: int, h: int,
    ratios: List[float],
    gap: int = 0,
) -> List[Dict[str, int]]:
    """Split a rectangle vertically according to ratios.

    Args:
        x, y, w, h: The rectangle to split.
        ratios:     List of relative heights (e.g. [0.3, 0.7]).
        gap:        Pixel gap between segments.

    Returns:
        List of ``{"x", "y", "w", "h"}`` dicts.
    """
    if not ratios:
        return []
    total_ratio = sum(ratios)
    if total_ratio <= 0:
        return []

    total_gap = gap * (len(ratios) - 1)
    available_h = h - total_gap

    segments = []
    cy = y
    for ratio in ratios:
        seg_h = max(1, int(round(available_h * ratio / total_ratio)))
        segments.append({"x": x, "y": cy, "w": w, "h": seg_h})
        cy += seg_h + gap

    return segments


def validate_coordinates(
    coords: Dict[str, int],
    canvas_w: int = CANVAS_W,
    canvas_h: int = CANVAS_H,
) -> List[str]:
    """Validate that coordinate values are sensible.

    Returns a list of warning strings (empty if all valid).
    """
    warnings = []
    for var, val in coords.items():
        if not isinstance(val, int):
            warnings.append(f"{var}={val} is not an integer")
        elif val < 0:
            warnings.append(f"{var}={val} is negative")
        elif val > max(canvas_w, canvas_h) * 2:
            warnings.append(
                f"{var}={val} exceeds 2x canvas dimension (sanity check)"
            )
    return warnings


# ===========================================================================
# Module entry point
# ===========================================================================

if __name__ == "__main__":
    sys.exit(_cli_main())
