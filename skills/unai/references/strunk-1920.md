# Strunk, The Elements of Style (1920): the rules

Source: William Strunk Jr., The Elements of Style, Harcourt, Brace and
Howe, 1920. Project Gutenberg eBook #37134, in the public domain in
the United States. `fetch.sh` downloads the text.

This is Strunk's own book. Later editions were revised and extended by
others and are still in copyright. Nothing here comes from them.

Each quote is given as L<n>: "<text>". The number is the line of the
Gutenberg text where the quote starts. Underscores mark Strunk's italics.
`check-quotes.py` verifies every quote. Text outside the quotes is
this file's own summary, and each "Apply" line is advice for using the
rule on present-day drafts, not something Strunk wrote.

Strunk did not mean his rules as laws, and neither does this skill:

    L192: "It is an old observation that the best writers sometimes disregard the rules of rhetoric."

    L195: "Unless he is certain of doing as well, he will probably do best to follow the rules."

Rules marked (lint) have a pattern in `prose-lint.py`. The pattern
finds candidates. A reader decides.

## Usage

### S1. Possessive singular (lint)

    L206: "1. Form the possessive singular of nouns by adding 's."

Apply: "Jones's data". House style may differ for names in
established terms, such as Bayes' theorem.

### S2. Serial comma (lint)

    L234: "2. In a series of three or more terms with a single conjunction, use a comma after each term except the last."

Apply: only if the user's own style agrees. Many house styles omit
this comma.

### S3. Parenthetic expressions

    L253: "3. Enclose parenthetic expressions between commas."

    L261: "But whether the interruption be slight or considerable, he must never insert one comma and omit the other."

Apply: a clause that identifies its noun takes no commas; a clause
that adds a side fact takes two. "The estimator, which is unbiased"
states a property. "The estimator that is unbiased" picks one out.

### S4. Comma before a conjunction joining clauses (lint)

    L348: "4. Place a comma before a conjunction introducing a co-ordinate clause."

    L358: "Further, _and_ is the least specific of connectives."

Apply: when "and" joins a cause to its result, name the relation:
"because the variance is small, the test has power". Strunk also finds
"so" as a connective colloquial (L389); in informal text, leave it.

### S5. Comma splice (lint)

    L421: "5. Do not join independent clauses by a comma."

    L452: "this simple method of indicating relationship between statements is one of the most useful devices of composition."

Apply: the method in L452 is the semicolon. It is often the best
replacement for a dash.

### S6. Fragments

    L477: "6. Do not break sentences in two."

    L495: "The writer must, however, be certain that the emphasis is warranted,"

Apply: a verbless sentence for effect ("A large effect.") is a common
habit of machine text. Join it to its neighbor.

### S7. Opening participle

    L504: "7. A participial phrase at the beginning of a sentence must refer to the grammatical subject."

    L546: "Wondering irresolutely what to do next, the clock struck twelve."

Apply: L546 is one of Strunk's examples of the error. Scientific
methods sections often break this rule with no harm to the reader;
flag only a phrase that a reader could attach to the wrong thing.

## Composition

### S8. One paragraph to each topic

    L554: "8. Make the paragraph the unit of composition: one paragraph to each topic."

    L614: "As a rule, single sentences should not be written or printed as paragraphs."

Apply: a string of one-sentence paragraphs is another machine habit.
One used as a transition is fine.

### S9. Topic sentence

    L626: "9. As a rule, begin each paragraph with a topic sentence, end it in conformity with the beginning."

    L643: "Ending with a digression, or with an unimportant detail, is particularly to be avoided."

Apply: ending in conformity does not mean repeating the opening. Cut a
last sentence that only sums up.

### S10. Active voice (lint)

    L744: "10. Use the active voice."

    L762: "This rule does not, of course, mean that the writer should entirely discard the passive voice, which is frequently convenient and sometimes necessary."

    L773: "The need of making a particular word the subject of the sentence will often, as in these examples, determine which voice is to be used."

    L777: "As a rule, avoid making one passive depend directly upon another."

    L790: "A common fault is to use as the subject of a passive construction a noun which expresses the entire action, leaving to the verb no function beyond that of completing the sentence."

Apply: L790 is the most useful part. "Estimation of the parameters was
performed" becomes "We estimated the parameters". Keep a passive whose
subject is what the paragraph is about (L773).

### S11. Positive form (lint)

    L833: "11. Put statements in positive form."

    L835: "Make definite assertions. Avoid tame, colorless, hesitating, non-committal language. Use the word _not_ as a means of denial or in antithesis, never as a means of evasion."

    L859: "the reader is dissatisfied with being told only what is not; he wishes to be told what is."

Apply: "does not perform very well" is evasion; give the number. "Was
not significant" is denial; leave it. This rule never justifies
cutting a hedge that reports real uncertainty.

