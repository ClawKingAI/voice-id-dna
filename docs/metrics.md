# Reading the measurements

A sentence can look typical for a weekly update and out of place in a memoir. Compare drafts with samples written for the same audience, purpose and format. Use a suggested edit only when it improves the piece and preserves the meaning.

## Worked example

> Are you ready? We are.
>
> We can start today.

The three sentences contain three, two and four words. Mean sentence length is three words. One of the two adjacent sentence pairs moves from a question to a statement. The other starts both sentences with “we.” Each pattern therefore occurs in 50% of pairs. Both numbers could change dramatically with just one more sentence.

## How documents are divided

- Words include numbers and retain internal apostrophes and hyphens. The tokenizer normalizes Unicode composition and curly apostrophes, then folds case. The capitalization measure uses the original letter case.
- Sentences end at a hard line break or a run of periods, question marks, exclamation marks or an ellipsis followed by whitespace, a pictograph or the end of a line. Closing quotes and brackets can follow the punctuation. A few common abbreviations and initials receive special handling.
- Blank lines separate paragraphs. A wrapped line can change sentence length without creating a new paragraph. Remove accidental hard wraps from book scans and exported PDFs.
- Measurement drops common list prefixes before counting words. The standalone tokenizer keeps numbers, including list numbers. Lines with only symbols count toward layout, and only sentences containing words enter sentence statistics.

## The 33 signals

The first three measures use words. The others use percentages from 0 to 100. A missing denominator gives zero, so a piece with one sentence supplies no usable evidence about transitions.

| Group | Measure | Calculation |
| --- | --- | --- |
| Rhythm | `sentence_words` | Mean words per sentence |
| Rhythm | `sentence_spread` | Population standard deviation of sentence lengths |
| Rhythm | `paragraph_words` | Mean words per paragraph |
| Rhythm | `short_sentences`, `long_sentences` | Sentences with at most 6 words or at least 25 words, respectively |
| Layout | `tiny_lines`, `fragment_proxy` | Nonblank lines with 1–3 words, or 1–6 words and no sentence punctuation, respectively |
| Layout | `single_sentence_paragraphs` | Paragraphs with one sentence |
| Layout | `emoji_lines`, `list_lines` | Nonblank lines with a pictograph or a leading list marker, respectively |
| Layout | `uppercase_words` | Tokens longer than one character with all cased letters uppercase |
| Structure | `opening_question`, `closing_question` | 100 if the first or last sentence ends with a question mark, respectively, otherwise 0 |
| Structure | `questions` | Sentences whose ending punctuation includes a question mark |
| Structure | `question_then_statement` | Adjacent pairs where a question precedes a non-question |
| Structure | `repeated_openings` | Adjacent pairs starting with the same word after case folding |
| Structure | `connective_openings` | Sentences starting with a common English connector |
| Stance | `first_person`, `first_plural`, `second_person`, `third_person` | Words matching each pronoun or possessive list. First person singular and plural are separate |
| Stance | `modals` | Words matching common modal verbs, including contracted negatives |
| Diction | `contractions` | Words with common contracted endings, with a limited list for apostrophe-s |
| Diction | `articles`, `conjunctions`, `prepositions` | Words matching short English function-word lists |
| Diction | `long_words` | Tokens with at least 8 letters |
| Diction | `lexical_variety` | Mean percentage of distinct words across overlapping 20-word windows. For shorter pieces, one window spans the available words |
| Punctuation | `exclamations` | Sentences ending with an exclamation mark, including combined punctuation |
| Punctuation | `comma_sentences`, `dash_sentences` | Sentences containing a comma or a dash, respectively. A spaced hyphen also counts as a dash |
| Punctuation | `ellipsis_sentences`, `parenthetical_sentences` | Sentences containing an ellipsis, or both an opening and closing parenthesis, respectively |

## What to check before editing

A question followed by a statement may be a change of subject. A three-word line can be a complete sentence. Acronyms can look like emphasis. English word lists can confuse different senses of a word, and symbol ranges include some ordinary symbols. Transcription software may supply the punctuation itself. Check the underlying writing before adopting a pattern.

The [measurement catalog](../voiceid/metrics.py) pairs each signal with its unit, an editorial tolerance, a category and two suggestions. Tolerances keep small changes from dominating comparisons. They are hand-picked starting points without statistical calibration. Several signals overlap, especially in very short posts. None establishes identity, intent, authorship or quality.
