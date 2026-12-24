# Symptom concepts: consistency of names, questions, urgency and links (milestone 4A)

> Written by `uv run python -m feeltriva_api.concept_audit` from the serving bundle (the owner's audit of 2026-12-24,
> decision E200). It changes nothing and sends nothing. **Nothing is merged**: whether two concepts are one is a
> reviewer's decision, entered through the reviewed merge of items (M2.20), which keeps every identifier and its
> history. Only the twins of urgency signs below are screened alike, because they are shown in the same words.

## The bundle

| Measure | Count |
|---|---|
| Symptom and other concepts | 933 |
| Follow-up questions | 658 |
| Distinct wordings of those questions | 636 |
| Wordings asked of more than one concept | 19 (41 questions) |
| Detailed questions (asked after another detail) | 14, opened by 3 details: skin sores, redness or problems linked to this, pain linked to the problem you're asking about, swelling in one or more body areas |
| Groups shown alike (same name, same question or a shared name) | 24 |
| Pairs possibly alike (words that may mean the same) | 461, of which 58 differ in urgency coverage and 186 share linked conditions |
| Groups whose concepts differ in urgency coverage | 3 |
| Groups with conditions linked to more than one of their concepts | 17 |

## Urgency signs with a twin shown in the same words (screened alike since E200)

| Sign an urgency rule names | Twin no rule named | Shown as |
|---|---|---|
| `feat_08776c52f04facce` | `feat_9225df7150dd184f` | trouble swallowing |
| `feat_56690981e533f44b` | `feat_9225df7150dd184f` | trouble swallowing |
| `feat_b5926ba67bca6d17` | `feat_26097e1a1829d29b` | trouble speaking |
| `feat_ee38b36fc7b92ee3` | `feat_85f29f52224c8781` | sensitivity to light |

## The bloating case (the owner's replay)

Burning belly pain with each bloating concept, through the question engine as it is:

| Bloating concept | Conditions linked | First question |
|---|---|---|
| bloated stomach | 11 | Do you have sharp pain in your belly? |
| belly feeling bloated or swollen from inside | 1 | Do you have sharp pain in your belly? |
| bloating | 1 | Do you have pain in your upper belly? |
| a bloated belly | 31 | Do you have sharp pain in your belly? |
| bloating + a bloated belly | 32 | Do you have poor balance or clumsy, unsteady movements? |

With two bloating concepts the first question is now "Do you have poor balance or clumsy, unsteady movements?": before milestone 4B the leading conditions counted three matching details and the questioning stopped at once. "bloating" and "a bloated belly" are not shown alike (different names and questions), so they are still two details; whether they are one concept is a reviewer's decision (they are in the review list below).

## Concepts shown alike (for the reviewer: merge, keep apart, or link)

| Group | Concept | Name | Questions | Urgency rules | Conditions | Linked to more than one |
|---|---|---|---|---|---|---|
| 1 (same name, same question, shared name or alias) | `feat_3c93e1dee24f988d` | coughing up blood | are you coughing up blood? | urg.draft.coughing_blood, urg.draft.coughing_blood_emergency | 39 | 3 |
| 1 (same name, same question, shared name or alias) | `feat_67d232146bf4b879` | coughing up blood | — | urg.draft.coughing_blood, urg.draft.coughing_blood_emergency | 3 | 3 |
| 1 (same name, same question, shared name or alias) | `feat_bfdb9e0934144f9a` | coughing up blood | are you coughing up blood? | urg.draft.coughing_blood, urg.draft.coughing_blood_emergency | 3 | 3 |
| 2 (same name, same question, shared name or alias) | `feat_0353362fa45177fe` | feeling hungry much more than usual | do you feel hungry much more than usual? | — | 32 | 3 |
| 2 (same name, same question, shared name or alias) | `feat_82a6af03624a66e6` | feeling hungry much more than usual | do you feel hungry much more than usual? | — | 4 | 3 |
| 2 (same name, same question, shared name or alias) | `feat_f3396aa3756dc65e` | feeling hungry much more than usual | do you feel hungry much more than usual? | — | 3 | 3 |
| 3 (same name, same question, shared name or alias) | `feat_65519f34f779460b` | swollen glands (lymph nodes) | do you have swollen glands (lymph nodes)? | — | 10 | 3 |
| 3 (same name, same question, shared name or alias) | `feat_90b51ca9644b6125` | swollen glands (lymph nodes) | do you have swollen glands (lymph nodes)? | — | 31 | 3 |
| 3 (same name, same question, shared name or alias) | `feat_b5cf6f174cacfdab` | swollen glands (lymph nodes) | do you have swollen glands (lymph nodes)? | — | 3 | 3 |
| 4 (same name, same question, shared name or alias) | `feat_08776c52f04facce` | trouble swallowing | do you have trouble swallowing? | urg.draft.severe_allergic_reaction | 29 | 2 |
| 4 (same name, same question, shared name or alias) | `feat_56690981e533f44b` | trouble swallowing | do you have trouble swallowing? | urg.draft.severe_allergic_reaction | 4 | 2 |
| 4 (same name, same question, shared name or alias) | `feat_9225df7150dd184f` | trouble swallowing | do you have trouble swallowing? | — | 28 | 2 |
| 5 (same name, shared name or alias) | `feat_0c52ced788a30210` | a cough | — | — | 9 | 7 |
| 5 (same name, shared name or alias) | `feat_866ab33b8463db1b` | a cough | do you have a cough? | — | 123 | 7 |
| 6 (same name, shared name or alias) | `feat_47df24df96cfdb19` | belly pain | do you have pain in your belly? | — | 50 | 1 |
| 6 (same name, shared name or alias) | `feat_6c8bccdf4fe10c84` | belly pain | do you have belly pain? | — | 1 | 1 |
| 7 (same name, same question, shared name or alias) | `feat_6ea426236f62f0bb` | feeling cold | do you feel cold? | — | 3 | 0 |
| 7 (same name, same question, shared name or alias) | `feat_af87ff5ee01d566e` | feeling cold | do you feel cold? | — | 4 | 0 |
| 8 (same name, same question, shared name or alias) | `feat_50a2bef28f2daf1e` | joint pain | do you have pain in your joints? | — | 32 | 30 |
| 8 (same name, same question, shared name or alias) | `feat_5d6261cb0f86901d` | joint pain | do you have pain in your joints? | — | 56 | 30 |
| 9 (same name, same question, shared name or alias) | `feat_1ec68bc91e0a3924` | muscle pain | do you have muscle pain? | — | 36 | 17 |
| 9 (same name, same question, shared name or alias) | `feat_312146f0f9483510` | muscle pain | do you have muscle pain? | — | 32 | 17 |
| 10 (same name, same question, shared name or alias) | `feat_4473821f8f031f86` | pain in the anus | do you have pain in your anus? | — | 1 | 1 |
| 10 (same name, same question, shared name or alias) | `feat_600337ab8cb49599` | pain in the anus | do you have pain in your anus? | — | 14 | 1 |
| 11 (same name, same question, shared name or alias) | `feat_85f29f52224c8781` | sensitivity to light | are you sensitive to light? | — | 30 | 0 |
| 11 (same name, same question, shared name or alias) | `feat_ee38b36fc7b92ee3` | sensitivity to light | are you sensitive to light? | urg.draft.meningitis_signs | 2 | 0 |
| 12 (same name, shared name or alias) | `feat_05b28e1ccac5daa4` | sore throat | — | — | 3 | 2 |
| 12 (same name, shared name or alias) | `feat_6035d278aab61595` | sore throat | do you have a sore throat? | — | 83 | 2 |
| 13 (same name, same question, shared name or alias) | `feat_2c68047e73744e00` | sores in the mouth | do you have sores in your mouth? | — | 12 | 0 |
| 13 (same name, same question, shared name or alias) | `feat_7ace29cd074b018b` | sores in the mouth | do you have sores in your mouth? | — | 20 | 0 |
| 14 (same name, shared name or alias) | `feat_a40c2e8d54e6e056` | swelling | do you have any swelling? | — | 25 | 2 |
| 14 (same name, shared name or alias) | `feat_b93bff6efb772f1e` | swelling | is any part of you swollen? | — | 4 | 2 |
| 15 (same name, same question, shared name or alias) | `feat_2a0269de4b113ad9` | swollen eyelids | are your eyelids swollen? | — | 4 | 0 |
| 15 (same name, same question, shared name or alias) | `feat_e201ea17a533d7a9` | swollen eyelids | are your eyelids swollen? | — | 1 | 0 |
| 16 (same name, same question, shared name or alias) | `feat_26097e1a1829d29b` | trouble speaking | do you have trouble speaking? | — | 33 | 3 |
| 16 (same name, same question, shared name or alias) | `feat_b5926ba67bca6d17` | trouble speaking | do you have trouble speaking? | urg.draft.loss_of_consciousness_emergency, urg.draft.stroke_signs | 34 | 3 |
| 17 (same name, same question, shared name or alias) | `feat_8d48d8d10c60df07` | vomiting blood | are you vomiting blood? | urg.draft.vomiting_blood, urg.draft.vomiting_blood_emergency | 29 | 2 |
| 17 (same name, same question, shared name or alias) | `feat_e95a6589eafaf491` | vomiting blood | are you vomiting blood? | urg.draft.vomiting_blood, urg.draft.vomiting_blood_emergency | 9 | 2 |
| 18 (same name, shared name or alias) | `feat_0528e235d8f52b07` | watery eyes | do you have watery eyes? | — | 3 | 1 |
| 18 (same name, shared name or alias) | `feat_7a5163b8fa8d6ef3` | watery eyes | do your eyes water? | — | 26 | 1 |
| 19 (same question) | `feat_8aa757ecf0b9f5a1` | being short of breath | are you short of breath? | urg.draft.breathing_difficulty, urg.draft.breathing_emergency, urg.draft.chest_pain_emergency, urg.draft.coughing_blood_emergency, urg.draft.loss_of_consciousness_emergency, urg.draft.severe_allergic_reaction | 5 | 4 |
| 19 (same question) | `feat_8e11ac43dbca88a2` | shortness of breath | are you short of breath? | urg.draft.breathing_difficulty, urg.draft.breathing_emergency, urg.draft.chest_pain_emergency, urg.draft.coughing_blood_emergency, urg.draft.loss_of_consciousness_emergency, urg.draft.severe_allergic_reaction | 126 | 4 |
| 20 (same question) | `feat_3db1fa92a3cbe852` | fast breathing | are you breathing fast? | urg.draft.vomiting_blood_emergency | 2 | 0 |
| 20 (same question) | `feat_b105a962ed12e68a` | breathing fast | are you breathing fast? | urg.draft.vomiting_blood_emergency | 1 | 0 |
| 21 (same question, shared name or alias) | `feat_7272a827243acc03` | not feeling like eating | have you lost your appetite? | — | 51 | 1 |
| 21 (same question, shared name or alias) | `feat_85d6aeebc7a610e1` | loss of appetite | have you lost your appetite? | — | 1 | 1 |
| 22 (same question) | `feat_8bb6c4ff862c1c0c` | swollen ankles | are your ankles swollen? | — | 1 | 0 |
| 22 (same question) | `feat_af2a52ebd5d4597c` | ankle swelling | are your ankles swollen? | — | 10 | 0 |
| 23 (same question) | `feat_2b3ec10f6a2dab30` | swollen belly | is your belly swollen? | — | 1 | 0 |
| 23 (same question) | `feat_539f559ebf87102b` | a swollen belly | is your belly swollen? | — | 3 | 0 |
| 24 (same question, shared name or alias) | `feat_4ac8d64478455f2d` | weak muscles | do your muscles feel weak? | — | 32 | 29 |
| 24 (same question, shared name or alias) | `feat_d47020d123713bff` | muscle weakness | do your muscles feel weak? | — | 30 | 29 |

