# Source review of 2026-12-29: what was done (E208)

The owner sent an AI-assisted editorial review of the 307 MedlinePlus proposals and the 352 shared or broader description
sources (review file SHA-256 `959c146e5c40c18b4056780dde35383ee81f397df9ba3193d425eb2bea09e12e`, kept outside Git). It is not a clinical approval and nothing
here approves a description. This page holds names, codes and counts only; the sources' text stays outside Git.

## Withheld from people: 93 descriptions

Each condition keeps its place, its links and its questions; its card says "No reliable description of this condition is
available yet." and nothing of the withheld page is cited or given to the model. Measured on the 483 frozen cases, on the
current path and the product path with the classifier: no urgent or emergency outcome lost or changed, no change in the three
conditions shown or their order, the same 2,624 questions and 1,043 details. Before this change, 44 of the 194 results that
showed conditions showed at least one of these descriptions (54 places).

Taking these conditions off the shortlists instead (E153 (3) read literally) was measured and **failed**: one emergency was
lost ("I have dizziness": the follow-up "do you have trouble speaking?" was asked only because a withheld condition led) and
the three conditions shown changed in 60 cases.

### By the owner's review (87)

| Code | Condition | Review | Why |
|---|---|---|---|
| W002 | abscess of nose | Too narrow | The source restricts the abscess to the nasal septum. The label gives only the nose. |
| W004 | abscess of the pharynx | Too narrow | The archive query narrowed the pharyngeal location to peritonsillar. A separate catalogue row already names that site. |
| W007 | acute bronchospasm | Remove | A medication class replaces a description of an acute respiratory event. Remove from both the card and generation evidence. |
| W020 | aortic valve disease | Too narrow | The page covers stenosis alone. The valve disease label leaves the type open. |
| W023 | arthritis of the hip | Too narrow | The archive adds osteoarthritis to a hip arthritis label without specifying the type in the original name. |
| W027 | atrophic skin condition | Too narrow | The article adds a steroid cause that the label does not specify. |
| W028 | atrophy of the corpus cavernosum | Remove | Embryonic development does not establish acquired tissue atrophy. |
| W029 | autonomic nervous system disorder | Remove | The excerpt defines normal autonomic anatomy. It does not explain a disorder. |
| W037 | bone disorder | Too narrow | A single named disease cannot stand for every bone disorder. |
| W047 | cellulitis or abscess of mouth | Too narrow | The abscess page omits cellulitis and the oral location. Both parts of the label need coverage. |
| W049 | central retinal artery or vein occlusion | Remove | The article describes a different syndrome. Neither branch of the proposed arterial or venous occlusion is established. |
| W051 | cervical disorder | Too narrow | An unspecified cervical disorder becomes cancer in the description. Remove that implication and resolve the anatomy. |
| W069 | congenital malformation syndrome | Too narrow | The article selects a specific malformation syndrome without evidence in the label. |
| W074 | cornea infection | Remove | Anatomy of the cornea does not describe an infection. |
| W075 | corneal disorder | Too narrow | Opacity is only one corneal disorder. The opening implies a specific manifestation. |
| W080 | cyst of the eyelid | Remove | The cited opening explicitly says the named lesion is not a cyst. Do not infer a diagnosis from eyelid location. |
| W085 | depression | Too narrow | The search narrowed depression to major depressive disorder. Confirm the intended concept before using diagnostic criteria. |
| W086 | dermatitis due to sun exposure | Too narrow | The article assumes sunburn. The broader dermatitis label does not identify that mechanism. |
| W089 | diaper rash | Too narrow | The page specifies an irritant mechanism. Confirm this before applying it to a general rash. |
| W091 | dislocation of the elbow | Remove | Normal elbow anatomy does not explain a dislocation. |
| W097 | dislocation of the vertebra | Too narrow | The selected source concerns an extreme, specific craniocervical injury. The label gives no such site. |
| W104 | ear disorder | Too narrow | A broad ear disorder has become Ménière’s disease in the opening. Do not imply that diagnosis. |
| W105 | ear drum damage | Remove | This is a biography of Dolly Sinatra. The opening has no description of eardrum damage. |
| W106 | ear wax impaction | Remove | This opening describes the normal substance rather than impaction. Require a passage defining blockage. |
| W112 | female genitalia infection | Remove | The reproductive anatomy page does not describe an infection. |
| W116 | finger disorder | Too narrow | Mallet finger is one injury. Even the archive query changed disorder to injury. |
| W121 | foreign body in the gastrointestinal tract | Too narrow | The source restricts the location to the rectum. It cannot cover the entire gastrointestinal tract. |
| W122 | foreign body in the throat | Remove | An airway aspiration article changes the location and event. Obtain a source explicitly covering a throat foreign body. |
| W125 | fracture of the arm | Remove | The arm anatomy article contains no appropriate fracture definition in its opening. |
| W128 | fracture of the foot | Remove | Foot anatomy does not describe a fracture. |
| W129 | fracture of the hand | Remove | Hand anatomy does not describe a fracture. |
| W131 | fracture of the leg | Remove | Leg anatomy does not explain a broken bone. |
| W136 | fracture of the shoulder | Remove | The shoulder anatomy page does not describe a fracture. |
| W138 | fracture of the vertebra | Too narrow | The source only describes vertebral compression fractures. The label specifies no mechanism. |
| W139 | fungal infection of the hair | Too narrow | Dermatophytosis alone does not cover all fungal causes or isolate hair involvement. |
| W140 | fungal infection of the skin | Too narrow | The page chooses a specific fungal group. The label leaves the cause open. |
| W168 | hypertension of pregnancy | Too narrow | The source selects gestational hypertension. The label does not specify when it began. |
| W169 | idiopathic absence of menstruation | Remove | The page concerns ovulation. It does not establish absent menstruation or the unexplained cause. |
| W171 | idiopathic infrequent menstruation | Remove | An ovulation disorder does not establish infrequent periods of unknown cause. |
| W172 | idiopathic irregular menstrual cycle | Remove | Heavy flow and irregular timing are different properties. The opening changes the complaint. |
| W180 | injury of the ankle | Too narrow | Sprain is one type of ankle injury. No specific mechanism is supplied. |
| W181 | injury to internal organ | Remove | Internal bleeding is a different concept from a broad internal organ injury. |
| W182 | injury to the abdomen | Remove | An anatomy description cannot establish an injury. |
| W183 | injury to the arm | Remove | The article is a biography of tennis player Jack Draper. The archived search was for arm injury. |
| W185 | injury to the finger | Too narrow | The source selects a single finger injury without a matching qualifier. |
| W187 | injury to the hip | Remove | The article is a biography of basketball player Cam Spencer. The archived search was for hip injury. |
| W188 | injury to the knee | Remove | The opening describes knee anatomy and does not describe trauma. |
| W189 | injury to the leg | Remove | Normal leg anatomy is unrelated to the injury being explained. |
| W192 | injury to the trunk | Remove | The page discusses winter damage to tree bark. The word trunk has the wrong meaning. |
| W194 | intestinal cancer | Too narrow | This opening restricts intestinal cancer to colon and rectum. The MedlinePlus opening instead focuses on the small intestine. Resolve site before either is used. |
| W198 | intracranial abscess | Too narrow | The page specifies a collection within brain tissue. The label gives a broader intracranial location. |
| W204 | jaw disorder | Too narrow | The search silently restricts a general jaw complaint to temporomandibular joint dysfunction. |
| W208 | knee ligament or meniscus tear | Too narrow | The query dropped the ligament alternative. A meniscus passage covers only one branch. |
| W209 | lice | Remove | The source describes an insect taxonomically. Seek human infestation material and clarify the target. |
| W214 | male genitalia infection | Remove | The general reproductive system page does not explain male genital infection. |
| W220 | mitral valve disease | Too narrow | The passage selects mitral regurgitation. The label does not specify the type of valve disease. |
| W224 | nerve impingement near the shoulder | Remove | The cited shoulder syndrome describes tendons. It does not establish nerve compression. |
| W226 | noninfectious gastroenteritis | Remove | The opening explicitly calls the condition infectious diarrhea. This conflicts with the noninfectious qualifier. |
| W227 | nose disorder | Too narrow | Septal deviation is a single diagnosis. It cannot define an unspecified nasal disorder. |
| W228 | omphalitis | Too narrow | The page explicitly describes newborns. Do not apply it to the adult population. |
| W245 | oral mucosal lesion | Too narrow | The article selects aphthous disease from a nonspecific oral lesion. |
| W251 | pain disorder affecting the neck | Remove | Rheumatism does not support the specific neck pain label or establish its cause. |
| W256 | perirectal infection | Remove | A specific organism has been substituted for an infection defined by location. No group B attribution is justified by this label. |
| W263 | poisoning due to analgesics | Remove | This is a single medicine profile. The opening does not define analgesic poisoning. |
| W264 | poisoning due to anticonvulsants | Remove | The passage describes paracetamol poisoning. The requested category is anticonvulsant poisoning. |
| W265 | poisoning due to antihypertensives | Remove | A minoxidil drug profile is unsuitable for a class-wide overdose description. |
| W266 | poisoning due to antimicrobial drugs | Remove | A ciprofloxacin drug profile cannot establish antimicrobial poisoning. |
| W267 | poisoning due to antipsychotics | Remove | The source describes abuse. It does not define poisoning or establish intent. |
| W269 | poisoning due to gas | Too narrow | The article assumes carbon monoxide exposure. The gas is unspecified. |
| W271 | poisoning due to sedatives | Too narrow | The source restricts sedatives to benzodiazepines. The class is unspecified. |
| W272 | postoperative infection | Too narrow | The source covers surgical site infection only. The label does not give an infection site. |
| W287 | pyogenic skin infection | Remove | The opening describes a vascular tumour. The common word pyogenic has led to a different concept. |
| W290 | rectal disorder | Remove | Rectal pain is a symptom. The catalogue label covers a group of disorders. |
| W293 | rotator cuff injury | Too narrow | The title specifies a tear and the excerpt discusses tendinopathy. Neither covers the whole injury label. |
| W305 | smoking or tobacco addiction | Too narrow | The opening assumes nicotine dependence. The label also includes smoking without established dependence. |
| W311 | sprain or strain | Too narrow | The article covers sprain alone and omits the strain branch. |
| W314 | stricture of the esophagus | Too narrow | The lead restricts the stricture to benign or peptic disease. The cause is unspecified. |
| W325 | testicular disorder | Remove | Normal anatomy does not describe the group of testicular disorders. |
| W326 | threatened pregnancy | Remove | The proposed label is ambiguous and the query says threatened miscarriage. The opening describes pregnancy loss as an outcome. |
| W329 | tonsillar hypertrophy | Remove | Anatomy of the tonsils does not define enlargement. |
| W333 | trichomonas infection | Remove | The opening describes the organism. Use a source on the infection and confirm the species. |
| W334 | urethral disorder | Remove | Normal anatomy does not explain the group of urethral disorders. |
| W335 | urethral valves | Too narrow | The page specifies posterior valves in male newborns. The catalogue lacks both qualifiers. |
| W346 | vitreous degeneration | Remove | The opening explains normal vitreous structure. Degeneration is missing. |
| W347 | vocal cord polyp | Remove | The page describes a nodule. Do not substitute it for a polyp without explicit evidence. |
| W348 | vulvar disorder | Remove | Anatomy across mammals does not explain a human vulvar disorder. |
| W349 | white blood cell disease | Remove | The opening defines normal white cells. It does not define a disease. |

