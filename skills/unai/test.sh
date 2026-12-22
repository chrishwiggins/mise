#!/bin/bash
# Tests for the three Python scripts. No network. usage: test.sh
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
total=0
bad=0

verdict() {   # got want label
    total=$((total + 1))
    [ "$1" = "$2" ] && return
    bad=$((bad + 1))
    echo "FAIL want $2 got $1: $3"
}

locked() {   # exit-code extension old new
    printf '%s\n' "$3" > "$work/old.$2"
    printf '%s\n' "$4" > "$work/new.$2"
    python3 "$here/locked-check.py" "$work/old.$2" "$work/new.$2" > "$work/out" 2>&1
    code=$?
    grep -q ' locked tokens in old' "$work/out" || code=crash
    verdict $code "$1" ".$2: $3 => $4"
}

lint() {   # "line:rule line:rule ..." extension text
    printf '%s\n' "$3" > "$work/draft.$2"
    # any further arguments are options for prose-lint.py
    python3 "$here/prose-lint.py" "$work/draft.$2" "${@:4}" > "$work/out" 2>&1
    grep -q ' candidates in ' "$work/out" || echo "draft.x:0: CRASH " >> "$work/out"
    got="$(sed -n 's/^.*draft\.[a-z]*:\([0-9]*\): \([A-Z0-9]*\) .*/\1:\2/p' "$work/out" | sort | xargs)"
    verdict "$got" "$1" ".$2: $3"
}

quote() {   # exit-code rule-line; the source is fixed
    printf 'Alpha one\ntwo three.\n\nThe cat sat.\n' > "$work/source.txt"
    printf '%s\n' "$2" > "$work/rules.md"
    python3 "$here/check-quotes.py" "$work/rules.md" "$work/source.txt" > "$work/out" 2>&1
    code=$?
    grep -q ' quotes checked' "$work/out" || code=crash
    verdict $code "$1" "quote: $2"
}