## Concepts possibly alike (for the reviewer; words only, no meaning decided)

Those that differ in urgency coverage first, then those sharing linked conditions.

| Concept | Name | Other concept | Name | Differ in urgency | Conditions linked to both |
|---|---|---|---|---|---|
| `feat_3c93e1dee24f988d` | coughing up blood | `feat_866ab33b8463db1b` | a cough | yes | 35 |
| `feat_67a3a759fe7a0dd3` | short of breath when lying flat | `feat_8e11ac43dbca88a2` | shortness of breath | yes | 32 |
| `feat_8e11ac43dbca88a2` | shortness of breath | `feat_9b20204270b04d2f` | shortness of breath during exercise | yes | 31 |
| `feat_7a8e3616cd999950` | waking at night suddenly short of breath | `feat_8e11ac43dbca88a2` | shortness of breath | yes | 31 |
| `feat_8e11ac43dbca88a2` | shortness of breath | `feat_e3e9cec6eb492f0a` | short of breath during physical effort | yes | 29 |
| `feat_8d48d8d10c60df07` | vomiting blood | `feat_c629da3c8da3dc80` | throwing up | yes | 28 |
| `feat_94d78096178c91f5` | trouble speaking, swallowing or chewing | `feat_b5926ba67bca6d17` | trouble speaking | yes | 21 |
| `feat_19651ff23a70d769` | sometimes coughing up blood in phlegm | `feat_3c93e1dee24f988d` | coughing up blood | yes | 15 |
| `feat_082c8ca10d0dcda4` | sweating | `feat_ac153976b9bc164e` | sweating at night while sleeping | yes | 15 |
| `feat_082c8ca10d0dcda4` | sweating | `feat_f104d1dc2e3780e6` | night sweats heme | yes | 15 |
| `feat_1e44a1c45388c81c` | fever | `feat_7f148d05bbfe51b6` | high fever | yes | 8 |
| `feat_c629da3c8da3dc80` | throwing up | `feat_e95a6589eafaf491` | vomiting blood | yes | 6 |
| `feat_0c52ced788a30210` | a cough | `feat_3c93e1dee24f988d` | coughing up blood | yes | 3 |
| `feat_0c52ced788a30210` | a cough | `feat_bfdb9e0934144f9a` | coughing up blood | yes | 3 |
| `feat_866ab33b8463db1b` | a cough | `feat_bfdb9e0934144f9a` | coughing up blood | yes | 3 |
| `feat_8aa757ecf0b9f5a1` | being short of breath | `feat_9b20204270b04d2f` | shortness of breath during exercise | yes | 3 |
| `feat_8aa757ecf0b9f5a1` | being short of breath | `feat_e3e9cec6eb492f0a` | short of breath during physical effort | yes | 3 |
| `feat_67d232146bf4b879` | coughing up blood | `feat_866ab33b8463db1b` | a cough | yes | 3 |
| `feat_67a3a759fe7a0dd3` | short of breath when lying flat | `feat_8aa757ecf0b9f5a1` | being short of breath | yes | 3 |
| `feat_26097e1a1829d29b` | trouble speaking | `feat_b5926ba67bca6d17` | trouble speaking | yes | 3 |
| `feat_7a8e3616cd999950` | waking at night suddenly short of breath | `feat_8aa757ecf0b9f5a1` | being short of breath | yes | 3 |
| `feat_0c52ced788a30210` | a cough | `feat_67d232146bf4b879` | coughing up blood | yes | 2 |
| `feat_3f2ba6c5e7f25f8f` | cold, damp skin | `feat_e272deecde720ffc` | having a cold | yes | 2 |
| `feat_24754899824da688` | fast heartbeat while resting | `feat_3a659497500a481d` | fast heartbeat | yes | 2 |
| `feat_0c52ced788a30210` | a cough | `feat_c0764eaa0d4d4359` | blood in the phlegm you cough up | yes | 1 |
| `feat_866ab33b8463db1b` | a cough | `feat_c0764eaa0d4d4359` | blood in the phlegm you cough up | yes | 1 |
| `feat_1bce3b700f26488e` | chest pain | `feat_78ccf4d93a6afbd2` | chest pain with a feeling of pressure | yes | 1 |
| `feat_3f2ba6c5e7f25f8f` | cold, damp skin | `feat_af87ff5ee01d566e` | feeling cold | yes | 1 |
| `feat_19651ff23a70d769` | sometimes coughing up blood in phlegm | `feat_67d232146bf4b879` | coughing up blood | yes | 1 |
| `feat_19651ff23a70d769` | sometimes coughing up blood in phlegm | `feat_bfdb9e0934144f9a` | coughing up blood | yes | 1 |
| `feat_7422bc3f00713f37` | throwing up after coughing | `feat_c629da3c8da3dc80` | throwing up | yes | 1 |
| `feat_08776c52f04facce` | trouble swallowing | `feat_9225df7150dd184f` | trouble swallowing | yes | 1 |
| `feat_08776c52f04facce` | trouble swallowing | `feat_94d78096178c91f5` | trouble speaking, swallowing or chewing | yes | 1 |
| `feat_cee4b8dffbe350a4` | Have you been treated in hospital recently for nausea, agitation, intoxication or aggressive behavior and received medication via an intravenous or intramuscular route? | `feat_e31040de4051bb5c` | feeling sick to your stomach | yes | 0 |
| `feat_887ec19d50eb50ec` | a burning feeling | `feat_b8da6b9cc18eda60` | burning pain in the chest | yes | 0 |
| `feat_7ae86609f09a5426` | bleeding in the stomach | `feat_c580b53d156a7ff2` | bleeding from the belly button | yes | 0 |
| `feat_c0764eaa0d4d4359` | blood in the phlegm you cough up | `feat_eb7fce4646e9a649` | having phlegm | yes | 0 |
| `feat_1bce3b700f26488e` | chest pain | `feat_2322a0a6aa8fbb17` | past heart attack or angina (chest pain) | yes | 0 |
| `feat_01cb6f6ed4073705` | chest pain that worsens when breathing in | `feat_d3994d63e1ff97f1` | pain when breathing | yes | 0 |
| `feat_4858a5f2606510bb` | choking or breathlessness waking you at night | `feat_8aa757ecf0b9f5a1` | being short of breath | yes | 0 |
| `feat_4858a5f2606510bb` | choking or breathlessness waking you at night | `feat_8e11ac43dbca88a2` | shortness of breath | yes | 0 |
| `feat_3f2ba6c5e7f25f8f` | cold, damp skin | `feat_6ea426236f62f0bb` | feeling cold | yes | 0 |
| `feat_7944148040fd2265` | coughing up phlegm | `feat_c0764eaa0d4d4359` | blood in the phlegm you cough up | yes | 0 |
| `feat_87d932aa318aca3f` | diarrhea with blood | `feat_e854059ec21a3914` | diarrhea | yes | 0 |
| `feat_08ae9c695567d268` | family member diagnosed with cluster headaches | `feat_cfa9ac1e084975b5` | headache | yes | 0 |
| `feat_6f29a2ae0f3f0bec` | feeling lightheaded, dizzy or about to faint | `feat_f99bdee4af7edc21` | fainting | yes | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_e61a05ca1b6576be` | passing out | yes | 0 |
| `feat_32e9cba00735f6d2` | pain or weakness in the jaw | `feat_c8d19d17af22d111` | jaw pain | yes | 0 |
| `feat_6c69c76f2054996e` | recently throwing up blood or coffee-bean-like bits | `feat_c629da3c8da3dc80` | throwing up | yes | 0 |
| `feat_85f29f52224c8781` | sensitivity to light | `feat_ee38b36fc7b92ee3` | sensitivity to light | yes | 0 |
| `feat_19651ff23a70d769` | sometimes coughing up blood in phlegm | `feat_c0764eaa0d4d4359` | blood in the phlegm you cough up | yes | 0 |
| `feat_7871ebd9f94e3967` | sudden trouble opening mouth or jaw pain | `feat_c8d19d17af22d111` | jaw pain | yes | 0 |
| `feat_1233a39e6499bb50` | trouble saying words clearly or speaking | `feat_26097e1a1829d29b` | trouble speaking | yes | 0 |
| `feat_56690981e533f44b` | trouble swallowing | `feat_9225df7150dd184f` | trouble swallowing | yes | 0 |
| `feat_56690981e533f44b` | trouble swallowing | `feat_94d78096178c91f5` | trouble speaking, swallowing or chewing | yes | 0 |
| `feat_662698008d49940d` | trouble, discomfort or blockage when swallowing | `feat_9225df7150dd184f` | trouble swallowing | yes | 0 |
| `feat_9630e2d633e4917e` | vomiting or trying to vomit several times | `feat_c629da3c8da3dc80` | throwing up | yes | 0 |
| `feat_0a46fc9ac61c1f88` | weakness or paralysis in limbs or face | `feat_9409c9b8937953f6` | weakness in the arms or legs | yes | 0 |
| `feat_4f131e19bcbacb66` | low back pain | `feat_d741a108a44216c2` | back pain | no | 44 |
| `feat_4ca24bf8c81de714` | tingling or pins and needles feeling | `feat_7b481f7546757bb0` | tingling | no | 31 |
| `feat_866ab33b8463db1b` | a cough | `feat_dd881cfa2dbab826` | productive cough | no | 30 |
| `feat_50a2bef28f2daf1e` | joint pain | `feat_5d6261cb0f86901d` | joint pain | no | 30 |
| `feat_4f131e19bcbacb66` | low back pain | `feat_7171d610908ab40c` | feeling low | no | 30 |
| `feat_4064e6a9a434b058` | tiredness | `feat_b669e9b3ad02c34a` | getting tired with physical effort | no | 30 |
| `feat_866ab33b8463db1b` | a cough | `feat_f1cfbd38cd25bfe3` | dry cough | no | 29 |
| `feat_1bce3b700f26488e` | chest pain | `feat_395e34c1ec226830` | chest pain during physical effort | no | 29 |
| `feat_01cb6f6ed4073705` | chest pain that worsens when breathing in | `feat_1bce3b700f26488e` | chest pain | no | 29 |
| `feat_ac153976b9bc164e` | sweating at night while sleeping | `feat_f104d1dc2e3780e6` | night sweats heme | no | 29 |
| `feat_4ac8d64478455f2d` | weak muscles | `feat_d47020d123713bff` | muscle weakness | no | 29 |
| `feat_2bace68b94640c0f` | losing hair | `feat_942a72e65f41bd92` | hair loss in patches | no | 28 |
| `feat_7171d610908ab40c` | feeling low | `feat_a290420fecd823b3` | tiredness from low red blood cells | no | 26 |
| `feat_4064e6a9a434b058` | tiredness | `feat_a290420fecd823b3` | tiredness from low red blood cells | no | 26 |
| `feat_9225df7150dd184f` | trouble swallowing | `feat_94d78096178c91f5` | trouble speaking, swallowing or chewing | no | 21 |
| `feat_4b781e06461a25e6` | pain in the lower belly | `feat_8cee75cc85f96fbf` | pain in the lower belly between the hips | no | 19 |
| `feat_a548f561cc158696` | enlarged spleen | `feat_b2f675d412696548` | a greatly enlarged spleen | no | 18 |
| `feat_7171d610908ab40c` | feeling low | `feat_a40c23a2356b1952` | low counts of all blood cell types | no | 18 |
| `feat_9f7d273781c0f8c6` | enlarged liver and spleen | `feat_a548f561cc158696` | enlarged spleen | no | 17 |
| `feat_1ec68bc91e0a3924` | muscle pain | `feat_312146f0f9483510` | muscle pain | no | 17 |
| `feat_08fcc85254346021` | losing weight without trying | `feat_ec261491485cad33` | losing weight | no | 16 |
| `feat_4f6f064362e732b6` | a rash | `feat_965f5aed2fc0873a` | a rash with thick, scaly patches | no | 15 |
| `feat_4f6f064362e732b6` | a rash | `feat_973dec04923aed47` | a skin rash triggered by sunlight | no | 15 |
| `feat_4f6f064362e732b6` | a rash | `feat_ea35726a98471c93` | rash with flat spots and small bumps | no | 15 |
| `feat_19651ff23a70d769` | sometimes coughing up blood in phlegm | `feat_866ab33b8463db1b` | a cough | no | 15 |
| `feat_4ac8d64478455f2d` | weak muscles | `feat_8bb0a024559ec3fe` | weak muscles near the shoulders and hips | no | 14 |
| `feat_8bb0a024559ec3fe` | weak muscles near the shoulders and hips | `feat_d47020d123713bff` | muscle weakness | no | 14 |
| `feat_6fd851f57d693514` | badly short of breath or struggling to breathe | `feat_8e11ac43dbca88a2` | shortness of breath | no | 13 |
| `feat_4f6f064362e732b6` | a rash | `feat_b03599d95089b819` | a butterfly-shaped rash | no | 11 |
| `feat_4f6f064362e732b6` | a rash | `feat_c0fbe3392334e3fa` | rash across the cheeks | no | 11 |
| `feat_1bce3b700f26488e` | chest pain | `feat_4deb5e4901555ec2` | sharp chest pain | no | 10 |
| `feat_0c52ced788a30210` | a cough | `feat_866ab33b8463db1b` | a cough | no | 7 |
| `feat_09a70b5293464bba` | fever, felt or measured | `feat_1e44a1c45388c81c` | fever | no | 7 |
| `feat_47df24df96cfdb19` | belly pain | `feat_9383148c5588ba29` | sharp pain in the belly | no | 6 |
| `feat_05b1114e6f13d7ce` | yellowing of the eyes | `feat_bf1841402844545e` | yellow eyes | no | 6 |
| `feat_7944148040fd2265` | coughing up phlegm | `feat_866ab33b8463db1b` | a cough | no | 5 |
| `feat_27994a84728b0b26` | dark urine | `feat_a4299f32bbe6dddc` | dark colored urine | no | 5 |
| `feat_6ab7dc547c85cbd1` | runny or stuffy nose | `feat_ef5c0fa84d5ac432` | runny nose | no | 5 |
| `feat_68856764977616af` | stuffy nose or clear runny nose | `feat_6ab7dc547c85cbd1` | runny or stuffy nose | no | 5 |
| `feat_68856764977616af` | stuffy nose or clear runny nose | `feat_7a0da6d10413d46f` | blocked or stuffy nose | no | 5 |
| `feat_8aa757ecf0b9f5a1` | being short of breath | `feat_8e11ac43dbca88a2` | shortness of breath | no | 4 |
| `feat_1184dd7c10c2f75a` | burning pain in the belly | `feat_47df24df96cfdb19` | belly pain | no | 4 |
| `feat_4454e9a3f95b108b` | heart racing, skipping beats, or pounding | `feat_de9e44d049057cdb` | feeling your heart pounding, racing or fluttering | no | 4 |
| `feat_151c648e249cd972` | pain in the upper belly | `feat_47df24df96cfdb19` | belly pain | no | 4 |
| `feat_0c52ced788a30210` | a cough | `feat_dd881cfa2dbab826` | productive cough | no | 3 |
| `feat_0c52ced788a30210` | a cough | `feat_f1cfbd38cd25bfe3` | dry cough | no | 3 |
| `feat_3c93e1dee24f988d` | coughing up blood | `feat_67d232146bf4b879` | coughing up blood | no | 3 |
| `feat_0c8c1d73d1ff5248` | eye redness | `feat_1e1d17000a20ffb9` | red eyes | no | 3 |
| `feat_1a180c53f2f99bb8` | feeling anxious and nervous | `feat_ab0231f72dd9f078` | anxiety | no | 3 |
| `feat_68856764977616af` | stuffy nose or clear runny nose | `feat_ef5c0fa84d5ac432` | runny nose | no | 3 |
| `feat_0c52ced788a30210` | a cough | `feat_19651ff23a70d769` | sometimes coughing up blood in phlegm | no | 2 |
| `feat_0c52ced788a30210` | a cough | `feat_4c3c4d8b7903ef36` | coughing up colored or more phlegm than usual | no | 2 |
| `feat_6fd851f57d693514` | badly short of breath or struggling to breathe | `feat_8aa757ecf0b9f5a1` | being short of breath | no | 2 |
| `feat_94b95b1477d14160` | being unusually sensitive to cold | `feat_e272deecde720ffc` | having a cold | no | 2 |
| `feat_47df24df96cfdb19` | belly pain | `feat_4b781e06461a25e6` | pain in the lower belly | no | 2 |
| `feat_47df24df96cfdb19` | belly pain | `feat_4efc08c64cf20ab5` | stomach pain | no | 2 |
| `feat_2407cfe8d5af5877` | blurry and distorted eyesight | `feat_7bb07270112c0421` | blurred vision | no | 2 |
| `feat_9a7b043e02df1977` | burning when peeing | `feat_c15d3f9ea4d06aec` | burning feeling when peeing | no | 2 |
| `feat_472ecbc56f462686` | chills | `feat_511c527a3d1dc900` | chills or shivers | no | 2 |
| `feat_38eb8a20b6e510c8` | cold hands or feet | `feat_e272deecde720ffc` | having a cold | no | 2 |
| `feat_3c93e1dee24f988d` | coughing up blood | `feat_bfdb9e0934144f9a` | coughing up blood | no | 2 |
| `feat_67d232146bf4b879` | coughing up blood | `feat_bfdb9e0934144f9a` | coughing up blood | no | 2 |
| `feat_4c3c4d8b7903ef36` | coughing up colored or more phlegm than usual | `feat_866ab33b8463db1b` | a cough | no | 2 |
| `feat_17f7294edde28132` | feeling anxious or worried | `feat_ab0231f72dd9f078` | anxiety | no | 2 |
| `feat_0353362fa45177fe` | feeling hungry much more than usual | `feat_82a6af03624a66e6` | feeling hungry much more than usual | no | 2 |
| `feat_196e3d5ef851c043` | feeling very low or losing touch with reality | `feat_7171d610908ab40c` | feeling low | no | 2 |
| `feat_1e44a1c45388c81c` | fever | `feat_9891b9f5a5b5dcf6` | a mild fever | no | 2 |
| `feat_0e78751349c34694` | food or liquid coming back up | `feat_bd57185533324daa` | bitter fluid coming back up into the mouth | no | 2 |
| `feat_287cfd2e943eed33` | headache in the forehead | `feat_cfa9ac1e084975b5` | headache | no | 2 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_7ed33c0eb2ddfa01` | recent numbness or tingling in limbs and mouth | no | 2 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_bf2b402e812d9914` | numbness, loss of feeling or tingling, now or ever | no | 2 |
| `feat_1ec68bc91e0a3924` | muscle pain | `feat_bcc8828459f344ea` | muscle pain spread across the body | no | 2 |
| `feat_312146f0f9483510` | muscle pain | `feat_bcc8828459f344ea` | muscle pain spread across the body | no | 2 |
| `feat_7272a827243acc03` | not feeling like eating | `feat_9af0fe64aef80c15` | less appetite or getting full faster recently | no | 2 |
| `feat_0d661e4d15abd702` | seizures symptom | `feat_14a329d678cf228a` | seizures (fits) | no | 2 |
| `feat_0c1cec2d527b926a` | skin rash | `feat_4f6f064362e732b6` | a rash | no | 2 |
| `feat_252757cf49941507` | sneezing over and over | `feat_494b98a7f355e1a4` | sneezing | no | 2 |
| `feat_19651ff23a70d769` | sometimes coughing up blood in phlegm | `feat_7944148040fd2265` | coughing up phlegm | no | 2 |
| `feat_05b28e1ccac5daa4` | sore throat | `feat_6035d278aab61595` | sore throat | no | 2 |
| `feat_90b51ca9644b6125` | swollen glands (lymph nodes) | `feat_b5cf6f174cacfdab` | swollen glands (lymph nodes) | no | 2 |
| `feat_0e83bbeb2c44d545` | trouble breathing | `feat_6fd851f57d693514` | badly short of breath or struggling to breathe | no | 2 |
| `feat_75eb93fd0de5cc35` | trouble sleeping | `feat_828e45a93eedcc3a` | sleep problems | no | 2 |
| `feat_26097e1a1829d29b` | trouble speaking | `feat_94d78096178c91f5` | trouble speaking, swallowing or chewing | no | 2 |
| `feat_8d48d8d10c60df07` | vomiting blood | `feat_e95a6589eafaf491` | vomiting blood | no | 2 |
| `feat_0c52ced788a30210` | a cough | `feat_1181b6873e685ead` | coughing with mucus | no | 1 |
| `feat_0c52ced788a30210` | a cough | `feat_2badc1170fa3649c` | coughing up rust-coloured phlegm | no | 1 |
| `feat_0c52ced788a30210` | a cough | `feat_7944148040fd2265` | coughing up phlegm | no | 1 |
| `feat_866ab33b8463db1b` | a cough | `feat_abc75b3c1a50dc75` | intense coughing fits | no | 1 |
| `feat_866ab33b8463db1b` | a cough | `feat_b86693cd2f049f97` | coughing up slimy, mucus-like phlegm | no | 1 |
| `feat_4e0e4efaea616e17` | a sore in the nose | `feat_c52ce4edfdc28c95` | red sore around the nose | no | 1 |
| `feat_539f559ebf87102b` | a swollen belly | `feat_561de3c6e9df45ef` | belly feeling bloated or swollen from inside | no | 1 |
| `feat_181404f20b2b1b33` | a swollen, stretched belly | `feat_2b3ec10f6a2dab30` | swollen belly | no | 1 |
| `feat_94b95b1477d14160` | being unusually sensitive to cold | `feat_af87ff5ee01d566e` | feeling cold | no | 1 |
| `feat_47df24df96cfdb19` | belly pain | `feat_6c8bccdf4fe10c84` | belly pain | no | 1 |
| `feat_47df24df96cfdb19` | belly pain | `feat_6e134261ff731768` | pain low in the belly above the pubic bone | no | 1 |
| `feat_47df24df96cfdb19` | belly pain | `feat_8cee75cc85f96fbf` | pain in the lower belly between the hips | no | 1 |
| `feat_8600ff50d9ff7af0` | bloating | `feat_eaba6d9eacc773a6` | a bloated belly | no | 1 |
| `feat_0694c1660a60f570` | blood in the stool | `feat_ffa5f05e151cbf3f` | blood in your poop | no | 1 |
| `feat_1184dd7c10c2f75a` | burning pain in the belly | `feat_4efc08c64cf20ab5` | stomach pain | no | 1 |
| `feat_1bce3b700f26488e` | chest pain | `feat_b8da6b9cc18eda60` | burning pain in the chest | no | 1 |
| `feat_38eb8a20b6e510c8` | cold hands or feet | `feat_9e4b235784a7b98c` | cold hands and feet | no | 1 |
| `feat_38eb8a20b6e510c8` | cold hands or feet | `feat_af87ff5ee01d566e` | feeling cold | no | 1 |
| `feat_3c93e1dee24f988d` | coughing up blood | `feat_c0764eaa0d4d4359` | blood in the phlegm you cough up | no | 1 |
| `feat_67d232146bf4b879` | coughing up blood | `feat_c0764eaa0d4d4359` | blood in the phlegm you cough up | no | 1 |
| `feat_bfdb9e0934144f9a` | coughing up blood | `feat_c0764eaa0d4d4359` | blood in the phlegm you cough up | no | 1 |
| `feat_7944148040fd2265` | coughing up phlegm | `feat_b86693cd2f049f97` | coughing up slimy, mucus-like phlegm | no | 1 |
| `feat_2badc1170fa3649c` | coughing up rust-coloured phlegm | `feat_866ab33b8463db1b` | a cough | no | 1 |
| `feat_1181b6873e685ead` | coughing with mucus | `feat_866ab33b8463db1b` | a cough | no | 1 |
| `feat_913bd193848b5a46` | cramps | `feat_c526e576c52bfbe3` | leg cramps or spasms | no | 1 |
| `feat_642ad782d96fd906` | double vision | `feat_e3bd0855d6bee136` | Do you have the perception of seeing two images of a single object seen overlapping or adjacent to each other (double vision)? | no | 1 |
| `feat_76a46512186eeecb` | feeling congested | `feat_7a0da6d10413d46f` | blocked or stuffy nose | no | 1 |
| `feat_0353362fa45177fe` | feeling hungry much more than usual | `feat_f3396aa3756dc65e` | feeling hungry much more than usual | no | 1 |
| `feat_82a6af03624a66e6` | feeling hungry much more than usual | `feat_cf0bc4007654f7c8` | feeling hungry more than usual | no | 1 |
| `feat_2dccf02d8e88c7d3` | fluid draining from the ear | `feat_fcb068d07e933c7e` | fluid in the ear | no | 1 |
| `feat_50a2bef28f2daf1e` | joint pain | `feat_636ef060515bce0a` | pain in the hip joint | no | 1 |
| `feat_5d6261cb0f86901d` | joint pain | `feat_636ef060515bce0a` | pain in the hip joint | no | 1 |
| `feat_308337fe7c328766` | leg pain when walking that eases with rest | `feat_7ed836f9e62e26de` | pain when walking | no | 1 |
| `feat_308337fe7c328766` | leg pain when walking that eases with rest | `feat_9a685a82fd7f77b7` | leg pain | no | 1 |
| `feat_2bace68b94640c0f` | losing hair | `feat_43f600767b66a8dd` | loss of feeling | no | 1 |
| `feat_08fcc85254346021` | losing weight without trying | `feat_43f600767b66a8dd` | loss of feeling | no | 1 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_54b0326342d20ca0` | memory loss | no | 1 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_7272a827243acc03` | not feeling like eating | no | 1 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_f2d4c90747627bf1` | numbness, loss of feeling or tingling in feet | no | 1 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_f9e8109516ae1e24` | loss of smell | no | 1 |
| `feat_1bfcf2ec14c47d5d` | loss of taste | `feat_43f600767b66a8dd` | loss of feeling | no | 1 |
| `feat_bcc8828459f344ea` | muscle pain spread across the body | `feat_c327aafe3e6f15fe` | body pain | no | 1 |
| `feat_13d844bdbaeb6bf3` | muscle weakness worse with tiredness or stress | `feat_4064e6a9a434b058` | tiredness | no | 1 |
| `feat_2e288881eec2e806` | new tiredness, aches, or feeling generally unwell | `feat_3de60b764fa07612` | generally feeling unwell | no | 1 |
| `feat_2e288881eec2e806` | new tiredness, aches, or feeling generally unwell | `feat_4064e6a9a434b058` | tiredness | no | 1 |
| `feat_7272a827243acc03` | not feeling like eating | `feat_85d6aeebc7a610e1` | loss of appetite | no | 1 |
| `feat_599f824a2775a10f` | pain around the anus | `feat_600337ab8cb49599` | pain in the anus | no | 1 |
| `feat_4473821f8f031f86` | pain in the anus | `feat_599f824a2775a10f` | pain around the anus | no | 1 |
| `feat_4473821f8f031f86` | pain in the anus | `feat_600337ab8cb49599` | pain in the anus | no | 1 |
| `feat_636ef060515bce0a` | pain in the hip joint | `feat_a9a96677f2d9763a` | hip pain | no | 1 |
| `feat_6e134261ff731768` | pain low in the belly above the pubic bone | `feat_7171d610908ab40c` | feeling low | no | 1 |
| `feat_41f6da8e1e157d2a` | peeling skin | `feat_e280fb5e06925b7e` | dry, peeling, scaly or rough skin | no | 1 |
| `feat_1d808956f86a00f4` | puffy face and eyes | `feat_ddeb14af8952eb65` | puffy face | no | 1 |
| `feat_513162ff72871c15` | shaking in the hands and feet | `feat_fd982579f6e57ab4` | shaking you cannot control | no | 1 |
| `feat_0c1cec2d527b926a` | skin rash | `feat_973dec04923aed47` | a skin rash triggered by sunlight | no | 1 |
| `feat_ea1a141aade7e79a` | sleeping or feeling sleepy far too much | `feat_eddf2cdf1305949c` | feeling sleepy | no | 1 |
| `feat_310aaa3b894ff2a7` | small pits or dents in the nails | `feat_cff4036bd9c89552` | small dents in the nails | no | 1 |
| `feat_4efc08c64cf20ab5` | stomach pain | `feat_9383148c5588ba29` | sharp pain in the belly | no | 1 |
| `feat_082c8ca10d0dcda4` | sweating | `feat_bdf5241bd01f14de` | sweating much more than usual | no | 1 |
| `feat_46c52e97a180cd60` | swollen arms or legs | `feat_6cb68e1b0aca19c9` | swelling in the arms or legs | no | 1 |
| `feat_65519f34f779460b` | swollen glands (lymph nodes) | `feat_90b51ca9644b6125` | swollen glands (lymph nodes) | no | 1 |
| `feat_3c388fd6a93375c6` | swollen legs | `feat_6cb68e1b0aca19c9` | swelling in the arms or legs | no | 1 |
| `feat_7422bc3f00713f37` | throwing up after coughing | `feat_866ab33b8463db1b` | a cough | no | 1 |
| `feat_08776c52f04facce` | trouble swallowing | `feat_56690981e533f44b` | trouble swallowing | no | 1 |
| `feat_bcf8baf0ad198538` | unintended weight loss in the last 3 months | `feat_ec261491485cad33` | losing weight | no | 1 |
| `feat_0528e235d8f52b07` | watery eyes | `feat_7a5163b8fa8d6ef3` | watery eyes | no | 1 |
| `feat_10376ebb405bd60d` | wheezing breathing in, or noisy breathing after coughing | `feat_866ab33b8463db1b` | a cough | no | 1 |
| `feat_053eedb506554e33` | whooping cough | `feat_866ab33b8463db1b` | a cough | no | 1 |
| `feat_05b1114e6f13d7ce` | yellowing of the eyes | `feat_3630688f5fa379f7` | yellowing of the skin or eyes | no | 1 |
| `feat_049192408661d95d` | COPD flare-ups in the past year | `feat_208dd5aa769a7b15` | having COPD, a long-term lung disease | no | 0 |
| `feat_366e4157bcbb80e2` | Have you had any vaginal discharge? | `feat_9047a58890530123` | vaginal discharge | no | 0 |
| `feat_7d713cd33271728a` | a blood clot | `feat_f0c7580ca3fe459f` | light red blood or clots in stool | no | 0 |
| `feat_887ec19d50eb50ec` | a burning feeling | `feat_9a7b043e02df1977` | burning when peeing | no | 0 |
| `feat_887ec19d50eb50ec` | a burning feeling | `feat_c15d3f9ea4d06aec` | burning feeling when peeing | no | 0 |
| `feat_887ec19d50eb50ec` | a burning feeling | `feat_ebc0dd22f9d49fca` | a burning feeling around the anus | no | 0 |
| `feat_0c52ced788a30210` | a cough | `feat_10376ebb405bd60d` | wheezing breathing in, or noisy breathing after coughing | no | 0 |
| `feat_0c52ced788a30210` | a cough | `feat_7422bc3f00713f37` | throwing up after coughing | no | 0 |
| `feat_0c52ced788a30210` | a cough | `feat_9c730171a4df8223` | pus in coughed-up mucus | no | 0 |
| `feat_0c52ced788a30210` | a cough | `feat_a25ee645a72fbf89` | worse with coughing, lifting, or straining on toilet | no | 0 |
| `feat_0c52ced788a30210` | a cough | `feat_abc75b3c1a50dc75` | intense coughing fits | no | 0 |
| `feat_0c52ced788a30210` | a cough | `feat_b86693cd2f049f97` | coughing up slimy, mucus-like phlegm | no | 0 |
| `feat_866ab33b8463db1b` | a cough | `feat_9c730171a4df8223` | pus in coughed-up mucus | no | 0 |
| `feat_866ab33b8463db1b` | a cough | `feat_a25ee645a72fbf89` | worse with coughing, lifting, or straining on toilet | no | 0 |
| `feat_16bdb2288aefc234` | a family history of illness | `feat_cb89173b4a28ec83` | feeling ill | no | 0 |
| `feat_d0abd76924dc0cc8` | a problem with poor blood circulation | `feat_d127828810522efb` | poor blood circulation | no | 0 |
| `feat_4f6f064362e732b6` | a rash | `feat_76ea80adb310c9ad` | sore, spot or rash on the eyelid | no | 0 |
| `feat_4f6f064362e732b6` | a rash | `feat_868701782c471350` | the color of the rash | no | 0 |
| `feat_4f6f064362e732b6` | a rash | `feat_90f1d2eed781142a` | how strong the pain from the rash is | no | 0 |
| `feat_4f6f064362e732b6` | a rash | `feat_94bca1558d468fc2` | prickly heat rash | no | 0 |
| `feat_4f6f064362e732b6` | a rash | `feat_df41f7618a8b8bde` | swollen rash | no | 0 |
| `feat_539f559ebf87102b` | a swollen belly | `feat_5caec7dd792f859d` | swollen, stretched-out belly | no | 0 |
| `feat_43b1891a1fb54791` | a swollen eye | `feat_eee7221be949b84a` | optic neuritis (swelling of the eye's nerve) | no | 0 |
| `feat_181404f20b2b1b33` | a swollen, stretched belly | `feat_539f559ebf87102b` | a swollen belly | no | 0 |
| `feat_181404f20b2b1b33` | a swollen, stretched belly | `feat_5caec7dd792f859d` | swollen, stretched-out belly | no | 0 |
| `feat_18b84346a60f4983` | a whistling sound when breathing | `feat_f98a37b459839eb9` | a wheezing sound when breathing out | no | 0 |
| `feat_1ed126821e7635be` | able to poop or pass gas since worsening | `feat_e8cb64bef7c9d11b` | passing gas | no | 0 |
| `feat_046f25c21161632b` | arm cramps or spasms | `feat_4540433f3283010c` | cramps and spasms | no | 0 |
| `feat_046f25c21161632b` | arm cramps or spasms | `feat_913bd193848b5a46` | cramps | no | 0 |
| `feat_7d2d1f9c33872c45` | back stiffness or tightness | `feat_bfe088b730ed7620` | stiff or tight lower back | no | 0 |
| `feat_2a5dbaaa63acfa80` | being underweight | `feat_5f90bb3b8c4eec05` | being underweight or a BMI below 18.5 | no | 0 |
| `feat_561de3c6e9df45ef` | belly feeling bloated or swollen from inside | `feat_8600ff50d9ff7af0` | bloating | no | 0 |
| `feat_561de3c6e9df45ef` | belly feeling bloated or swollen from inside | `feat_eaba6d9eacc773a6` | a bloated belly | no | 0 |
| `feat_6c8bccdf4fe10c84` | belly pain | `feat_6e134261ff731768` | pain low in the belly above the pubic bone | no | 0 |
| `feat_6c8bccdf4fe10c84` | belly pain | `feat_8cee75cc85f96fbf` | pain in the lower belly between the hips | no | 0 |
| `feat_6c8bccdf4fe10c84` | belly pain | `feat_9383148c5588ba29` | sharp pain in the belly | no | 0 |
| `feat_0badc2a131b279a2` | bloated stomach | `feat_561de3c6e9df45ef` | belly feeling bloated or swollen from inside | no | 0 |
| `feat_0badc2a131b279a2` | bloated stomach | `feat_8600ff50d9ff7af0` | bloating | no | 0 |
| `feat_0badc2a131b279a2` | bloated stomach | `feat_eaba6d9eacc773a6` | a bloated belly | no | 0 |
| `feat_2839a2dbdebe982e` | blocked or stuffy sinuses | `feat_76a46512186eeecb` | feeling congested | no | 0 |
| `feat_3a42fefac233a064` | blood clots during periods | `feat_7d713cd33271728a` | a blood clot | no | 0 |
| `feat_0694c1660a60f570` | blood in the stool | `feat_f0c7580ca3fe459f` | light red blood or clots in stool | no | 0 |
| `feat_6fa775fe7869ab7c` | body getting cold | `feat_af87ff5ee01d566e` | feeling cold | no | 0 |
| `feat_6fa775fe7869ab7c` | body getting cold | `feat_e272deecde720ffc` | having a cold | no | 0 |
| `feat_0b01489436e1a0c5` | breathing others' cigarette smoke every day | `feat_2767e30c9c14c496` | smoking cigarettes | no | 0 |
| `feat_90657a90a4466455` | bruising | `feat_94f9e2e5f5bb44ba` | bruising easily | no | 0 |
| `feat_90657a90a4466455` | bruising | `feat_9de92e143484cfd5` | unusual bleeding or bruising related to today's visit | no | 0 |
| `feat_832802ce54af4ce9` | burning eyes | `feat_887ec19d50eb50ec` | a burning feeling | no | 0 |
| `feat_1184dd7c10c2f75a` | burning pain in the belly | `feat_6c8bccdf4fe10c84` | belly pain | no | 0 |
| `feat_1184dd7c10c2f75a` | burning pain in the belly | `feat_887ec19d50eb50ec` | a burning feeling | no | 0 |
| `feat_66fbd26e643ba371` | burning rising from stomach into throat | `feat_887ec19d50eb50ec` | a burning feeling | no | 0 |
| `feat_1bce3b700f26488e` | chest pain | `feat_8e05c05545bb2540` | chest pain even when resting | no | 0 |
| `feat_511c527a3d1dc900` | chills or shivers | `feat_885e0c7acadfe6aa` | shivering | no | 0 |
| `feat_c8d3f75127047466` | close family member with a mental illness | `feat_cb89173b4a28ec83` | feeling ill | no | 0 |
| `feat_9e4b235784a7b98c` | cold hands and feet | `feat_af87ff5ee01d566e` | feeling cold | no | 0 |
| `feat_9e4b235784a7b98c` | cold hands and feet | `feat_e272deecde720ffc` | having a cold | no | 0 |
| `feat_38eb8a20b6e510c8` | cold hands or feet | `feat_6ea426236f62f0bb` | feeling cold | no | 0 |
| `feat_02b77f3df262543b` | contact with someone who had whooping cough | `feat_053eedb506554e33` | whooping cough | no | 0 |
| `feat_02b77f3df262543b` | contact with someone who had whooping cough | `feat_0c52ced788a30210` | a cough | no | 0 |
| `feat_02b77f3df262543b` | contact with someone who had whooping cough | `feat_866ab33b8463db1b` | a cough | no | 0 |
| `feat_4c3c4d8b7903ef36` | coughing up colored or more phlegm than usual | `feat_7944148040fd2265` | coughing up phlegm | no | 0 |
| `feat_4c3c4d8b7903ef36` | coughing up colored or more phlegm than usual | `feat_eb7fce4646e9a649` | having phlegm | no | 0 |
| `feat_7944148040fd2265` | coughing up phlegm | `feat_eb7fce4646e9a649` | having phlegm | no | 0 |
| `feat_2badc1170fa3649c` | coughing up rust-coloured phlegm | `feat_7944148040fd2265` | coughing up phlegm | no | 0 |
| `feat_2badc1170fa3649c` | coughing up rust-coloured phlegm | `feat_eb7fce4646e9a649` | having phlegm | no | 0 |
| `feat_b86693cd2f049f97` | coughing up slimy, mucus-like phlegm | `feat_eb7fce4646e9a649` | having phlegm | no | 0 |
| `feat_1181b6873e685ead` | coughing with mucus | `feat_9c730171a4df8223` | pus in coughed-up mucus | no | 0 |
| `feat_1181b6873e685ead` | coughing with mucus | `feat_b86693cd2f049f97` | coughing up slimy, mucus-like phlegm | no | 0 |
| `feat_913bd193848b5a46` | cramps | `feat_9478c3dd05a5cfe3` | hand or finger cramps or spasms | no | 0 |
| `feat_913bd193848b5a46` | cramps | `feat_abdfc27379e61da6` | shoulder cramps or spasms | no | 0 |
| `feat_913bd193848b5a46` | cramps | `feat_b9de36c7b4b063e5` | cramps or spasms in the knee | no | 0 |
| `feat_913bd193848b5a46` | cramps | `feat_bc8420f8df1386a5` | neck cramps or spasms | no | 0 |
| `feat_913bd193848b5a46` | cramps | `feat_d82823ed464510fe` | elbow cramps or spasms | no | 0 |
| `feat_913bd193848b5a46` | cramps | `feat_edddbed949555f64` | cramps or spasms in the foot or toes | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_62cd249c339cd1f5` | muscle cramps, tightening or spasms | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_68ec44d528457e1c` | low back cramps or spasms | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_913bd193848b5a46` | cramps | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_9478c3dd05a5cfe3` | hand or finger cramps or spasms | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_abdfc27379e61da6` | shoulder cramps or spasms | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_b9de36c7b4b063e5` | cramps or spasms in the knee | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_bc8420f8df1386a5` | neck cramps or spasms | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_c526e576c52bfbe3` | leg cramps or spasms | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_d82823ed464510fe` | elbow cramps or spasms | no | 0 |
| `feat_4540433f3283010c` | cramps and spasms | `feat_edddbed949555f64` | cramps or spasms in the foot or toes | no | 0 |
| `feat_26b76804d74a6d49` | cramps or spasms in the back | `feat_4540433f3283010c` | cramps and spasms | no | 0 |
| `feat_26b76804d74a6d49` | cramps or spasms in the back | `feat_68ec44d528457e1c` | low back cramps or spasms | no | 0 |
| `feat_26b76804d74a6d49` | cramps or spasms in the back | `feat_913bd193848b5a46` | cramps | no | 0 |
| `feat_6c5a5ce6122e011c` | dark poo | `feat_fa6f04808314259a` | pale poo and dark pee | no | 0 |
| `feat_27994a84728b0b26` | dark urine | `feat_fa6f04808314259a` | pale poo and dark pee | no | 0 |
| `feat_4f33c9001bf5046e` | diaper rash | `feat_4f6f064362e732b6` | a rash | no | 0 |
| `feat_2c287dc51f8e6ae4` | diarrhea or more frequent bowel movements | `feat_e854059ec21a3914` | diarrhea | no | 0 |
| `feat_c67dfdc32b48160d` | dry lips | `feat_fe3a2fc834de847f` | dry and tingling lips | no | 0 |
| `feat_c4b281a315191251` | dry skin | `feat_e280fb5e06925b7e` | dry, peeling, scaly or rough skin | no | 0 |
| `feat_9f7d273781c0f8c6` | enlarged liver and spleen | `feat_bee9c345fffc5aea` | a larger than normal liver | no | 0 |
| `feat_52d904a53d76e538` | eye burns or stings | `feat_887ec19d50eb50ec` | a burning feeling | no | 0 |
| `feat_3db1fa92a3cbe852` | fast breathing | `feat_b105a962ed12e68a` | breathing fast | no | 0 |
| `feat_1a180c53f2f99bb8` | feeling anxious and nervous | `feat_9d6de07c3da8cb04` | feeling anxious | no | 0 |
| `feat_17f7294edde28132` | feeling anxious or worried | `feat_9d6de07c3da8cb04` | feeling anxious | no | 0 |
| `feat_6ea426236f62f0bb` | feeling cold | `feat_6fa775fe7869ab7c` | body getting cold | no | 0 |
| `feat_6ea426236f62f0bb` | feeling cold | `feat_94b95b1477d14160` | being unusually sensitive to cold | no | 0 |
| `feat_6ea426236f62f0bb` | feeling cold | `feat_9e4b235784a7b98c` | cold hands and feet | no | 0 |
| `feat_6ea426236f62f0bb` | feeling cold | `feat_af87ff5ee01d566e` | feeling cold | no | 0 |
| `feat_6ea426236f62f0bb` | feeling cold | `feat_e272deecde720ffc` | having a cold | no | 0 |
| `feat_af87ff5ee01d566e` | feeling cold | `feat_e272deecde720ffc` | having a cold | no | 0 |
| `feat_6be86b723c44550a` | feeling confused or disoriented lately | `feat_feba6db2bf4f3885` | feeling confused | no | 0 |
| `feat_76a46512186eeecb` | feeling congested | `feat_8eaf328b32cf404a` | chest congestion | no | 0 |
| `feat_621789d6044ccb28` | feeling hot | `feat_644160642899bee7` | hot flashes | no | 0 |
| `feat_25ebf72c212a4685` | feeling hot and cold | `feat_621789d6044ccb28` | feeling hot | no | 0 |
| `feat_25ebf72c212a4685` | feeling hot and cold | `feat_6ea426236f62f0bb` | feeling cold | no | 0 |
| `feat_25ebf72c212a4685` | feeling hot and cold | `feat_af87ff5ee01d566e` | feeling cold | no | 0 |
| `feat_25ebf72c212a4685` | feeling hot and cold | `feat_e272deecde720ffc` | having a cold | no | 0 |
| `feat_cf0bc4007654f7c8` | feeling hungry more than usual | `feat_f3396aa3756dc65e` | feeling hungry much more than usual | no | 0 |
| `feat_0353362fa45177fe` | feeling hungry much more than usual | `feat_cf0bc4007654f7c8` | feeling hungry more than usual | no | 0 |
| `feat_82a6af03624a66e6` | feeling hungry much more than usual | `feat_f3396aa3756dc65e` | feeling hungry much more than usual | no | 0 |
| `feat_7171d610908ab40c` | feeling low | `feat_9a31228f86fad702` | weakness in the lower back | no | 0 |
| `feat_7171d610908ab40c` | feeling low | `feat_9a83bc12a0cf49f2` | feeling poorly about yourself | no | 0 |
| `feat_7171d610908ab40c` | feeling low | `feat_bfe088b730ed7620` | stiff or tight lower back | no | 0 |
| `feat_7171d610908ab40c` | feeling low | `feat_d257e16e6b419567` | swelling in the lower back | no | 0 |
| `feat_7171d610908ab40c` | feeling low | `feat_f88546470cc01417` | pressure low in the belly between the hips | no | 0 |
| `feat_6a2477fdda85e095` | feeling much more thirsty than usual | `feat_70b18d5bdad8e3f7` | feeling thirsty | no | 0 |
| `feat_1e44a1c45388c81c` | fever | `feat_717b5ca5ce571d1b` | close family with allergies, hay fever or eczema | no | 0 |
| `feat_54111f786f86cd0e` | getting annoyed or cranky easily | `feat_abb26869fb8acb5a` | feeling tense or irritable before your period | no | 0 |
| `feat_208dd5aa769a7b15` | having COPD, a long-term lung disease | `feat_2111eec54a3817fa` | having severe COPD, a long-term lung disease | no | 0 |
| `feat_3a58ca6f12499a91` | having HIV | `feat_586febdc1e46571b` | sex with an HIV-positive partner, past year | no | 0 |
| `feat_480aff82c073bc5b` | having a cold in the last 2 weeks | `feat_6ea426236f62f0bb` | feeling cold | no | 0 |
| `feat_480aff82c073bc5b` | having a cold in the last 2 weeks | `feat_af87ff5ee01d566e` | feeling cold | no | 0 |
| `feat_480aff82c073bc5b` | having a cold in the last 2 weeks | `feat_e272deecde720ffc` | having a cold | no | 0 |
| `feat_56ef35df9bbedc48` | hearing loss | `feat_b2c553953e06a99f` | hearing loss that started early in life | no | 0 |
| `feat_6b78ffaf1ff3a785` | hoarse voice | `feat_70f0e6ca744619c9` | voice becoming deeper, softer or hoarse | no | 0 |
| `feat_44058802466339a2` | itching | `feat_8d4037ccb7a6d1cd` | severe itching in one or both eyes | no | 0 |
| `feat_44058802466339a2` | itching | `feat_ab9bd48fdf5ce8e0` | itching on the inside | no | 0 |
| `feat_44058802466339a2` | itching | `feat_adc3285bac9cc59c` | itching of the anus | no | 0 |
| `feat_44058802466339a2` | itching | `feat_b1511bcdaa7a911e` | itchy skin | no | 0 |
| `feat_44058802466339a2` | itching | `feat_fa27bb916bde14ad` | how bad the itching is | no | 0 |
| `feat_1be3b8d4493d8955` | itching in the vagina | `feat_44058802466339a2` | itching | no | 0 |
| `feat_1be3b8d4493d8955` | itching in the vagina | `feat_ab9bd48fdf5ce8e0` | itching on the inside | no | 0 |
| `feat_ab9bd48fdf5ce8e0` | itching on the inside | `feat_adc3285bac9cc59c` | itching of the anus | no | 0 |
| `feat_ab9bd48fdf5ce8e0` | itching on the inside | `feat_b1511bcdaa7a911e` | itchy skin | no | 0 |
| `feat_ab9bd48fdf5ce8e0` | itching on the inside | `feat_fa27bb916bde14ad` | how bad the itching is | no | 0 |
| `feat_4387d795a88275e6` | itchy scrotum | `feat_44058802466339a2` | itching | no | 0 |
| `feat_4387d795a88275e6` | itchy scrotum | `feat_ab9bd48fdf5ce8e0` | itching on the inside | no | 0 |
| `feat_04eaf98b6844b079` | less appetite | `feat_9af0fe64aef80c15` | less appetite or getting full faster recently | no | 0 |
| `feat_f0c7580ca3fe459f` | light red blood or clots in stool | `feat_ffa5f05e151cbf3f` | blood in your poop | no | 0 |
| `feat_2a9fd03c9a254cc2` | long-lasting anxiety | `feat_ab0231f72dd9f078` | anxiety | no | 0 |
| `feat_08fcc85254346021` | losing weight without trying | `feat_dfb0cd82bee8a628` | losing weight without trying or losing appetite | no | 0 |
| `feat_dfb0cd82bee8a628` | losing weight without trying or losing appetite | `feat_ec261491485cad33` | losing weight | no | 0 |
| `feat_85d6aeebc7a610e1` | loss of appetite | `feat_9af0fe64aef80c15` | less appetite or getting full faster recently | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_56ef35df9bbedc48` | hearing loss | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_85d6aeebc7a610e1` | loss of appetite | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_942a72e65f41bd92` | hair loss in patches | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_9af0fe64aef80c15` | less appetite or getting full faster recently | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_b2c553953e06a99f` | hearing loss that started early in life | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_bcf8baf0ad198538` | unintended weight loss in the last 3 months | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_e341a637df29b93a` | recent weight loss | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_ec261491485cad33` | losing weight | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_f01c9b414383a943` | loss of balance | no | 0 |
| `feat_43f600767b66a8dd` | loss of feeling | `feat_f6e5d7bed4fceba3` | losing interest in sex | no | 0 |
| `feat_3b7d9795dc875c12` | loss of smell and taste | `feat_43f600767b66a8dd` | loss of feeling | no | 0 |
| `feat_3b7d9795dc875c12` | loss of smell and taste | `feat_f9e8109516ae1e24` | loss of smell | no | 0 |
| `feat_1bfcf2ec14c47d5d` | loss of taste | `feat_3b7d9795dc875c12` | loss of smell and taste | no | 0 |
| `feat_68ec44d528457e1c` | low back cramps or spasms | `feat_7171d610908ab40c` | feeling low | no | 0 |
| `feat_68ec44d528457e1c` | low back cramps or spasms | `feat_913bd193848b5a46` | cramps | no | 0 |
| `feat_26ef5836a5f21245` | migraine symptoms | `feat_4997545230c8a6fa` | past migraine or migraines in your family | no | 0 |
| `feat_39623e54d8041d71` | moles on the skin | `feat_f1f61b659cf9090e` | a mole changing in size or color | no | 0 |
| `feat_e2f5f91cc05d680e` | mucus in the throat | `feat_f3752f9c2e61129c` | mucus draining down the throat | no | 0 |
| `feat_905c81f77f55a645` | muscle cramps | `feat_913bd193848b5a46` | cramps | no | 0 |
| `feat_62cd249c339cd1f5` | muscle cramps, tightening or spasms | `feat_905c81f77f55a645` | muscle cramps | no | 0 |
| `feat_62cd249c339cd1f5` | muscle cramps, tightening or spasms | `feat_913bd193848b5a46` | cramps | no | 0 |
| `feat_13d844bdbaeb6bf3` | muscle weakness worse with tiredness or stress | `feat_4ac8d64478455f2d` | weak muscles | no | 0 |
| `feat_13d844bdbaeb6bf3` | muscle weakness worse with tiredness or stress | `feat_d47020d123713bff` | muscle weakness | no | 0 |
| `feat_1ec9d846b3930ffb` | numbness | `feat_7ed33c0eb2ddfa01` | recent numbness or tingling in limbs and mouth | no | 0 |
| `feat_1ec9d846b3930ffb` | numbness | `feat_bf2b402e812d9914` | numbness, loss of feeling or tingling, now or ever | no | 0 |
| `feat_1ec9d846b3930ffb` | numbness | `feat_f2d4c90747627bf1` | numbness, loss of feeling or tingling in feet | no | 0 |
| `feat_4b781e06461a25e6` | pain in the lower belly | `feat_4efc08c64cf20ab5` | stomach pain | no | 0 |
| `feat_4b781e06461a25e6` | pain in the lower belly | `feat_6c8bccdf4fe10c84` | belly pain | no | 0 |
| `feat_367032e3b388fd44` | pain in the lower body | `feat_c327aafe3e6f15fe` | body pain | no | 0 |
| `feat_151c648e249cd972` | pain in the upper belly | `feat_4efc08c64cf20ab5` | stomach pain | no | 0 |
| `feat_151c648e249cd972` | pain in the upper belly | `feat_6c8bccdf4fe10c84` | belly pain | no | 0 |
| `feat_1d99742c1fc17ab4` | pain linked to the problem you're asking about | `feat_64e70621ba0752ea` | feeling pain somewhere | no | 0 |
| `feat_6e134261ff731768` | pain low in the belly above the pubic bone | `feat_9e93ca65b5385703` | bone pain | no | 0 |
| `feat_1d4ad4a7d4ea004b` | pain that gets worse when moving | `feat_a25ee645a72fbf89` | worse with coughing, lifting, or straining on toilet | no | 0 |
| `feat_638a53a83c43d5c3` | paralysis (being unable to move) | `feat_82c5355f67db7093` | weakness or no movement on one face side | no | 0 |
| `feat_923857e337da9300` | passing a lot of gas | `feat_e8cb64bef7c9d11b` | passing gas | no | 0 |
| `feat_510bd06068706c17` | passing less urine | `feat_7171d610908ab40c` | feeling low | no | 0 |
| `feat_33d054a91b69466c` | past blood clot in a deep vein | `feat_7d713cd33271728a` | a blood clot | no | 0 |
| `feat_53c56ca64bbbb09a` | past diagnosis of depression | `feat_74fd2e753c4e2cd9` | feeling depressed | no | 0 |
| `feat_29e295cbcceff92d` | past diagnosis of obstructive sleep apnea | `feat_4c95ae84257586e0` | pauses in breathing | no | 0 |
| `feat_0149cf00a77ffbb1` | poor balance and clumsy, unsteady movements | `feat_ec5b65b63730cc27` | feeling unsteady | no | 0 |
| `feat_3afe427cdadfdd14` | problems with the kidneys | `feat_e8ea46dc9bcebef3` | known kidney problem that lets protein leak out | no | 0 |
| `feat_1e8765a735dd363b` | recent weight gain | `feat_e5ca9b9e3abc705d` | weight gain | no | 0 |
| `feat_e341a637df29b93a` | recent weight loss | `feat_ec261491485cad33` | losing weight | no | 0 |
| `feat_c52ce4edfdc28c95` | red sore around the nose | `feat_e6479b7c160f77d5` | redness in or around the nose | no | 0 |
| `feat_8d4037ccb7a6d1cd` | severe itching in one or both eyes | `feat_ab9bd48fdf5ce8e0` | itching on the inside | no | 0 |
| `feat_619fd62da6aa2aa8` | signs of raised pressure in liver veins | `feat_97cf39b495a535aa` | hypertension | no | 0 |
| `feat_1bcfa783297685f4` | skin sores, redness or problems linked to this | `feat_6d94a8f1e81480c8` | a sore or unusual patch on the skin | no | 0 |
| `feat_19651ff23a70d769` | sometimes coughing up blood in phlegm | `feat_eb7fce4646e9a649` | having phlegm | no | 0 |
| `feat_24c5afab5b27788b` | sore tongue | `feat_71c1baff8d2fb3b4` | sores or patches on the tongue | no | 0 |
| `feat_2c68047e73744e00` | sores in the mouth | `feat_7ace29cd074b018b` | sores in the mouth | no | 0 |
| `feat_2c68047e73744e00` | sores in the mouth | `feat_b0ecf9abeba57d11` | painful sores in the mouth | no | 0 |
| `feat_7ace29cd074b018b` | sores in the mouth | `feat_b0ecf9abeba57d11` | painful sores in the mouth | no | 0 |
| `feat_03b0ea1955ff8170` | sores on the tongue | `feat_24c5afab5b27788b` | sore tongue | no | 0 |
| `feat_03b0ea1955ff8170` | sores on the tongue | `feat_71c1baff8d2fb3b4` | sores or patches on the tongue | no | 0 |
| `feat_7f72683f07968065` | spinning movements | `feat_e5a559c8ce04fb73` | a spinning feeling | no | 0 |
| `feat_8308d54d3de1ef3b` | stiff or tight neck | `feat_90878ed71c7cfa3e` | stiff neck | no | 0 |
| `feat_4efc08c64cf20ab5` | stomach pain | `feat_6c8bccdf4fe10c84` | belly pain | no | 0 |
| `feat_4efc08c64cf20ab5` | stomach pain | `feat_6e134261ff731768` | pain low in the belly above the pubic bone | no | 0 |
| `feat_4efc08c64cf20ab5` | stomach pain | `feat_8cee75cc85f96fbf` | pain in the lower belly between the hips | no | 0 |
| `feat_831f75f1bc33f14f` | strong pain | `feat_90f1d2eed781142a` | how strong the pain from the rash is | no | 0 |
| `feat_06b1f4dd783ab907` | strong urges to repeat certain actions | `feat_b17c797b6e69745b` | unwanted repeated thoughts and urges to repeat actions | no | 0 |
| `feat_68856764977616af` | stuffy nose or clear runny nose | `feat_76a46512186eeecb` | feeling congested | no | 0 |
| `feat_7871ebd9f94e3967` | sudden trouble opening mouth or jaw pain | `feat_db45072ec395d318` | mouth pain | no | 0 |
| `feat_84ed4008e1e14b70` | swelling on the back | `feat_d257e16e6b419567` | swelling in the lower back | no | 0 |
| `feat_8bb6c4ff862c1c0c` | swollen ankles | `feat_af2a52ebd5d4597c` | ankle swelling | no | 0 |
| `feat_2b3ec10f6a2dab30` | swollen belly | `feat_539f559ebf87102b` | a swollen belly | no | 0 |
| `feat_2b3ec10f6a2dab30` | swollen belly | `feat_561de3c6e9df45ef` | belly feeling bloated or swollen from inside | no | 0 |
| `feat_2b3ec10f6a2dab30` | swollen belly | `feat_5caec7dd792f859d` | swollen, stretched-out belly | no | 0 |
| `feat_2a0269de4b113ad9` | swollen eyelids | `feat_e201ea17a533d7a9` | swollen eyelids | no | 0 |
| `feat_65519f34f779460b` | swollen glands (lymph nodes) | `feat_b5cf6f174cacfdab` | swollen glands (lymph nodes) | no | 0 |
| `feat_65519f34f779460b` | swollen glands (lymph nodes) | `feat_c7390895ba0f0f76` | swollen or painful glands | no | 0 |
| `feat_90b51ca9644b6125` | swollen glands (lymph nodes) | `feat_c7390895ba0f0f76` | swollen or painful glands | no | 0 |
| `feat_b5cf6f174cacfdab` | swollen glands (lymph nodes) | `feat_c7390895ba0f0f76` | swollen or painful glands | no | 0 |
| `feat_3c388fd6a93375c6` | swollen legs | `feat_46c52e97a180cd60` | swollen arms or legs | no | 0 |
| `feat_c629da3c8da3dc80` | throwing up | `feat_db0323a965ed43f8` | feeling sick or like throwing up | no | 0 |
| `feat_7b481f7546757bb0` | tingling | `feat_7ed33c0eb2ddfa01` | recent numbness or tingling in limbs and mouth | no | 0 |
| `feat_7b481f7546757bb0` | tingling | `feat_bf2b402e812d9914` | numbness, loss of feeling or tingling, now or ever | no | 0 |
| `feat_7b481f7546757bb0` | tingling | `feat_f2d4c90747627bf1` | numbness, loss of feeling or tingling in feet | no | 0 |
| `feat_7b481f7546757bb0` | tingling | `feat_fe3a2fc834de847f` | dry and tingling lips | no | 0 |
| `feat_1545f0e4451be968` | tingling in hands and feet | `feat_7b481f7546757bb0` | tingling | no | 0 |
| `feat_1233a39e6499bb50` | trouble saying words clearly or speaking | `feat_b5926ba67bca6d17` | trouble speaking | no | 0 |
| `feat_08776c52f04facce` | trouble swallowing | `feat_662698008d49940d` | trouble, discomfort or blockage when swallowing | no | 0 |
| `feat_56690981e533f44b` | trouble swallowing | `feat_662698008d49940d` | trouble, discomfort or blockage when swallowing | no | 0 |
| `feat_814c3c7b7199a5f2` | unsteady walking | `feat_ec5b65b63730cc27` | feeling unsteady | no | 0 |
| `feat_2f91d957d2f00050` | unwanted thoughts that keep coming back | `feat_b17c797b6e69745b` | unwanted repeated thoughts and urges to repeat actions | no | 0 |
| `feat_133af1a1a2da5e49` | very heavy or very long periods | `feat_da0a9d08335773d0` | long periods | no | 0 |
| `feat_6e99e10fd17e5df6` | weak legs | `feat_9112b889d53ead98` | stiffness and weakness in both legs | no | 0 |
| `feat_6e99e10fd17e5df6` | weak legs | `feat_9409c9b8937953f6` | weakness in the arms or legs | no | 0 |
| `feat_4ac8d64478455f2d` | weak muscles | `feat_a75f1c7a1e407527` | weakness in face muscles and/or eyes | no | 0 |
| `feat_8bb0a024559ec3fe` | weak muscles near the shoulders and hips | `feat_fa582b64e1869d26` | weak shoulders | no | 0 |
| `feat_40a67b4f98fc3e45` | weakness in both arms or both legs | `feat_6e99e10fd17e5df6` | weak legs | no | 0 |
| `feat_40a67b4f98fc3e45` | weakness in both arms or both legs | `feat_9409c9b8937953f6` | weakness in the arms or legs | no | 0 |
| `feat_a75f1c7a1e407527` | weakness in face muscles and/or eyes | `feat_d47020d123713bff` | muscle weakness | no | 0 |
| `feat_9a31228f86fad702` | weakness in the lower back | `feat_eb3bb1b0d44c166d` | weakness in the back | no | 0 |
| `feat_0a46fc9ac61c1f88` | weakness or paralysis in limbs or face | `feat_638a53a83c43d5c3` | paralysis (being unable to move) | no | 0 |
| `feat_10376ebb405bd60d` | wheezing breathing in, or noisy breathing after coughing | `feat_18b84346a60f4983` | a whistling sound when breathing | no | 0 |
| `feat_2458ad51381f8708` | where the swelling is | `feat_ad1bea29b47d0266` | sore, swollen spots where tendons meet bone | no | 0 |
| `feat_053eedb506554e33` | whooping cough | `feat_0c52ced788a30210` | a cough | no | 0 |
| `feat_06176107dee2a7f1` | widespread redness in one or both eyes | `feat_0c8c1d73d1ff5248` | eye redness | no | 0 |
| `feat_06176107dee2a7f1` | widespread redness in one or both eyes | `feat_1e1d17000a20ffb9` | red eyes | no | 0 |
| `feat_3630688f5fa379f7` | yellowing of the skin or eyes | `feat_b012467338011a5f` | yellow skin | no | 0 |
| `feat_3630688f5fa379f7` | yellowing of the skin or eyes | `feat_bf1841402844545e` | yellow eyes | no | 0 |

## Contextual follow-ups: coverage (milestone 4C)

Counted from the wording of the 658 questions (an aid to see coverage; nothing is labelled clinically):

| What the question asks about | Questions | Of them asked after a detail |
|---|---|---|
| onset and duration | 3 | 0 |
| severity | 1 | 1 |
| progression | 2 | 0 |
| location and radiation | 13 | 10 |
| frequency and recurrence | 1 | 0 |
| aggravating and relieving factors | 3 | 0 |
| history and context | 2 | 0 |
| associated symptoms (yes or no) | 644 | 0 |

The detailed questions are opened by these details, none of which any question asks; the reader produces them only
if a person says the source's whole sentence. So the questions they open are never reached:

| Detail that opens them | In the source's words | Asked by a question | Opens |
|---|---|---|---|
| skin sores, redness or problems linked to this | Do you have any lesions, redness or problems on your skin that you believe are related to the condition you are consulting for? | no | What colour are the affected areas of skin?; Is the affected skin peeling, with bits of skin coming off?; How raised above the surrounding skin are the affected areas, answering with a number from 0 to 10 where a higher number means more raised?; Can you tell me in your own words where each affected area of skin is?; How painful are the affected areas of skin, answering with a number from 0 to 10 where a higher number means more pain?; Is the affected area of skin, or any of the areas, larger than 1 cm?; How itchy is it, answering with a number from 0 to 10 where a higher number means more itching? |
| pain linked to the problem you're asking about | Do you have pain somewhere, related to your reason for consulting? | no | How would you describe your pain?; Do you have pain anywhere, and if so, can you tell me in your own words where it is?; How strong is the pain, answering with a number from 0 to 10 where a higher number means stronger pain?; Does the pain spread to another part of your body, and if so, can you tell me in your own words where it goes?; How precisely can you pinpoint where the pain is, answering with a number from 0 to 10 where a higher number means you can pinpoint it more exactly?; How quickly did the pain come on, answering with a number from 0 to 10 where a higher number means it came on faster? |
| swelling in one or more body areas | Do you have swelling in one or more areas of your body? | no | Can you tell me in your own words where the swelling is? |

**Proposed for review, not activated:** (a) ask each of these details with a yes-or-no question in the source's own
words (the sentence above), or (b) a reviewed mapping by which a pain, skin or swelling detail the person reports
opens the questions that follow it. Either adds to what the person is asked, so a reviewer decides. Missing
dimensions (onset, severity, progression and frequency for most symptoms) need new questions from an authoritative
source; none is added without the owner's approval of the source and a clinician's review of the questions.

## What the reviewer decides

For each group: whether its concepts are one (merged through the reviewed merge of items, the identifiers and history
kept), related but different (kept apart), or different. Until then the product screens the twins of urgency signs
alike (E200), asks a question worded exactly alike once and counts concepts shown alike once (E201); it counts
nothing as one that is only possibly alike.
