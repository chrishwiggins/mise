#!/usr/bin/env python3
"""List places where a draft may break a rule in Strunk's The Elements
of Style (1920). Every hit is a candidate to judge, not an error.

Usage: prose-lint.py FILE [--lines A-B] [--only S10,S13,...]

Ids are those in references/strunk-1920.md: S1 to S18 are Strunk's
numbered rules, SV is his chapter V, on misused words. Only rules that
a pattern can catch are here.

In a .tex file, math, code, citations, comments, headings and whole
figures and tables, captions included, are skipped. In any other file,
front matter, code, headings and block quotes are skipped, and % and $5
are ordinary text.
"""
import argparse
import re

MATH_ENVS = ("equation|align|alignat|flalign|eqnarray|gather|multline|"
             "math|displaymath|figure|table|tabular")
ABBREVIATION = re.compile(r"(?:\b(?:e\.g|i\.e|cf|vs|al|Dr|Mr|Mrs|Ms|Prof|St|Figs?|Eqs?|Secs?|Refs?|Nos?|pp?)|\b[A-Z])\.$")


# Read left to right, so a % in code or a URL does not start a comment.
TEX_SCAN = re.compile(
    r"(?P<code>\\begin\{([vV]erbatim|lstlisting|minted)(\*?)\}.*?\\end\{\2\3\})"
    r"|(?P<inline>\\(?:texttt|lstinline(?:\[[^\]]*\])?)\{[^{}]*\}"
    r"|\\(?:verb|lstinline(?:\[[^\]]*\])?)\*?([^\w\s*\[{])[^\n]*?\5"
    r"|\\(?:url|path)\s*\{[^{}]*\})"
    r"|(?P<link>\\href(?:\s*\[[^\]]*\])?\s*\{[^{}]*\})|\\%"
    r"|(?P<line>^[ \t]*%[^\n]*)|(?P<comment>%[^\n]*)", re.S | re.M)
SPAN = r"(?<!`)(`+)(?!`)(?:[^\n]|\n(?![ \t]*\n))*?(?<!`)\1(?!`)"  # inline code


def blank(match):
    """Erase a match but keep its line breaks, so line numbers stay true."""
    return re.sub(r"[^\n]", " ", match.group(0))


def symbol(match):
    """Replace inline math with one word, keeping its line breaks."""
    return " X " + "\n" * match.group(0).count("\n")


def scan(match):
    if match.group("inline"):
        return symbol(match)
    if match.group("line"):
        # A comment on its own line does not end a paragraph, so leave
        # a mark that is not a blank line.
        return "\x00"
    if match.group("code") or match.group("link") or match.group("comment"):
        return blank(match)
    return match.group(0)


def strip_tex(text):
    text = text.replace("\\\\", "  ")  # a line break; keeps "\\\\%" a comment
    text = TEX_SCAN.sub(scan, text)
    if r"\begin{document}" in text:
        text = re.sub(r"\A.*?\\begin\{document\}", blank, text, flags=re.S)
    text = re.sub(r"\\begin\{(" + MATH_ENVS + r")(\*?)\}.*?\\end\{\1\2\}", blank, text, flags=re.S)
    text = re.sub(r"(?<!\\)\\\[.*?\\\]|(?<!\\)\$\$.*?\$\$", blank, text, flags=re.S)
    text = re.sub(r"(?<!\\)\\\(.*?\\\)|(?<!\\)\$(?:\\.|[^$\\])+\$", symbol, text, flags=re.S)
    text = re.sub(r"~?\\(?:\w*cite\w*|\w*(?<!hyper)ref|label)(?:range)?\*?(?:(?:\[[^\]]*\])*\{[^}]*\})+", blank, text)
    text = re.sub(r"\\(?:chapter|(?:sub)*section|(?:sub)?paragraph)\*?(?:\[[^\]]*\])?"
                  r"\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}", blank, text)
    text = re.sub(r"\\(?:begin|end|\w*color)\{[^}]*\}(?:\[[^\]]*\])?", blank, text)
    text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", blank, text)
    return re.sub(r"[~{}]", " ", text)


def strip_blocks(text):
    """Blank headings, block quotes and indented code, but not list items."""
    out, in_list, after_gap = [], False, True
    for line in text.split("\n"):
        if not line.strip():
            after_gap = True
        elif re.match(r" {0,3}(?:#{1,6} |>)", line):
            line, in_list = "", False
        elif re.match(r"(?: {4}|\t)", line) and after_gap and not in_list:
            line = ""  # code; the next indented line is code too
        elif re.match(r"\s*(?:[-*+]|\d+[.)])\s", line):
            in_list, after_gap = True, False
        else:
            if after_gap and not line[0].isspace():
                in_list = False
            after_gap = False
        out.append(line)
    return "\n".join(out)