# A locked fact changed: must exit 1.
locked 1 md  'Growth was 50% of 12 sites.'   'Growth was 50% of 99 sites.'
locked 1 md  'From $5 to $10 in 7 years.'    'From $5 to $10 in 8 years.'
locked 1 md  'It fell 5% that year.'         'It fell 5 that year.'
locked 1 md  'In the 1980s it grew.'         'In the 1990s it grew.'
locked 1 md  'The rate was 1e-5.'            'The rate was 1e5.'
locked 1 md  'It is in [-5, 5].'             'It is in [5, 5].'
locked 1 md  'Set x=-2 here.'                'Set x=2 here.'
locked 1 md  'We found p < .05 here.'        'We found p < 05 here.'
locked 1 md  'Let $x+y$ be it.'              'Let $x-y$ be it.'
locked 1 md  'Run `ls -l` now.'              'Run `ls -a` now.'
locked 1 md  'As shown [@lee2020].'          'As shown [@lee2021].'
locked 1 md  'See https://a.org/x now.'      'See https://a.org/z now.'
locked 1 md  'See https://a.org/b_(c) now.'  'See https://a.org/b_(c now.'
locked 1 tex '\begin{align*} \alpha \end{align*}' '\begin{align*} \gamma \end{align*}'
locked 1 tex 'We saw \emph{12 patients}.'    'We saw \emph{13 patients}.'
locked 1 tex 'As in \citep[p.~3]{x}.'        'As in \citep[p.~3]{y}.'
locked 1 tex 'As in \citep[p.~3]{x}.'        'As in \citep[p.~4]{x}.'
locked 1 tex 'We saw \nPatients{} cases.'    'We saw \nControls{} cases.'
locked 1 tex 'We used \nRuns [see A] here.'  'We used [see A] here.'
locked 1 tex 'One.\\\nRuns\ trials.'         'One.\\trials.'
locked 1 tex 'Let \(x\) be it.'              'Let \(y\) be it.'
locked 1 tex 'One.\\$x = 1$ and $y = 2$.'    'One.\\$x = 9$ and $y = 2$.'
locked 1 tex 'It is $\text{\$5}$ now.'       'It is $\text{\$6}$ now.'
locked 1 tex 'The change was -3 units.'      'The change was 3 units.'
locked 1 md  'It costs $500 ($n = 10$ runs).' 'It costs $500 ($m = 10$ runs).'
locked 1 md  'Set $\text{\$a}$ here.'       'Set $\text{\$b}$ here.'
locked 1 md  'It costs $500 now.'            'It costs 500 now.'
locked 1 md  'Run `git status` now.'         'Run `gitstatus` now.'
locked 1 md  $'Run `foo\nbar` and `baz`.'    $'Run `foo\nbar` and `qux`.'
locked 1 md  $'```\nif x:\n  go\n```'        $'```\nif x:\ngo\n```'
locked 1 tex 'See \url{https://a.org/f%C3%A9} now.' 'See \url{https://a.org/f%C3%A8} now.'
locked 1 tex 'See \url{https://a.org/f%20g} for 12.' 'See \url{https://a.org/f%20g} for 99.'
locked 1 tex 'Use \verb|%d| for 12 sites.'   'Use \verb|%d| for 99 sites.'
locked 1 tex 'It grew 50\,\% then.'          'It grew 50 then.'
locked 1 tex 'See \crefrange{a}{b} now.'     'See \crefrange{a}{c} now.'
locked 1 tex 'See \cites{a}{b} now.'         'See \cites{a}{c} now.'
locked 1 tex $'\\begin{minted}{py}\nx % 2 + 3\n\\end{minted}' $'\\begin{minted}{py}\nx % 2 + 4\n\\end{minted}'
locked 1 tex 'See \url{https://a.org/$x} and $y$ is 1.' 'See \url{https://a.org/$x} and $z$ is 1.'
locked 1 tex 'See \cites[p.~1]{a}[p.~2]{b}.' 'See \cites[p.~1]{a}[p.~2]{d}.'
locked 1 tex 'See \cites[p.~1]{a}[p.~2]{b}.' 'See \cites[p.~1]{a}[p.~3]{b}.'
locked 1 md $'Let $a +\nb = d$ be it.'       $'Let $a +\nb = e$ be it.'
locked 1 md 'It costs $5, or *$x$* a unit.'  'It costs $5, or *$y$* a unit.'
locked 1 md 'It is $5 when "$x$" is set.'    'It is $5 when "$y$" is set.'
locked 1 md "Let \$x^*\$ and \$f'\$ be it."  "Let \$x^*\$ and \$g'\$ be it."
locked 1 md 'The slope was _-5_ then.'       'The slope was _5_ then.'
locked 1 md 'So _$p < 0.05$_ is it.'          'So _$p > 0.05$_ is it.'
locked 1 md 'It is $5/hr when "$x$" is set.'  'It is $5/hr when "$y$" is set.'
locked 1 md 'It is $5M, or *$x + y$* now.'    'It is $5M, or *$x - y$* now.'
locked 1 md 'It takes $2 log n$ steps.'       'It takes $2 log k$ steps.'
locked 1 md 'The rate was _.5_ then.'         'The rate was _5_ then.'
locked 1 tex $'See \\cites{a}\n{b} now.'       $'See \\cites{a}\n{d} now.'
locked 1 md 'It is $5, *$x^*$*, not "$z$".'   'It is $5, *$y^*$*, not "$z$".'
locked 1 tex 'See \hyperref[sec:a]{the proof}.' 'See \hyperref[sec:b]{the proof}.'
locked 1 tex 'See \hyperref[sec:a]{the proof}.' 'See the proof.'
locked 1 tex 'It is \SI{3}{\metre} now.'       'It is \SI{3}{\second} now.'
locked 1 tex 'See \url{a.org/x} now.'         'See \url{a.org/y} now.'
locked 1 tex 'Ask \href{mailto:a}{us} now.'   'Ask \href{mailto:b}{us} now.'
locked 1 tex 'See \includegraphics[width=\textwidth]{a}.' 'See \includegraphics[width=\textwidth]{b}.'
locked 1 md 'It is $.50, "$f(x)$" or "$z$".'  'It is $.50, "$f(y)$" or "$z$".'
locked 1 md 'It is $5, *$f(x)$*, or *$.50*.'  'It is $5, *$f(y)$*, or *$.50*.'
locked 1 md 'It is $5, *$f(x)$*, or "$HOME".' 'It is $5, *$f(y)$*, or "$HOME".'
locked 1 md 'Set "$HOME", *$x$* or "$PATH".'  'Set "$HOME", *$y$* or "$PATH".'
locked 1 tex '\bibitem{lee} A. Lee.'          '\bibitem{poe} A. Lee.'
locked 1 tex '\begin{lemma} It is so.'        '\begin{claim} It is so.'
locked 1 tex 'At \href[a=b]{a.org/f%20g}{it} 12.' 'At \href[a=b]{a.org/f%20g}{it} 99.'
locked 1 tex 'At \href[page=12]{a.pdf}{it}.'  'At \href[page=13]{a.pdf}{it}.'
locked 1 tex 'Run \texttt{git status} now.'   'Run \texttt{git diff} now.'
locked 1 tex $'\\bibitem[Lee]\n{lee_a} Lee.'  $'\\bibitem[Lee]\n{lee_b} Lee.'
locked 1 md $'Run this:\n\n    fetch.sh'      $'Run this:\n\n    test.sh'
locked 1 md 'See [the note](a/b.md) now.'     'See [the note](a/c.md) now.'
locked 1 md 'See [the note][lee] now.'        'See [the note][poe] now.'
locked 1 md 'See doi:10.1000/abc now.'        'See doi:10.1000/abd now.'
locked 1 md 'Let \(x + y\) be it.'            'Let \(x - y\) be it.'
locked 1 tex 'Ask al\_smith@example.org.'    'Ask bo\_smith@example.org.'
locked 1 md 'Ask al@example.org.'            'Ask bo@example.org.'
locked 1 tex 'In \path{a_%03d.csv}, 100 rows.' 'In \path{a_%03d.csv}, 500 rows.'
locked 1 tex 'In \path{a_%03d.csv} now.'     'In \path{a_%04d.csv} now.'
locked 1 md $'Run:\n\n    if ok:\n        go()\n    end()' $'Run:\n\n    if ok:\n        go()\n        end()'
locked 1 md $'- One.\n## Usage\n\n    fetch.sh' $'- One.\n## Usage\n\n    test.sh'
locked 1 md $'- Run:\n\n    ```\n    a\n\n    b\n    ```' $'- Run:\n\n    ```\n    a\n\n    k\n    ```'
locked 1 md 'Use <img src="a.png"> here.'    'Use <img src="b.png"> here.'
# Only the prose changed: must exit 0.
locked 0 md $'When $i<n$, it is slow.\n\n> A note.' $'When $i<n$, it is low.\n\n> A note.'
locked 0 md 'See [the note](a/b.md) now.'     'Now see [this note](a/b.md).'
locked 0 md $'- One item.\n\n    More here.'  $'- One item.\n\n    More there.'
locked 0 tex 'See \hyperref[sec:a]{here}.'    'See \hyperref[sec:a]{there}.'
locked 0 tex 'See \hyperref[sec:a]{the proof}.' 'See \hyperref[sec:a]{our proof}.'
locked 0 tex 'It is \textbf{very} \emph{good}.' 'It is \emph{good}.'
locked 0 tex '\section*{Overview} It rose.'   '\section*{Summary} It rose.'
locked 0 md 'We set $HOME and $PATH now.'     'Now we set $HOME and then $PATH.'
locked 0 md 'It is now $5/hr, or *$x$* a day.' 'It is $5/hr, or *$x$* a day.'
locked 0 md $'Now let $a +\nb = d$ be it.'   'Let $a + b = d$ be it.'
locked 0 md $'It cost $5 to\n$10, and $x$ rose.' $'It cost $5 to $10,\nand $x$ rose.'
locked 0 md  'It costs $500 ($n = 10$ runs).' 'It costs $500 (for $n = 10$ runs).'
locked 0 md  $'Run `git\nstatus` now.'       'Now run `git status`.'
locked 0 tex 'One. % \verb|x| \url{https://a.org}' 'One.'
locked 0 tex 'It grew 50\,\% then.'          'Then it grew 50\%.'
locked 0 tex 'We {\bfseries saw} \emph{ it }.' 'We saw it.'
locked 0 md  'It is a fact that 12 sites grew 50%.' '12 sites grew 50%.'
locked 0 md  'From $5 up to $10 it rose.'    'It rose from $5 to $10.'
locked 0 md  'It is $100 and the regex is `bar$`.' 'It is $100 while the regex is `bar$`.'
locked 0 md  'Use `$$` first, then `$$` again.' 'Use `$$` first and `$$` again.'
locked 0 md  'Read https://a.org/post!'      'Read https://a.org/post.'
locked 0 md  'GPT-4 has 3-5 modes.'          'There are 3-5 modes in GPT-4.'
locked 0 tex 'We \emph{clearly} saw $x$ in 12.' 'We saw $x$ in 12.'
locked 0 tex 'So $x + y$ is 3\%. % note 99'  '3\% is $x+y$. % note 11'
locked 0 tex 'One.\\% note 99'               'One.\\% note 11'
locked 0 tex 'It is $\text{\$5}$. Later $y$.' 'It is $\text{\$5}$. Next $y$.'
locked 0 tex 'As in \cref{a}, it rose.'      '\Cref{a} shows it rose.'
locked 0 tex 'See \url{https://a.org/b,c}.'  'See \href{https://a.org/b,c}{this}.'

