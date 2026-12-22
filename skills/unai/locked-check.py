#!/usr/bin/env python3
"""Look for facts that a prose rewrite changed by accident.

Usage: locked-check.py OLD NEW

Locked tokens are math, code, citation and reference keys, URLs, email
addresses, link targets, HTML tags and numbers. In LaTeX they include
macros used without an argument (a number often comes from one) and
commands with an option or a one-word argument, unless the argument is
prose. The two files' multisets of locked tokens must match. Prints each
token lost or gained; exit 0 only when nothing differs. If the same
numbers or math appear in a new order it prints a NOTE and still exits 0.

This is a pattern matcher, not a parser. It can miss a change inside
unusual markup, so a clean result is not proof: read the diff as well.

Never checked: units outside LaTeX commands, month names, names of people
or files, quoted text, spelled-out numbers and symbols outside math.

A file named *.tex is read as LaTeX. Anything else is read as plain
text or Markdown, where % is a percent sign and $5 is money; there,
$...$ is math only when the dollar signs hug their contents.
"""
import re
import sys
from collections import Counter

MATH_ENVS = r"equation|align|alignat|flalign|eqnarray|gather|multline|math|displaymath"
BREAK = "\x01"    # stands for a double backslash while the patterns run
# Read left to right, so a % in code or a URL does not start a comment
# and code in a comment is not read as code.
TEX_SCAN = re.compile(
    r"(?P<code>\\begin\{([vV]erbatim|lstlisting|minted)(\*?)\}.*?\\end\{\2\3\}"
    r"|\\lstinline(?:\[[^\]]*\])?\{[^{}]*\}"
    r"|\\(?:verb|lstinline(?:\[[^\]]*\])?)\*?([^\w\s*\[{])[^\n]*?\4)"
    r"|\\(?:url|path|href(?P<option>\s*\[[^\]]*\])?)\s*\{(?P<url>[^{}]*)\}|\\%|(?P<comment>%[^\n]*)", re.S)
TEXT_CODE = [
    r"^[ \t]*(```+|~~~+).*?^[ \t]*\1[^\n]*$",
    r"(?<!`)(`+)(?!`)(?:[^\n]|\n(?![ \t]*\n))*?(?<!`)\1(?!`)",
]
TEX_MATH = [
    r"\\begin\{(" + MATH_ENVS + r")(\*?)\}.*?\\end\{\1\2\}",
    r"(?<!\\)\\\[.*?\\\]",
    r"(?<!\\)\\\(.*?\\\)",
    r"(?<!\\)\$\$.*?(?<!\\)\$\$",
    r"(?<!\\)\$(?:\\.|[^$\\])+\$",
]
# In Markdown, "$5 when" is money. Inline math may wrap, but not past a
# blank line.
TEXT_MATH = TEX_MATH[:3] + [
    r"(?<!\\)\$\$.+?\$\$",
    r"(?<![\\$])(?<![^\W_])\$(?=[^\s$])(?!\.?\d[\d.,]*[\s,.;:)]+[A-Za-z]{2})"
    r"(?:\\.|[^$\\\n]|\n(?![ \t]*\n))*(?<=[^\s(\[{])\$(?![\d$])",
]
PRICE = re.compile(r"\.?\d")
KEYED = re.compile(r"\\(\w*cite\w*|(?!href|hyperref)\w*ref(?:range)?|label)(\*?)"
                   r"((?:\s*\[[^\]]*\])*\s*\{[^}]*\}(?:\s*(?:\[[^\]]*\]\s*)*\{[^}]*\})*)", re.I)
AT_KEY = re.compile(r"(?<![\w.])@\w[\w:./-]*\w|(?<![\w.])@\w")  # Pandoc citation
EMAIL = re.compile(r"(?:\\_|[\w.+-])+@[\w-]+(?:\.[\w-]+)+")
URL = re.compile(r"(?:https?://|ftp://|www\.|(?<![^\W_])(?:doi:\s?|arxiv:\s?|10\.\d{4,}/))[^\s<>\"'{}\]]+", re.I)
# A Markdown link's target or key, a link definition, and an HTML tag.
LINK = re.compile(r"(?<=\])\(\s*(?:<[^<>\n]*>|(?:[^\s()]|\([^\s()]*\))+)|(?<=\])\[[^\]\n]+\]|\[\^[^\]\n]+\]"
                  r"|^ {0,3}\[[^\]\n]+\]:[ \t]*\S+|</?[A-Za-z][^<>$\n]*>", re.M)
