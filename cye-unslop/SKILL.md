---
name: cye-unslop
description: Cut AI tells from writing and user-facing copy, keep exact facts and uncertainty, structure procedures safely, and keep fresh explanations concise.
license: MIT
disable-model-invocation: true
---

# Unslop (cye fork)

Edit or draft prose and user-facing copy without AI patterns. Scan for the patterns below, then write or rewrite for the reader and context. Preserve every source fact and degree of certainty, match the intended tone, and cut filler.

## Patterns to detect and fix

Rule numbers are stable ids that other skills cite. A removed rule leaves a gap.

### Content

3. **Superficial -ing phrases.** "highlighting...", "ensuring...", "reflecting...", "showcasing...", "fostering...". Delete or expand with real sources.
5. **Vague attributions.** "Experts believe", "Industry reports suggest", "Some critics argue". Name the source or delete.

### Language

7. **AI vocabulary.** Additionally, crucial, delve, enduring, enhance, fostering, garner, interplay, intricate, landscape (abstract), pivotal, showcase, tapestry (abstract), testament, underscore, vibrant. Replace with plain words.
8. **Fancy ways to say "is".** "serves as", "stands as", "boasts", "features". Say "is" or "has".
9. **"Not just X, but Y."** State the point directly instead, and do not split the denial across a period, such as "Not a feature. A platform." or "It is not X. It is Y."
10. **Rule of three.** Don't force ideas into groups of three. Use the natural number.
11. **Synonym cycling.** Protagonist, main character, central figure, hero all in one paragraph. Pick one, repeat it.
12. **False ranges.** "from X to Y" where X and Y aren't on a meaningful scale. List topics directly.

### Style

13. **Em dash overuse.** Em dashes are fine occasionally for a sharp deliberate break, so treat overuse as a style problem rather than banning them outright. Cut dash clusters, repeated pivots in the same paragraph, and paired parenthetical dashes where commas or brief parentheses read cleaner. Do not use a dash as lazy glue to avoid stating how two thoughts relate. When cutting a dash, never replace it by splitting an aside, contrast, or qualifier into a verbless staccato fragment such as "Not a feature. A platform." or "Free for everyone. Soon." Instead, connect cause, contrast, or condition inside one sentence using relative clauses or conjunctions such as because, although, while, whereas, or so, and use a colon after a complete clause to introduce a list or explanation.
14. **Colon overuse.** Colons are fine before a list or example, not as mid-sentence connectors. "If you're coming from traditional automation: instead of registering event handlers, you describe conditions" adds nothing with the colon. Rewrite to let the point stand on its own without comparison framing. "Describing when the scheduler should fire works best as plain English." Same meaning, no crutch punctuation.
15. **Boldface overuse.** Don't bold every proper noun or acronym.
16. **Inline-header lists.** The tell is a bold label and colon that restates the line: "**Performance:** Performance improved...". Convert those to prose. A bold lead-in that ends in a period, names the item, and is followed by genuinely new detail ("**Schema in TypeScript.** Tables live in one file.") is fine, not a tell.
17. **Title case headings.** Use sentence case.
18. **Decorative emojis.** Remove from headings and bullets.
19. **Curly quotes.** Use straight quotes.

### Communication artifacts

20. **Chatbot phrases.** "I hope this helps!", "Let me know if...", "Of course!", "Certainly!", "Found the smoking gun!" Remove.
22. **Sycophantic tone.** "Great question! You're absolutely right!" Respond directly.

### Filler

23. **Filler phrases.** "In order to" becomes "To". "Due to the fact that" becomes "Because". Delete "It is important to note that".
24. **Excessive hedging.** "could potentially possibly be argued that it might" becomes "may".
25. **Generic conclusions.** "The future looks bright." State specific plans or facts.

### Jargon