Machine text overuses the "not X, but Y" form. L835 permits "not" in
antithesis, but check that someone actually holds X.

### S12. Definite, specific, concrete

    L894: "12. Use definite, specific, concrete language."

    L953: "In exposition and in argument, the writer must likewise never lose his hold upon the concrete, and even when he is dealing with general principles, he must give particular instances of their application."

Apply: replace a vague quantity with the measured one, if the draft or
its sources give it. If they do not, ask. Never invent a detail.

### S13. Omit needless words (lint)

    L979: "13. Omit needless words."

    L981: "A sentence should contain no unnecessary words, a paragraph no unnecessary sentences, for the same reason that a drawing should have no unnecessary lines and a machine no unnecessary parts."

    L984: "This requires not that the writer make all his sentences short, or that he avoid all detail and treat his subjects only in outline, but that he make every word tell."

    L1018: "In especial the expression _the fact that_ should be revised out of every sentence in which it occurs."

    L1047: "_Who is_, _which was_, and the like are often superfluous."

Apply: by L984, concise does not mean short. Keep the detail a reader
needs. A row of clipped sentences is no better than a padded one.

### S14. Loose sentences (lint)

    L1084: "14. Avoid a succession of loose sentences:"

    L1089: "a series soon becomes monotonous and tedious."

    L376: "But a writer may err by making his sentences too uniformly compact and periodic, and an occasional loose sentence prevents the style from becoming too formal and gives the reader a certain relief."

Apply: a loose sentence here is two clauses joined by "and", "but" or
a relative. Recast some in a run of three or more, not all.

### S15. Parallel form

    L1121: "15. Express co-ordinate ideas in similar form."

    L1130: "The unskillful writer often violates this principle, from a mistaken belief that he should constantly vary the form of his expressions."

Apply: use one word for one thing. If it is "the estimator" in one
sentence, it is not "the procedure" in the next.

### S16. Keep related words together (lint)

    L1197: "16. Keep related words together."

    L1268: "Modifiers should come, if possible, next to the word they modify."

    L1276: "He only found two mistakes."

Apply: L1276 is Strunk's example of the error; he corrects it to "He
found only two mistakes". Look also for a long phrase between a
subject and its verb, and put the phrase first.

### S17. One tense in summaries

    L1289: "17. In summaries, keep to one tense."

    L1317: "He should indicate clearly at the outset, once for all, that what follows is summary, and then waste no words in repeating the notification."

    L1328: "But he should aim to write an orderly discussion supported by evidence, not a summary with occasional comment."

Apply: in a literature review, name the source once and then give its
content, without a new "the authors argue" in each sentence.

### S18. Emphatic words at the end

    L1336: "18. Place the emphatic words of a sentence at the end."

    L1353: "The word or group of words entitled to this position of prominence is usually the logical predicate, that is, the _new_ element in the sentence,"

    L1392: "The principle that the proper place for what is to be made most prominent is the end applies equally to the words of a sentence, to the sentences of a paragraph, and to the paragraphs of a composition."

Apply: end on the finding, not on a trailing qualifier or a
participial phrase such as "highlighting its importance".

## SV. Words and expressions (lint)

Strunk's chapter V lists words commonly misused. Many entries are
dated. These still help.

    L1544: "If the writer will make it his purpose from the beginning to express accurately his own individual thought, and will refuse to be satisfied with a ready-made formula that saves him the trouble of doing so,"

    L1549: "his proper course will probably be not to patch up the sentence by substituting one word or set of words for another, but to recast it completely,"

- case:

      L1601: "In these two senses, the word is usually unnecessary."

- certainly:

      L1615: "Used indiscriminately by some writers, much as others use _very_, to intensify any and every statement."

- character, nature:

      L1619: "Often simply redundant, used from a mere habit of wordiness."

- etc.:

      L1688: "At the end of a list introduced by _such as_, _for example_, or any similar expression, _etc._ is incorrect."

- fact (no pattern):

      L1691: "Use this word only of matters of a kind capable of direct verification, not of matters of judgment."

- factor, feature:

      L1700: "A hackneyed word; the expressions of which it forms part can usually be replaced by something more direct and idiomatic."

- interesting:

      L1761: "Instead of announcing that what you are about to tell is interesting, make it so."

- literally:

      L1817: "Often incorrectly used in support of exaggeration or violent metaphor."

- one of the most:

      L1869: "Avoid beginning essays or paragraphs with this formula,"

- very:

      L2044: "Use this word sparingly. Where emphasis is necessary, use words strong in themselves."

## Not used

- Strunk's bans on the split infinitive, "different than", "data" as a
  singular and "however" at the start of a sentence, and his rule for
  "shall". Usage has changed; apply one only if the user's style asks.

- His generic "he" (L2041). Use "they", or recast.

- His formats for dates and numerals. Follow the user's style.

- Chapters VI (spelling) and VII (exercises).
