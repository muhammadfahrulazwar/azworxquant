"""Static smoke checks for the Design_System stylesheet ``terminal.css``.

Pure stdlib (no dependencies), so it runs in the foundation lane.

Validates: Requirements 2.1, 2.3, 2.7, 2.8.

The stylesheet is parsed with a small brace-matching CSS reader: comments are
stripped, then rules are split into ``prelude { body }`` blocks. Bodies of
``@media``/``@supports``/``@layer``/``@container``/``@keyframes`` contain nested
rules; every other body is a declaration list. Raw color literals are only
allowed in declarations of the single top-level ``:root`` block (the token
layer). Exactly one ``:root`` block is expected anywhere in the file; a second
one (for example inside a media query) fails the test so that token overrides
stay in one reviewed place.
"""

from __future__ import annotations

import re
import unittest
from dataclasses import dataclass
from pathlib import Path

CSS_PATH = Path(__file__).resolve().parents[1] / "azworxquant" / "v6" / "terminal_assets" / "terminal.css"

NESTED_AT_RULES = ("@media", "@supports", "@layer", "@container", "@keyframes", "@document", "@scope")

HEX_LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b")
COLOR_FUNCTION = re.compile(r"(?<![\w-])(rgba?|hsla?|hwb|lab|lch|oklch|oklab|color)\(", re.IGNORECASE)

COLOR_PROPERTY = re.compile(
    r"^(color|background(-color|-image)?|border(-(top|right|bottom|left|block|inline)"
    r"(-(start|end))?)?(-color)?|outline(-color)?|fill|stroke|box-shadow|text-shadow|"
    r"text-decoration(-color)?|accent-color|caret-color|column-rule(-color)?)$"
)
NAMED_COLORS = frozenset({
    "white", "black", "red", "green", "blue", "gray", "grey", "orange", "yellow", "purple",
    "pink", "teal", "navy", "silver", "maroon", "olive", "lime", "aqua", "cyan", "fuchsia",
    "magenta", "gold", "indigo", "violet", "brown", "crimson", "coral", "salmon", "tomato",
    "khaki", "beige", "ivory", "lavender", "turquoise", "tan", "plum", "orchid", "chocolate",
    "darkgray", "darkgrey", "lightgray", "lightgrey", "dimgray", "dimgrey", "whitesmoke",
    "gainsboro", "slategray", "slategrey", "darkblue", "darkred", "darkgreen", "lightblue",
    "skyblue", "steelblue", "royalblue", "midnightblue", "aquamarine", "seagreen", "forestgreen",
    "firebrick", "goldenrod", "hotpink", "deeppink", "rebeccapurple",
})

REQUIRED_TOKENS = (
    "--surface-0", "--text", "--text-muted", "--border", "--accent", "--positive",
    "--negative", "--warning", "--info", "--focus", "--danger",
    *(f"--space-{n}" for n in range(1, 11)),
)


@dataclass(frozen=True)
class Declaration:
    selector_path: tuple[str, ...]
    prop: str
    value: str

    @property
    def in_root(self) -> bool:
        return self.selector_path == (":root",)


@dataclass(frozen=True)
class Block:
    prelude: str
    body: str
    parents: tuple[str, ...]


def strip_comments(css: str) -> str:
    stripped = re.sub(r"/\*.*?\*/", " ", css, flags=re.DOTALL)
    if "/*" in stripped or "*/" in stripped:
        raise ValueError("unterminated CSS comment")
    return stripped


def _scan_to(text: str, start: int, stops: str) -> int:
    """Return the index of the first char in ``stops`` at depth 0 outside strings/parens."""
    quote = ""
    paren = 0
    i = start
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        elif paren == 0 and ch in stops:
            return i
        i += 1
    return -1


def _matching_brace(text: str, open_index: int) -> int:
    depth = 0
    quote = ""
    i = open_index
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError(f"unbalanced brace opened at offset {open_index}")