def strip_text(text):
    text = re.sub(r"(?s)\A---\n.*?\n---(?=\n|\Z)", blank, text)
    text = re.sub(r"(?ms)^ {0,3}(```+|~~~+).*?^ {0,3}\1[^\n]*$", blank, text)
    return re.sub(SPAN, symbol, strip_blocks(text))


def paragraphs(text, tex):
    """Yield one list of (line numbers, sentence) for each paragraph.
    There is one line number for each character of the sentence."""
    lines = (strip_tex if tex else strip_text)(text).split("\n")
    chunk = []
    for n, line in enumerate(lines + [""], 1):
        if line.strip():
            if not tex and re.match(r"\s*(?:[-*+]|\d+[.)])\s", line) and chunk:
                yield split(chunk)
                chunk = []
            chunk.append((n, line.replace("\x00", "")))
        elif chunk:
            yield split(chunk)
            chunk = []


def split(chunk):
    joined, where = "", []
    for n, line in chunk:
        joined += line + " "
        where += [n] * (len(line) + 1)
    found, start = [], 0
    for match in re.finditer(r"[.?!]+[\"')\]]*\s+|$", joined):
        piece = joined[start:match.end()]
        if match.group(0) and ABBREVIATION.search(piece.rstrip()):
            continue
        if len(piece.split()) >= 3:
            words = list(re.finditer(r"\S+", piece))
            spots = []
            for word in words:
                spots += where[start + word.start():start + word.end()]
                spots.append(spots[-1])  # the space after the word
            found.append((spots, " ".join(word.group(0) for word in words)))
        start = match.end()
    return found


BE = r"\b(?:is|are|was|were|be|been|being)"
ACTION = r"\w+(?:tion|sion|ment|ance|ence|ysis|vey|al)"
NOT_PARTICIPLES = r"(?!(?:red|need|speed|indeed|even|often|then|when|seven|ten|open|men|women|children)\b)"
PARTICIPLE = NOT_PARTICIPLES + r"\w+(?:ed|en|own|ought|uilt|ade)"

# (id, pattern, comment). Patterns ignore case unless marked (?-i:...).
TESTS = [
    ("S1", r"\b(?-i:[A-Z])\w+s'(?=\s)", "possessive singular takes 's; fine if plural"),
    ("S2", r"\b\w+, \w+ (?:and|or) \w+", "a series takes a comma before the conjunction"),
    ("S4", r"[,;] so (?!that\b|far\b|long\b|much\b|many\b)", "'so' as a connective is colloquial"),
    ("S5", r", (?:accordingly|besides|then|therefore|thus),? (?:the|a|an|it|they|we|he|she|this|these|that|there|I)\b",
     "two clauses joined by a comma need a semicolon"),
    ("S10", BE + r" (?:\w+ly )?(?:not )?" + PARTICIPLE + r" to (?:be|have been) (?:\w+ly )?" + PARTICIPLE + r"\b", "a passive depending on a passive"),
    ("S10", ACTION + r"\b[^.,;]{0,60} " + BE + r" (?:\w+ly )?(?:made|effected|performed|conducted|carried out|undertaken|accomplished)\b",
     "the noun holds the action and the verb is empty"),
    ("S10", BE + r" (?:\w+ly )?" + PARTICIPLE + r"\b", "passive; keep it if the subject is the topic"),
    ("S11", r"\bnot (?:honest|important|very|many|much|often|remember|pay (?:any )?attention|have (?:much|any)|the same|possible|certain|able)\b",
     "say what is, not what is not"),
    ("S13", r"\bquestion (?:as to )?whether\b", "say 'whether'"),
    ("S13", r"\bno doubt but that\b", "say 'no doubt'"),
    ("S13", r"\bused for \w+ purposes\b", "say 'used for ...'"),
    ("S13", r"\bis (?:a|an) (?:man|woman|person|one|subject|topic|question) (?:who|which|that)\b", "go straight to the verb"),
    ("S13", r"\bin an? \w+ (?:manner|fashion|way)\b", "an adverb may do"),
    ("S13", r"\bthe fact that\b", "Strunk: revise it out of every sentence"),
    ("S13", r", (?:who|which) (?:is|are|was|were)\b", "'who is' and 'which was' are often superfluous"),
    ("S16", r"\ball\b[^.,;]{1,50}\b(?:not|never)\b", "'all ... not' may mean 'not all'"),
    ("S16", r"\bonly (?:found|saw|showed|used|had|took|made|gave|got|works?|appl(?:y|ies)|occurs?|\w+ed)\b",
     "put 'only' next to the word it limits"),
    ("SV", r"\b(?:is|was|has(?:n't)?|had)(?: \w+)? (?:not )?(?:been )?the case that\b|\bin (?:many|most|some|all|few|both|such) cases\b",
     "'case' is usually unnecessary"),
    ("SV", r"\bof an? (?:\w+ )?\w+ (?:character|nature)\b", "an adjective may do"),
    ("SV", r"\b(?:an?|the|one|another|key|important|major|critical) (?:\w+ )?(?:factor|feature)\b", "hackneyed; say what it does"),
    ("SV", r"\b(?:it is|an?|is) (?:\w+ )?interesting(?:ly)?\b|^interestingly\b", "make it interesting instead of saying so"),
    ("SV", r"\b(?:very|certainly)\b", "use a word strong in itself"),
    ("SV", r"\bliterally\b", "wrong with a metaphor or an exaggeration"),
    ("SV", r"\b(?:such as|for example|e\.g\.)[^.;]*\betc\b", "no 'etc.' after 'such as' or 'for example'"),
]
TESTS = [(rule, re.compile(pattern, re.I), note) for rule, pattern, note in TESTS]
CONDITION = re.compile(r"\b(?:if|when|whenever|once|since|because|although|unless|suppose|let)\b", re.I)
SERIES = re.compile(r"(?:, (?:[\w-]+ ){0,2}[\w-]+)+, (?:and|or) ")
LOOSE = re.compile(r", (?:and|but|so|who|which|when|where|while) ")
ONE_OF_THE_MOST = re.compile(r"\bone of the (?:most|\w+est)\b", re.I)