### By the description checks (6)

Checks by words (`description_checks.py`) read the passage that would be shown. They withhold a biography, a subject that is
not a person's health, a medicine described instead of a condition, a qualifier the text contradicts, and a page listing
several meanings; a regression test fails if the served bundle holds one. On the review's sets they found 17 of the 48
Remove rows (the rest are anatomy pages, found by reading) and none of the 145 Aligned rows after two rules were narrowed.

| Condition | Found |
|---|---|
| Barbiturates | a medicine, not a condition |
| Birth trauma | a page listing several meanings |
| Sclerosis | a page listing several meanings |
| DVT | a page listing several meanings |
| Intussusception | a page listing several meanings |
| Opioids | a medicine, not a condition |

Reported, not withheld (the page is right, the text stops before its list): multiple sclerosis.

## Still to be resolved by a reviewer

- 89 descriptions that give background only and 29 whose meaning is to be verified: still shown, 118 in all (corrected on the owner's audit of `006e065`: of the review's 31, barbiturates and opioids are withheld by the checks); each needs a passage that
  describes the condition with its qualifiers, or a decision on what the label means. Nothing was chosen for them.
- The 400 descriptions counted condition-specific by words were read by the checks only (6 found, 1 reported); a person's
  reading of them, as the review did for the 352, is still to be done.