def parse_blocks(css: str, parents: tuple[str, ...] = ()) -> list[Block]:
    """Split comment-free CSS into blocks, descending into nested at-rules."""
    blocks: list[Block] = []
    i = 0
    while True:
        stop = _scan_to(css, i, "{;}")
        if stop == -1:
            if css[i:].strip():
                raise ValueError(f"trailing CSS without a block: {css[i:].strip()[:60]!r}")
            return blocks
        prelude = " ".join(css[i:stop].split())
        if css[stop] == "}":
            raise ValueError(f"unexpected closing brace near {prelude[:60]!r}")
        if css[stop] == ";":
            # Statement at-rule such as @import or @charset.
            blocks.append(Block(prelude, "", parents))
            i = stop + 1
            continue
        end = _matching_brace(css, stop)
        body = css[stop + 1:end]
        if prelude.lower().startswith(NESTED_AT_RULES):
            blocks.append(Block(prelude, "", parents))
            blocks.extend(parse_blocks(body, (*parents, prelude)))
        else:
            blocks.append(Block(prelude, body, parents))
        i = end + 1


def parse_declarations(body: str) -> list[tuple[str, str]]:
    declarations: list[tuple[str, str]] = []
    i = 0
    while i < len(body):
        stop = _scan_to(body, i, ";")
        chunk = body[i:] if stop == -1 else body[i:stop]
        i = len(body) if stop == -1 else stop + 1
        chunk = chunk.strip()
        if not chunk:
            continue
        if "{" in chunk or "}" in chunk:
            raise ValueError(f"nested block inside declaration list: {chunk[:60]!r}")
        prop, sep, value = chunk.partition(":")
        if not sep:
            raise ValueError(f"malformed declaration: {chunk[:60]!r}")
        declarations.append((prop.strip().lower(), " ".join(value.split())))
    return declarations


def collect_declarations(blocks: list[Block]) -> list[Declaration]:
    result: list[Declaration] = []
    for block in blocks:
        if not block.body.strip():
            continue
        path = (*block.parents, block.prelude)
        for prop, value in parse_declarations(block.body):
            result.append(Declaration(path, prop, value))
    return result


def color_violations(declarations: list[Declaration]) -> list[str]:
    """Raw color literals in declarations outside the top-level ``:root`` block."""
    problems: list[str] = []
    for decl in declarations:
        if decl.in_root:
            continue
        where = f"{' > '.join(decl.selector_path)} {{ {decl.prop}: {decl.value} }}"
        if HEX_LITERAL.search(decl.value):
            problems.append(f"hex literal: {where}")
        if COLOR_FUNCTION.search(decl.value):
            problems.append(f"color function: {where}")
        if COLOR_PROPERTY.match(decl.prop) or decl.prop.startswith("--"):
            # Drop custom property names (e.g. var(--white)) before looking for keywords.
            words = re.findall(r"(?<![\w-])[a-zA-Z]+(?![\w-])", re.sub(r"--[\w-]+", " ", decl.value))
            named = sorted({w.lower() for w in words} & NAMED_COLORS)
            if named:
                problems.append(f"named color {named}: {where}")
    return problems


def resolve_vars(value: str, tokens: dict[str, str], depth: int = 0) -> str:
    if depth > 10:
        raise ValueError(f"var() recursion too deep in {value!r}")

    def substitute(match: re.Match[str]) -> str:
        name, fallback = match.group(1), match.group(2)
        if name in tokens:
            return resolve_vars(tokens[name], tokens, depth + 1)
        if fallback is not None:
            return resolve_vars(fallback.strip(), tokens, depth + 1)
        raise KeyError(name)

    return re.sub(r"var\(\s*(--[\w-]+)\s*(?:,([^()]*))?\)", substitute, value)


def load_stylesheet() -> tuple[str, list[Block], list[Declaration]]:
    raw = CSS_PATH.read_text(encoding="utf-8")
    blocks = parse_blocks(strip_comments(raw))
    return raw, blocks, collect_declarations(blocks)