TELETYPE = re.compile(r"\\texttt\s*\{(?:\\.|[^{}\\])*\}", re.S)
# Bare macros that only format, so adding or dropping one is harmless.
FORMAT = set("item par noindent centering ldots dots quad qquad small large Large LARGE huge "
             "footnotesize scriptsize bfseries itshape ttfamily toprule midrule bottomrule "
             "normalsize newline linebreak newpage clearpage hfill vfill maketitle bf it em "
             "tt sc rm sf medskip bigskip smallskip hline url href".split())
# Any other command with an option or a one-word argument is locked with
# them, unless the argument is prose. A number's unit is locked too.
PROSE = re.compile(r"text(?!color|tt)\w*|emph|underline|mbox|uline|item|(sub)*(section|paragraph)|chapter|part"
                   r"|title|author|date|caption\w*|footnote\w*|thanks")
COMMAND = re.compile(r"(?<!\\)\\([A-Za-z]+)\*?(?=[\[{])((?:\s*\[[^\]]*\])*)(\s*\{[^{}\s]*\}(?:(?<=\d\})\s*\{[^{}\s]*\})*)?")
MACRO = re.compile(r"(?<!\\)\\([A-Za-z]+)(?![A-Za-z])(?![\[{][^}])")
# A sign counts unless it joins two things, as in GPT-4 or 3-5.
NUMBER = re.compile(r"(?:(?<![^\W_])(?<![.)\]}%-])[-+\u2212])?(?:\\?[$\u20ac\u00a3\u00a5])?(?:\d+(?:[.,:/-]\d+)*|(?<![^\W_])(?<!\.)\.\d+)"
                    r"(?:[eE][-+\u2212]?\d+)?(?:(?:\\,|~|\s)?\\?%)?")


def squeeze(s):
    return re.sub(r"\s+", "", s)


def spaced(s):
    """Tidy some code. Inline code may wrap; a block keeps its spaces."""
    if s.count("\n") > 1:
        return s.strip().replace("\n", "\\n")
    return " ".join(s.split())


def between(text, math):
    """Lock text between neighboring dollar signs that could be a formula.

    Near money, shell variables or quotes, the math pattern can pair the
    wrong signs. A formula always sits between two neighboring signs and
    hugs both, so locking every such stretch may raise a false alarm but
    does not hide a change.
    """
    toks = []
    paired = {match.span() for match in math.finditer(text)}
    signs = list(re.finditer(r"(?<!\\)\$+|\n[ \t]*\n", text))
    for left, right in zip(signs, signs[1:]):
        inner = text[left.end():right.start()]
        if (left.group(0)[0] == right.group(0)[0] == "$" and inner == inner.strip() != ""
                and inner[-1] not in "([{" and not PRICE.match(text, right.end())
                and (left.start(), right.end()) not in paired):
            toks.append("math?:" + squeeze(inner))
    return toks


def indented(text, toks):
    """Lock indented Markdown code: four spaces after a blank line, not in a list."""
    out, in_list, after_gap = [], False, True
    for line in text.split("\n"):
        if not line.strip():
            after_gap = True
        elif re.match(r" {0,3}(?:#{1,6} |>)", line):
            in_list, after_gap = False, True
        elif re.match(r"(?: {4}|\t)", line) and after_gap and not in_list:
            toks.append("code:" + line.rstrip())
            line = ""
        elif re.match(r"\s*(?:[-*+]|\d+[.)])\s", line):
            in_list, after_gap = True, False
        else:
            if after_gap and not line[0].isspace():
                in_list = False
            after_gap = False
        out.append(line)
    return "\n".join(out)