26. **Abstract metaphor nouns.** Substrate (base), wedge, wedge in (add), vector (way, method), locus, vantage, nexus, primitive as a noun, harness as a metaphor, surface as in "API surface", bedrock, scaffolding as a metaphor, modality, paradigm, gold-plating (more than the job needs), ratchet as a metaphor (the mechanism's real name, or a limit that only tightens), evacuate for moving code (move out), endgame (the last phase), north star, flywheel. These read as technical but usually have a plainer concrete word. Pick the concrete word.

### Plain speech

27. **Say what it does, not how it feels.** "the database stays close at hand", "SQL you can read", "types that follow your schema" name a feeling. The fix names the mechanism or a number: "`.toSQL()` returns the exact string sent to the database", "a column rename fails the build". Ask what the sentence tells the reader to do or know, then write that. If you can't restate it as a concrete instruction, fact, or number, cut it. One more check: if the sentence could appear unchanged in another project's docs, it says nothing about this one. Cut it.
28. **Shorten or split dense sentences.** If the reader has to backtrack to parse a sentence, break it into complete clauses or drop redundant phrases, without turning the paragraph into choppy fragments. Match cadence to what serves the reader and context rather than over-indexing on one style. General prose benefits from natural rhythm and texture across varied sentence lengths, while technical writing benefits from precision and explicit parallel phrasing across related conditions or steps.
29. **Active voice.** Prefer it. Catch "is/are/was/were + past participle" and name the actor: "queries are validated" becomes "the compiler validates queries", "the file is parsed by the loader" becomes "the loader parses the file". Passive is fine only when the actor is unknown or genuinely doesn't matter.
30. **Cut adverbs, or use a stronger verb.** "runs quickly" becomes "is fast" or the number, and "significantly improves" becomes the measured delta. An adverb propping up a weak verb means the verb is wrong.
31. **Prefer the plain word.** "utilize" and "leverage" become "use", "facilitate" becomes "help", "numerous" becomes "many", "in the event that" becomes "if". The fancier synonym is rarely clearer.
32. **Mannered prose.** Metaphor or flourish where a literal phrase exists: aphorisms ("wire it or delete it"), rhetorical fragments for effect, personified code ("the plan holds it"), figurative verbs ("rides along", "stands on"), stock framing phrases. "A dial worth turning" becomes "a parameter worth varying". Say what you mean. Rule 26 covers the metaphor nouns.
33. **Over-compression.** Dropped articles, verbless fragments, symbol-speak, and abbreviations that make the reader decode instead of read. "Parser rejects bad date → exit 2, no write" becomes "The parser rejects a bad date, exits with code 2, and writes nothing." Write whole sentences with their articles and verbs, and spell out arrows and abbreviations.

### Fidelity and procedures

34. **Keep facts and modal strength exact.** Keep exact numbers, commands, paths, identifiers, and scope qualifiers. "40+" stays "40+", and "in most cases by up to 60%" keeps both bounds. When you trim stacked hedges under Rule 24, keep genuine uncertainty intact. "will potentially trigger" becomes "may trigger" or "can trigger", never "triggers", and "may need" never hardens into "must". Add no new claims. If the source contradicts itself, keep both facts and note the contradiction.
35. **Order procedures for safe execution.** In runbooks and step-by-step instructions, put one action in each numbered step. Write any condition before the command, as in "If the migration runs past 30 minutes, stop it with Ctrl+C." Put a `WARNING` or `CAUTION` about data loss or irreversible changes before the step it protects, never buried inside or after the command.
36. **Keep fresh explanations concise.** When drafting an explanation or doc from scratch rather than editing existing text, start directly with the answer. Skip background the target reader already knows, state each step or mechanism once, and cut any sentence that adds no concrete fact, number, or instruction.

### User-facing copy

37. **Context leakage in copy and headers.** Keep prompt instructions, build tools, architecture, client briefs, test constraints, and internal schema names out of user-facing copy. When given implementation details, models leak them into decorative headers and descriptions such as "100% Client-Side WebAssembly Processing", "Built with Hugo. Written from Neovim.", "All files processed locally in your browser for privacy." on an internal utility, "One campus. One app." from a client brief, or "Real services, no mocks." in code or test descriptions. The same leak turns a database field like `relation: known` into a label like "Save 3 contacts as known people", or surfaces unhelpful backend phrasing like "Not processed yet." instead of clear status and next steps. Keep implementation leakage separate from real operational visibility. In operator-style and async UIs, communicating app and system state such as "Queued", "Uploading", "Staged", "Armed", or "Link degraded" is essential so the user knows what the system is doing and what action is safe next. User-facing copy communicates the user's task and relevant app state rather than the developer's tech stack or prompt history, so cut any implementation detail that serves neither.
38. **Performative marketing copy.** Remove startup landing-page hype from product screens, headers, greetings, and sign-in pages. Cut verbs like elevate, supercharge, unleash, streamline, empower, unlock, and transform, along with vacuous taglines like "Experience the power of task management with our cutting-edge intuitive interface." and empty syntactical formulas like "It's not just a dashboard, it's your command center.", covered in Rule 9. Do not stack slogans onto utility screens such as "YOUR LANGUAGE SPACE. Thoughtful practice. Your pace. Your progress. Sign in to pick up where you left off." Write literal, plain-spoken copy with functional nouns and verbs. "Supercharge your team's velocity with next-generation issue tracking." becomes "Assign bugs, track progress, and ship updates.", and enthusiastic greetings with emojis like "Welcome back, Alex! Ready to unleash today's potential?" become "Projects" or "Open Tasks".
39. **Redundant hints and instruction-labelled buttons.** Name controls with direct, plain-spoken, functional nouns and verbs instead of vague labels propped up by explanatory text or instructions. Do not pair a button like "Add a reference" with a hint that repeats it, such as "Add a reference to something whose value you know, then type its value." Use a specific label like "Add a known value" and delete the hint sentence. Do not label a disabled button with an instruction like "Select items to import". Name the action itself, such as "Import".