note() {   # yes-or-no old new; is there a NOTE about a new order?
    locked 0 md "$2" "$3"
    got=no
    grep -q '^NOTE' "$work/out" && got=yes
    verdict "$got" "$1" "note: $2 => $3"
}
note yes 'From 10 to 50.'       'From 50 to 10.'
note yes 'It is $a$, not $b$.'  'It is $b$, not $a$.'
note yes 'It is $a$, not $$b$$.' 'It is $$b$$, not $a$.'
note no  'It is $a$ and 10.'    'It is 10 and $a$.'

lint '' tex 'See \crefrange{sec:a}{sec:very} for it.'
lint '3:SV' md '# The fact that is very good

This is very good.'
lint '1:SV' md 'We tested models, e.g. linear, tree, etc.'
lint '1:S10' md 'The method is expected to be fast, and an evaluation of it was performed.'
lint '1:S10' md 'Gold was not allowed to be exported.'
lint '1:S16' md 'They only found two of the mistakes.'
lint '1:S14' md 'We ran it, and it passed. We saved it, and it stayed. We sold it, and it left.'
lint '' md '---
name: the fact that
---
Run ``very `bad` `` now, and see.'
lint '5:SV' tex '\includegraphics[
  width=3in
]{fig.png}

This result is very strong.'
lint '' tex '\section[Short]{\emph{A} very important result}'
lint '' tex 'It has one line.\\% very bad comment'
lint '1:SV' tex 'It is $\text{\$5}$ now. This is very clear. It is $y$ here.'