def locked(text, tex):
    """Return the list of locked tokens; each kind is in reading order."""
    toks = []

    def take(kind):
        def repl(match):
            tidy = spaced if kind == "code" else squeeze
            toks.append(f"{kind}:{tidy(match.group(0)).replace(BREAK, chr(92) * 2)}")
            return " "
        return repl

    def scan(match):
        if match.group("code"):
            return take("code")(match)
        if match.group("comment"):
            return ""
        if match.group("url") is not None:
            if match.group("option"):
                toks.append("command:href" + squeeze(match.group("option")))
            toks.append("url:" + squeeze(match.group("url")).replace("\\", ""))
            return " "
        return match.group(0)

    if tex:
        text = TEX_SCAN.sub(scan, text.replace("\\\\", BREAK))
        text = TELETYPE.sub(take("code"), text)
    else:
        for pat in TEXT_CODE:
            text = re.sub(pat, take("code"), text, flags=re.S | re.M)
        text = indented(text, toks)
        text = LINK.sub(take("link"), text)
    math = re.compile("|".join(TEX_MATH if tex else TEXT_MATH), re.S)
    if not tex:
        toks += between(text, math)
    text = math.sub(take("math"), text)

    def keyed(match):
        cmd, star, args = match.groups()
        cmd = cmd.lower()
        for note, keys in re.findall(r"(\[[^\]]*\])|\{([^}]*)\}", args):
            if note:
                toks.append(f"{cmd}-note:{squeeze(note)}")
            else:
                toks.extend(f"{cmd}{star}:{key.strip()}" for key in keys.split(","))
        return " "

    text = KEYED.sub(keyed, text)

    def url(match):
        whole = match.group(0)
        found = whole.rstrip(".,;:!?*_")
        while found.endswith(")") and found.count(")") > found.count("("):
            found = found[:-1].rstrip(".,;:!?*_")
        toks.append("url:" + found)
        return " " + whole[len(found):]

    def command(match):
        name, options, word = match.groups(default="")
        if PROSE.fullmatch(name) or not options + word.strip().strip("{}"):
            return match.group(0)
        if name == "hyperref":  # its braces enclose prose
            toks.append(f"command:{name}{squeeze(options)}")
            return " " + word
        toks.append(f"command:{name}{squeeze(options + word)}")
        return " "

    if tex:
        text = COMMAND.sub(command, text)
    text = URL.sub(url, text)
    text = EMAIL.sub(take("email"), text)
    if not tex:
        text = AT_KEY.sub(take("cite"), text)
    if tex:
        toks += ["macro:" + name for name in MACRO.findall(text) if name not in FORMAT]
    toks += ["num:" + re.sub(r"\\,|[\\~\s]", "", num) for num in NUMBER.findall(text)]
    return toks


def is_tex(path):
    return path.lower().endswith(".tex")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return locked(fh.read(), is_tex(path))


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    if is_tex(argv[1]) != is_tex(argv[2]):
        print("locked-check: OLD and NEW must both be .tex, or neither", file=sys.stderr)
        return 2
    old_list, new_list = load(argv[1]), load(argv[2])
    old, new = Counter(old_list), Counter(new_list)
    lost, gained = old - new, new - old
    for tok, count in sorted(lost.items()):
        print(f"LOST   {tok} x{count}")
    for tok, count in sorted(gained.items()):
        print(f"GAINED {tok} x{count}")
    for kind, name in (("num:", "numbers"), ("math:", "math expressions")):
        first, second = ([tok for tok in toks if tok.startswith(kind)] for toks in (old_list, new_list))
        if first != second and sorted(first) == sorted(second):
            print(f"NOTE   the {name} appear in a new order; check that none were swapped")
    if not lost and not gained:
        print("Clean, but this check can miss a change; read the diff as well.")
    print(f"{sum(old.values())} locked tokens in old, {sum(new.values())} in new, "
          f"{sum(lost.values())} lost, {sum(gained.values())} gained")
    return 0 if not lost and not gained else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
