# Urgency rules: what was checked, and what a clinical review must decide

> For the doctor who reviews the urgency rules, and for the owner. Written on 2026-12-16 (E2E1g1, decision E172).
> The rules themselves, with their exact texts, numbers and published basis, are in
> [urgency_rules_final.md](urgency_rules_final.md) and [urgency_rules_draft.md](urgency_rules_draft.md).

## Where the rules stand

- 20 rules: 12 emergency (an ambulance or an emergency department now) and 8 urgent (care the same day).
- Written by the engineering assistant from NHS pages on the owner's instruction (E39). Approved by the owner on
  2026-11-23 **without a doctor's review** (E78). Published as release `urgency-draft.r1` (E80).
- They are not a validated triage protocol. The owner has set a clinical review of these rules as a requirement before
  the product is used by patients (E172).

## What was shown (measured on the rules as served)

1. **The check comes first and stands on its own.** It runs on every new message and every changed answer, before any
   question, possible explanation, explanation or ordering. It reads what was said before the person confirms it. In the
   tests, every part that comes after it was replaced by a part that fails if it is called. Each of the 20 rules still
   gave its urgent message. Those parts are: finding possible conditions, citing them, writing explanations, and the
   classifier's ordering. So the urgent message does not depend on whether a matching condition exists, has a
   description, is known to the classifier, where it ranks, or how many conditions match.
2. **It does not rest on the language model alone** (E149). A word matcher that uses no model reads every message too.
   With a model that finds nothing in a message, each of the 20 rules still fired from the words that name its signs.
3. **A gap was found and closed (BUG-058).** The word matcher read only a sign's stored name and its aliases ("melena",
   "coughing blood"). It did not read the everyday words the app shows ("black, sticky, tar-like stools", "coughing up
   blood"): 26 of the 85 signs the rules name were recognised in those words. Said in everyday words, "chest pain with
   a feeling of pressure" gave only the urgent chest-pain message, not the emergency one. The matcher now also reads the
   everyday words of every sign a rule names.

## What the check does not cover

- **Free-text answers.** The text of an answer to a question ("where is the pain?", a free-text question) is read only
  for what the question asks. A warning sign written there does not reach the check. A sign written as a message does.
- **Other ways of saying a sign.** Beyond a sign's stored name, its aliases and its everyday words, recognising a sign
  rests on the language model.
- **How bad, how long, how fast.** A rule fires on whether named signs are there. No rule uses a number, a duration or a
  severity (none was invented).
- **Who is assessed.** No served rule limits age or excludes pregnancy. Which people the product serves (the proposal is
  adults, with children and pregnancy-specific diagnosis out of scope) is still an open decision. Two rules name
  bleeding in pregnancy.
- **Numbers.** 112 (emergencies) and 14416 (Tele MANAS) were confirmed by the owner. The ambulance number 108 is not
  used: no official page stating it could be read, and it differs between states.

## What the review must decide

For each of the 20 rules:

1. Are these the right signs for this level? Should any sign move between emergency and urgent?
2. Is the text the person reads right and safe for India, including the numbers?
3. Are the words people use for the sign covered: the stored names, aliases and everyday words the rule's signs carry?

For the rule set as a whole:

4. Which warning signs that need emergency or same-day care are missing? The rules cover chest pain, breathing,
   stroke signs, seizures, loss of consciousness, heavy bleeding, vomiting or coughing blood, severe allergic reaction,
   thoughts of suicide, meningitis signs, bleeding in pregnancy, black or bloody stools and confusion.
5. Should a sign written in a free-text answer also be checked?
6. What should happen when a person says a sign is "maybe" there? Today only a sign said to be there counts.

A rule changed by the review is a new rule file. It needs a new approval and a new release (E78, E79).