lint '' md 'This showed a gain. Analysis proved the bound. Software failed under load.'
lint '2:SV' md '- Main point
    - The nested point is very plain.'
lint '' md 'An example follows.

    this is very much code'
lint '2:SV' md 'Run `foo
bar` and very `baz` now.'
lint '' md 'If the variance grows, then the test loses power.'
lint '1:S5' md 'The variance grows, therefore the test loses power.'
lint '' md 'We measured speed, cost, and memory. We logged errors, retries, and timeouts. We checked CPU, disk, and network.'
lint '2:SV' md 'We ran the benchmark across all twelve sites
and recorded that latency was very high.' --lines 2-2
lint '1:SV' md 'It was found to be very slow.' --only SV
lint '1:SV 2:SV' tex 'Use \verb|%d| because it is very clear.
See \url{https://a.org/very%20good} as it is very slow.'
lint '1:S2 1:S4' md 'It was red, white and blue, so we left.'

quote 0 'L1: "Alpha one two three."'
quote 0 'L4: "The cat"'
quote 1 'L4: "he cat"'
quote 1 'L4: ""'
quote 1 'L4: "The cat".'
quote 1 'L2: "two three. The cat"'
quote 1 'L1: "two three."'

echo "$total tests, $bad failed"
[ "$bad" = 0 ]
