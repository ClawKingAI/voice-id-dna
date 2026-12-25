# How a writer develops an idea

Two pieces can use the same words per sentence and still take different paths. A social post might open with a question and turn to a personal example. A decision memo might lead with an action and close by naming the next step. The signature looks for these patterns separately within each writing context.

## A worked example

In the invented [studio collection](../examples/studio.jsonl), four of eight social samples open with a question. Six of eight executive samples open with an action cue. Those are observations about this example collection. They carry no rule about how all creators or executives should write.

The private report includes entries such as this one.

> Opening · a question · 4 of 8 · s00001 §1, s00003 §1, s00005 §1

The identifier points to a document in the source index. The section sign gives the sentence number in the cleaned input, starting at one. A range identifies a sequence. Up to three examples appear for each observation. The count includes every supporting document, even if only three anchors appear.

## How evidence is counted

The analyzer receives one register of deduplicated training documents. It rejects duplicate identifiers, mixed registers and rows explicitly marked as held out. A document gives one vote per pattern, however many times the writer uses it. The first occurrence supplies the anchor. A reported pattern needs support from at least two documents.

Each sentence gets the first applicable cue in this order.

| Cue | Signal |
| --- | --- |
| Question | A question mark in the ending punctuation |
| Contrast | A lead word such as “but” or “however” |
| Explanation | A lead such as “because” or “this means” |
| Example | An opening such as “for example” |
| Condition | An opening such as “if” or “unless” |
| First-person recollection | A first-person pronoun near selected narrative words or a time cue |
| Action | A common directive verb at the start, optionally preceded by “please” |
| Future action | “Will” near the start or selected contracted forms |
| Reader address | A second-person opening |
| Unclassified statement | No earlier cue matched |

Opening and closing counts use the first and last sentences. A one-sentence post can contribute to both. Sequences use adjacent pairs and triples, including across paragraph breaks. A run consisting entirely of unclassified statements contributes no sequence. See [measurement boundaries](metrics.md) for sentence handling.

The language rules are simple English proxies. A question could be rhetorical, a future tense could be a prediction, and a first-person opening could describe someone else's words in a quotation. Review the actual examples. A measured tendency gives no permission to invent a story, claim or commitment.

## Private wording and portable advice

The private evidence includes recurring sequences of two to four normalized words found within sentences. A phrase cannot cross a word containing digits, unsupported characters or more than 32 characters. Phrases made solely of common filler words are omitted. A shorter phrase inside a longer one with identical document support is suppressed. Each evidence category keeps up to twelve patterns, sorted by support, length and then alphabetically.

Lines with common email, handle, hashtag, web address and phone number cues are skipped for phrase collection. The private result records how many lines were screened. Structural counts still use those lines. Screening can miss sensitive details and common names, and can exclude harmless text. Keep the evidence private. Treat phrases as source material only.

A first pass keeps up to 40,000 phrase candidates. If this limit is reached, the analyzer reduces counts and removes low-frequency candidates, then rescans the surviving set for exact document support and anchors. The private field `phrase_candidates_pruned` indicates when rare phrases may be absent.

The portable guide uses fixed editorial language and counts. It leaves out source phrases, identifiers, anchors and arbitrary source instructions. It offers at most four suggestions, requiring at least three documents and support from at least two and at least one quarter of the collection. The profile builder also withholds suggestions for sparse registers. A writing brief and an author's explicit preferences take precedence over these suggestions.
