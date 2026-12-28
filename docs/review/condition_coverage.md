# How each condition is covered: the coverage audit

> For the owner and for the doctor who reviews the product. Measured on 2026-12-17 (E2E1g2, decision E173) on the current
> releases: rules `urgency-draft.r1`, mapping `mapping-lexical-0.r2`, knowledge `knowledge-import-0.r1`, and the
> ordering classifier, run `2f49a2a9e1d75fad` (E171).
> One row per condition is in `data/derived/coverage_audit/conditions.csv`, outside Git, because it holds the sources'
> text. Write it again with `uv run python -m feeltriva_api.coverage_audit`. It reads only, and sends nothing.

## What each row says

For each of the 917 conditions of the mapping release, the row gives:

- **Identity:** the condition, its ID, its name in each source, other names, and merged names.
- **Possible explanation:** yes or no, and if no, why not.
- **Symptoms:** its linked symptoms with their sources, and how many of them a "no" counts against (E160).
- **Description:** the description shown, the date it was reviewed and where it comes from.
- **Classifier:** whether the ordering classifier knows it.
- **Urgency:** which urgency rules its symptoms can satisfy, and which rules share only some of its symptoms.
- **Ranking:** what happens when a person confirms every symptom linked to it:
  - the urgent message shown, if any;
  - how many possible explanations match;
  - its place in the order, with urgency set aside;
  - its place after the classifier.

## The counts

| | Conditions |
|---|---|
| Conditions of the mapping release | 917 |
| Possible explanations | **750** |
| Not possible explanations | 167 |
| of them: a reviewed description, but fewer than 3 linked symptoms | 87 |
| of them: no reviewed description | 80 |
| Links between a possible explanation and a symptom | 10,804 (every one has at least 3) |
| Conditions the classifier knows (49 labels) | 49 |
| of them possible explanations | **23** |
| Possible explanations ordered without the classifier | **727** |

The plan said 701 conditions are not known to the classifier: 750 − 49. That was wrong. Only 23 of the classifier's 49
conditions are possible explanations, so **727** are not known to it. The plan is corrected.

**The 26 conditions the classifier knows that are not possible explanations.** None of them has a reviewed description:

- acute COPD exacerbation / infection, acute dystonic reactions, acute laryngitis, acute pulmonary edema
- allergic sinusitis, anaphylaxis, Boerhaave, bronchiectasis, bronchiolitis
- bronchospasm / acute asthma exacerbation, Chagas, cluster headache, epiglottitis, HIV (initial infection)
- larygospasm (spelled so in the source), localized edema, pancreatic neoplasm, possible NSTEMI / STEMI
- pulmonary neoplasm, scombroid food poisoning, spontaneous pneumothorax, spontaneous rib fracture
- stable angina, unstable angina, URTI, viral pharyngitis

The owner approved fetching descriptions from public authoritative sources, life-threatening conditions first (E172 (4)).
A description alone may not be enough: a condition also needs at least 3 linked symptoms. The audit does not count the
links of a condition that has no description.

## How the 727 are found and ranked

The classifier does not find possible explanations, and it does not decide whether a condition is shown.

1. **Found.** A condition becomes a possible explanation when at least 3 of the person's confirmed details are symptoms
   linked to it by the reviewed links (E153). This works the same for all 750 conditions.
2. **Ordered** by the rules of E153 and E162, in this order:
   - more of the person's details;
   - more of those details linked by a source other than archives 11 and 14;
   - fewer details the person said are not there;
   - more sources behind the matching details;
   - then the name.
3. **Narrowed.** Follow-up questions narrow the list (E154). At most 3 conditions are shown.
4. **The classifier**, for the 23 it knows, only reorders them among the places they already hold, and only within a group
   that matches the same number of details (E171). The other 727 keep their places. With all of a condition's symptoms
   confirmed, the classifier changed the place of none of the 750.
5. **Urgency comes first** and depends on none of this (E2E1g1, `urgency_clinical_review.md`).

**With all of its symptoms confirmed** (urgency set aside):

| Place | Conditions |
|---|---|
| First | 711 |
| Second or third | 23 |
| Below third | 16 |

The 16 below third each have other conditions that are linked to all of the same symptoms and more. Mostly these are
conditions that archives 11 and 14 link to almost every symptom (measured in E154). For example, the 28 symptoms of
COVID-19 are all linked to 22 other conditions as well. Confirming every symptom is the best case: a person usually says
fewer. This test shows how the ranking is built. It does not measure accuracy: no case of a real person was used.

## Urgency coverage