def lint(sentences):
    """Yield (line, id, message) for one paragraph."""
    for spots, sentence in sentences:
        passive = False  # a specific S10 hit replaces the plain one
        for rule, pattern, note in TESTS:
            hit = pattern.search(sentence)
            if not hit or (passive and note.startswith("passive;")):
                continue
            if rule == "S5" and CONDITION.search(sentence[:hit.start()]):
                continue  # "If it grows, then the test fails" is one clause
            passive = passive or rule == "S10"
            yield spots[hit.start()], rule, f"'{hit.group(0).strip()}': {note}"
    if sentences and ONE_OF_THE_MOST.search(sentences[0][1]):
        yield sentences[0][0][0], "SV", "'one of the most' to open a paragraph is threadbare"
    run = []
    for spots, sentence in sentences + [([0], "")]:
        if len(LOOSE.findall(SERIES.sub(" ", sentence))) == 1:
            run.append(spots[0])
            continue
        if len(run) >= 3:
            yield run[0], "S14", f"{len(run)} sentences in a row have the same two-part shape"
        run = []


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--lines", metavar="A-B", help="report only these lines")
    parser.add_argument("--only", metavar="IDS", help="report only these rules, comma-separated")
    args = parser.parse_args()
    low, high = 1, float("inf")
    if args.lines:
        match = re.fullmatch(r"(\d+)-(\d+)", args.lines)
        if not match:
            parser.error("--lines wants two numbers, such as 10-40")
        low, high = map(int, match.groups())
        if low > high:
            parser.error("--lines wants the smaller number first")
    only = {name.strip().upper() for name in args.only.split(",")} if args.only else None
    if only and not only <= {rule for rule, _, _ in TESTS} | {"S14"}:
        parser.error("no pattern for " + ", ".join(sorted(only - {rule for rule, _, _ in TESTS} - {"S14"})))
    with open(args.file, encoding="utf-8") as fh:
        text = fh.read()
    count = hits = 0
    for sentences in paragraphs(text, args.file.lower().endswith(".tex")):
        count += sum(spots[0] <= high and spots[-1] >= low for spots, _ in sentences)
        for n, rule, message in sorted(lint(sentences)):
            if low <= n <= high and (not only or rule in only):
                hits += 1
                print(f"{args.file}:{n}: {rule} {message}")
    print(f"{hits} candidates in {count} sentences")


if __name__ == "__main__":
    main()