class CssParserSelfTests(unittest.TestCase):
    """The scanner must flag real violations and ignore id selectors and tokens."""

    def scan(self, css: str) -> list[str]:
        return color_violations(collect_declarations(parse_blocks(strip_comments(css))))

    def test_flags_raw_literals_outside_root(self) -> None:
        css = """
        :root { --a: #fff; --b: rgb(0 0 0 / 0.5); }
        .x { color: #abc; }
        .y { background: rgba(1, 2, 3, 0.4); }
        @media (max-width: 10px) { .z { border: 1px solid red; } }
        """
        problems = self.scan(css)
        self.assertEqual(len(problems), 3, problems)
        self.assertTrue(any("hex literal" in p and ".x" in p for p in problems))
        self.assertTrue(any("color function" in p and ".y" in p for p in problems))
        self.assertTrue(any("named color ['red']" in p and "@media" in p for p in problems))

    def test_ignores_ids_tokens_comments_and_keywords(self) -> None:
        css = """
        /* .bad { color: #ff0000; } */
        #fade, #content { color: var(--white); background: color-mix(in srgb, var(--red-400) 14%, transparent); }
        .k { border: 1px solid currentColor; outline-color: transparent; fill: none; }
        """
        self.assertEqual(self.scan(css), [])

    def test_rejects_unbalanced_braces(self) -> None:
        with self.assertRaises(ValueError):
            parse_blocks(".a { color: var(--x);")


class TerminalCssStaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw, cls.blocks, cls.declarations = load_stylesheet()
        cls.root_blocks = [b for b in cls.blocks if b.prelude == ":root"]
        cls.tokens = {d.prop: d.value for d in cls.declarations if d.in_root and d.prop.startswith("--")}

    def test_single_top_level_root_token_block(self) -> None:
        self.assertEqual(len(self.root_blocks), 1, "expected exactly one :root block")
        self.assertEqual(self.root_blocks[0].parents, (), ":root must be top level")
        # Sanity: the scanner sees the raw palette inside :root.
        self.assertTrue(any(HEX_LITERAL.search(v) for v in self.tokens.values()))

    def test_no_raw_color_literals_outside_root(self) -> None:
        problems = color_violations(self.declarations)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_semantic_tokens_defined_in_root(self) -> None:
        missing = [t for t in REQUIRED_TOKENS if t not in self.tokens]
        self.assertEqual(missing, [])

    def test_focus_visible_outline_at_least_two_pixels(self) -> None:
        focus_rules = [
            d for d in self.declarations
            if d.selector_path[-1] == ":focus-visible" and d.prop in ("outline", "outline-width")
        ]
        self.assertTrue(focus_rules, "missing :focus-visible outline rule")
        for decl in focus_rules:
            resolved = resolve_vars(decl.value, self.tokens)
            widths = [float(px) for px in re.findall(r"(\d+(?:\.\d+)?)px", resolved)]
            self.assertTrue(widths and max(widths) >= 2, f"focus outline too thin: {resolved!r}")
            self.assertNotRegex(resolved, r"\bnone\b")

    def test_outline_never_removed(self) -> None:
        removed = [
            f"{' > '.join(d.selector_path)} {{ {d.prop}: {d.value} }}"
            for d in self.declarations
            if d.prop in ("outline", "outline-style", "outline-width")
            and re.fullmatch(r"(none|0(px)?|hidden)(\s*!important)?", d.value, re.IGNORECASE)
        ]
        self.assertEqual(removed, [])

    def test_reduced_motion_disables_transitions_and_animations(self) -> None:
        reduced = [
            d for d in self.declarations
            if any(re.search(r"prefers-reduced-motion\s*:\s*reduce", p) for p in d.selector_path)
        ]
        self.assertTrue(reduced, "missing @media (prefers-reduced-motion: reduce) block")
        props = {d.prop for d in reduced}
        self.assertIn("transition-duration", props)
        self.assertIn("animation-duration", props)

    def test_tabular_figures(self) -> None:
        self.assertTrue(any(
            d.prop == "font-variant-numeric" and "tabular-nums" in d.value for d in self.declarations
        ))

    def test_no_external_fonts_or_urls(self) -> None:
        lowered = self.raw.lower()
        self.assertNotIn("@import", lowered)
        self.assertNotIn("@font-face", lowered)
        self.assertNotIn("fonts.googleapis", lowered)
        self.assertNotIn("fonts.gstatic", lowered)
        self.assertIsNone(re.search(r"url\(\s*['\"]?\s*(https?:)?//", lowered))


if __name__ == "__main__":
    unittest.main()