| What a condition's linked symptoms can do | Conditions |
|---|---|
| Satisfy a whole urgency rule | 277 |
| Share signs with a rule, but satisfy none | 165 |
| Share no sign with any rule | 308 |

The check reads the signs a person says, not the condition. "No sign in common" does not mean a person with that
condition would be missed, and "satisfies a rule" does not mean every person with it is caught. Whether the 308 include
conditions that need warning signs of their own is a question for the doctor's review (E172 (1)).

## Why only archive 15 trains the classifier, and whether the others could

The classifier was chosen to bring a person's answers to questions with several answers (where the pain is, how strong
it is) into the order (E171). **Archive 15 is the only source with such answers** (302 answer columns). Every other
source has yes/no items only. Its cases are simulated (E55), so a result on them is not a result on people.

| Archive | Possible explanations named in it | What was measured | Could it be used |
|---|---|---|---|
| 11 | 33 | Test, first choice right: 63.60 % (always the most common label: 21.57 %). How its labels were assigned is not known, and they do not match the same names in archives 12 and 16 (M4.2). Trained apart (E154) | Not before the origin of its labels is known |
| 12 | 660 | Real data, by the owner's statement. Test, first choice right: 87.13 %; right among the first three: 96.29 % (710 labels). A version that reads unsaid details as unknown: 85.62 % on validation | The one that could widen coverage most. Needs the owner's decision (models on these archives are not promoted, E142), its labels each resolving to one condition, and a before-and-after measurement (E172 (6)). Its test partition was read once (E141), so a new model has no test result |
| 13 | 69 | Texts only, no cases | No: there is nothing to train on |
| 14 | 24 | Test, first choice right: 3.61 %, no better than always the most common label (3.21 %). It links each of its 30 conditions to all 28 of its symptoms (E154) | No |
| 16 | 744 | Test: 84.90 % / 95.58 %. The same cases as archive 12 under the same names (451 of 452 names match), so it is not independent of it (E134) | As archive 12, but not both as if they were independent |

No model trained on these archives has a safety measure: the data have no urgency labels (E142). More coverage is not
more accuracy until it is measured (E172 (6)).

## Limits

- A condition without a description is not counted for its links.
- The ranking test confirms every linked symptom. It does not try smaller sets (any 3 symptoms, for example).
- Urgency overlap is about rules and linked symptoms only. It is not a measure of missed emergencies, which needs cases
  a clinician has reviewed.

## What a person reads of each condition (milestone 5, 2026-12-28)

Written from `uv run python -m feeltriva_api.coverage_audit` on the current releases; the columns "Name shown", "Description
source shown", "Description citation", "Missing information" and "Remaining review" were added to the rows (outside Git). The
stored names and sources are unchanged; what is shown comes from `feeltriva_api/condition_names.py`.

| Of the 917 conditions | Count |
|---|---|
| Possible explanations (shown to a person) | 750 |
| with a reviewed description | 750 |
| with a description approved with its whole list at once (E102), not yet reviewed one by one | 750 |
| with a source the person can open | 750 |
| citing a specific page | 749 |
| citing a disambiguation page instead ("dvt": "DVT (disambiguation)") | 1 |
| whose source is shown as a file name | 0 (before: 750, BUG-079) |
| whose name is shown with more than a capital first letter | 22 |
| of them from the casing file, to be confirmed (GERD, HOCM, HPV, PACS) | 4 |
| Not shown: no reviewed description (a sourced description to be prepared and reviewed) | 80 |
| Not shown: fewer than 3 linked symptoms (links to be reviewed) | 87 |

The names changed beyond the first letter, each by the title of the page it cites or by the casing file: ADHD, ARDS, BPH,
BPPV, COVID-19, De Quervain disease, DVT, GERD, Hepatitis A, B, C, D and E, HIV/AIDS, HOCM, HPV, OSA, PACS, PVCs, Vitamin B12
deficiency, Vitamin D deficiency, Von Willebrand disease. Every other name is shown with a capital first letter only. "PACS"
cites "Long COVID", so it stands for post-acute COVID syndrome, not premature atrial contractions; nothing was expanded.

Every source of a description is shown as the page it cites ("Wikipedia: Irritable bowel syndrome"); the text is the source
data set's copy of that page, which names it as its source, and the page may have changed since. A source without a page of
Wikipedia is shown by its own name, or by the address of its page, never by a file name.

## How specific each description's source is (the owner's audit of 2026-12-28, second)

750 linked descriptions are not 750 condition-specific sources. Sorted by words only (a page's title against the condition's
names), so every row but the first is to be reviewed, and none is clinically reviewed:

| Of the 750 shown conditions | Count |
|---|---|
| with a source the person can open (URL availability) | 750 |
| citing a page no other condition cites, whose title is one of its names (condition-specific by words) | 397 |
| citing a page no other condition cites, under another title (a broader page, e.g. "Chronic constipation": "Constipation") | 253 |
| citing a page shared with other conditions (40 pages) | 99 |
| of them showing exactly the same description as another condition | 88 (35 texts) |
| citing a disambiguation page ("dvt": "DVT (disambiguation)", flagged; a specific page to be cited) | 1 |
| Distinct pages cited | 691 |
| Missing: no reviewed description (not shown) | 80 |
| Clinically reviewed descriptions | 0 (all approved with their whole list at once, E102) |

The pages shared by more than one condition:

| Page cited | Conditions citing it |
|---|---|
| Wound | 12: Open wound of the abdomen, Open wound of the arm, Open wound of the back, Open wound of the ear, Open wound of the eye, Open wound of the finger, Open wound of the foot, Open wound of the hand, Open wound of the lip, Open wound of the mouth, Open wound of the neck, Open wound of the nose |
| Joint dislocation | 4: Dislocation of the ankle, Dislocation of the finger, Dislocation of the foot, Dislocation of the wrist |
| Atherosclerosis | 3: Atherosclerosis, Central atherosclerosis, Coronary atherosclerosis |
| Conjunctivitis | 3: Conjunctivitis, Conjunctivitis due to bacteria, Conjunctivitis due to virus |
| Glaucoma | 3: Acute glaucoma, Chronic glaucoma, Glaucoma |
| Miscarriage | 3: Missed abortion, Spontaneous abortion, Threatened pregnancy |
| Otitis media | 3: Acute otitis media, Chronic otitis media, Otitis media |
| Peripheral neuropathy | 3: Mononeuritis, Neuropathy due to drugs, Peripheral nerve disorder |
| Sinusitis | 3: Acute sinusitis, Chronic rhinosinusitis, Sinusitis |
| Anemia | 2: Anemia, Anemia due to malignancy |
| Anovulation | 2: Idiopathic absence of menstruation, Idiopathic infrequent menstruation |
| Aphthous stomatitis | 2: Aphthous ulcer, Oral mucosal lesion |
| Benign paroxysmal positional vertigo | 2: BPPV, Vertigo paroxysmal positional vertigo |
| Brain tumor | 2: Brain cancer, Brain tumor |
| Carbon monoxide poisoning | 2: Carbon monoxide poisoning, Poisoning due to gas |
| Cervical cancer | 2: Cervical cancer, Cervical disorder |
| Chalazion | 2: Chalazion, Cyst of the eyelid |
| Chronic kidney disease | 2: Anemia due to chronic kidney disease, Chronic kidney disease |
| Chronic pain | 2: Chronic knee pain, Chronic pain disorder |
| Colorectal cancer | 2: Colorectal cancer, Intestinal cancer |
| Coronary artery disease | 2: Coronary artery disease, Ischemic heart disease |
| Dermatophytosis | 2: Fungal infection of the hair, Fungal infection of the skin |
| Facial trauma | 2: Fracture of the facial bones, Injury to the face |
| Foreign body | 2: Foreign body in the ear, Foreign body in the eye |
| Gastroenteritis | 2: Infectious gastroenteritis, Noninfectious gastroenteritis |
| Heavy menstrual bleeding | 2: Idiopathic excessive menstruation, Idiopathic irregular menstrual cycle |
| Human leg | 2: Fracture of the leg, Injury to the leg |
| Hypertension | 2: High blood pressure, Hypertension |
| Ménière's disease | 2: Ear disorder, Meniere disease |
| Mallet finger | 2: Finger disorder, Injury to the finger |
| Nasal septum deviation | 2: Deviated nasal septum, Nose disorder |
| Osteoarthritis | 2: Arthritis of the hip, Osteoarthritis |
| Periodontal disease | 2: Gum disease, Pyorrhea |
| Peritonsillar abscess | 2: Abscess of the pharynx, Peritonsillar abscess |
| Sickle cell disease | 2: Sickle cell anemia, Sickle cell crisis |
| Skin condition | 2: Skin condition, Skin disorder |
| Spondylosis | 2: Cervical spondylosis, Spondylosis |
| Temporomandibular joint dysfunction | 2: Jaw disorder, Temporomandibular joint disorder |
| Urinary tract infection | 2: Cystitis, Urinary tract infection |
| Uveitis | 2: Iridocyclitis, Uveitis |