- 80 conditions have no description; 11 have a MedlinePlus proposal; 69 have no proposed source.

## MedlinePlus proposals: in the review sheet, all pending

`data/derived/medlineplus/descriptions/proposals.csv` (outside Git) now carries the review for each of the 307 rows.

| Review | Rows | Text put to the reviewer |
|---|---|---|
| Candidate | 173 | the opening, in the file's words |
| Edit | 59 | the opening; an opening ending in a colon with its list from the file (34 of 38 lists, the other 4 are held) |
| Reselect | 57 | the passage the review points to, where that block of the file has the same words (43 of 43); else the opening (14, a passage to be chosen) |
| Hold | 18 | none until its question is settled |

Nothing was reworded: US-specific statements, reassurance and the other edits the review asks for are a reviewer's.

Replacement candidates the review names (a MedlinePlus proposal fit for review where the current source is not aligned):

- colonic polyp (M047; current source W067: Context only)
- ear disorder (M078; current source W104: Too narrow)
- hay fever (M104; current source W149: Context only)
- hemochromatosis (M110; current source W152: Verify meaning)
- psychotic disorder (M205; current source W283: Verify meaning)
- rectal disorder (M210; current source W290: Remove)
- vulvar disorder (M267; current source W348: Remove)

## DVT, athlete's foot and PACS

- **DVT.** The disambiguation page is now withheld by the checks; the card says no reliable description is available. The
  MedlinePlus Deep Vein Thrombosis topic is proposed (M075), pending a reviewer, to be entered through the reviewed release.
  "dvt" (archive 16, 7 linked symptoms, shown) and "deep vein thrombosis" (archive 13, fewer than 3 links, not shown) are
  separate labels of separate archives; joining them is a reviewer's merge decision. Nothing was merged.
- **Athlete's foot.** "athletes foot" (archive 16, 8 links, shown) and "athlete's foot" (archive 12, no description, not
  shown; MedlinePlus proposal M275) are likewise separate; not merged.
- **PACS.** The expansion stays pending: archive 16 reads it as post-acute COVID-19 syndrome, but two of its three linked
  symptoms concern the heartbeat, and PACs also means premature atrial contractions. The source data set's meaning is to be
  verified before any expansion is shown.
