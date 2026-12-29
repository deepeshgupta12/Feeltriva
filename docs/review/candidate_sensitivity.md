# Urgent outcomes that depend on one condition (E209)

The frozen run `withheld`: 24 consultations ended in an urgent or emergency handoff after at least one follow-up question, each reproduced on the current bundle and code before it was measured. Each condition linking a detail of the case was taken out alone: 5625 consultations run again, nothing sent anywhere. Synthetic cases; an engineering measure, not a clinical one.

**13 of 24 consultations lose or lower their outcome when one condition is taken out (23 condition and consultation pairs).** Taking a condition off what is shown no longer changes the questions (E209); these dependencies are on the conditions' links, which choose the questions.

Two kinds, to be read apart. In 11 pairs the condition taken out is the synthetic person's own condition: the warning sign is one of its details, and once the bundle no longer knows that condition nothing else asks for the sign after what was said. In 1 consultation(s) (3d7d2730b4a1a281) taking out any one of three or more other conditions loses the outcome: the sign is asked because it is the detail most of the leading conditions share, so with one of them gone another detail is chosen at that step and the sign is never asked. That is a fragility of the order of the questions, not a link of the sign to those conditions.

| Consultation | What the person said | Outcome | Without | The person's own condition | Becomes | Warning sign found by |
|---|---|---|---|---|---|---|
| 0ea395efee1f3b91 | I have weight gain. | urgent | Hypercholesterolemia | no | not_assessed | do you have sharp chest pain? |
| 1ae3f979cc46e931 | I have depression and sleepiness. | emergency | Drug poisoning due to medication | yes | not_assessed | are you slurring your words? |
| 25e90f1cdebc171a | I have unusual movements you can't control and shoulder pain. | emergency | Torticollis | yes | not_assessed | do you have swelling in your throat? |
| 2d73e12235cf2e16 | I have abnormal involuntary movements and shoulder pain. | emergency | Torticollis | yes | not_assessed | do you have swelling in your throat? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Asthma | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Chronic kidney disease | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Chronic obstructive pulmonary disease | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Cirrhosis | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Common cold | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Crohn disease | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Dengue fever | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Hyperthyroidism | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Migraine | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Pneumonia | no | not_assessed | are you short of breath? |
| 3d7d2730b4a1a281 | I have poor balance and clumsy, unsteady movements. | urgent | Tuberculosis | yes | not_assessed | are you short of breath? |
| 4f6feb2bcd349743 | I have dizziness. | emergency | Poisoning due to anticonvulsants | yes | not_assessed | do you have trouble speaking? |
| c1d2baddfb54e4fe | I have reduced eyesight. | urgent | Hydatidiform mole | yes | not_assessed | have you had spotting or bleeding during pregnancy? |
| c2260f88d0f2c726 | I have feeling depressed. | emergency | Drug poisoning due to medication | yes | not_assessed | are your lips swollen? |
| c67f36c220f2be8c | I have stomach pain and dizziness. | emergency | Drug reaction | yes | not_assessed | do you have swelling in your throat? |
| d662ee614ceb60f5 | I have weight gain and pain when breathing. | urgent | Hypercholesterolemia | no | not_assessed | do you have sharp chest pain? |
| dcce0b52d3886f39 | I have weak elbow. | urgent | Zenker diverticulum | yes | not_assessed | do you have sharp chest pain? |
| f51cbb3a01380cad | I have feeling depressed and feeling sleepy. | emergency | Drug poisoning due to medication | yes | not_assessed | are you slurring your words? |
| fd16f8f9ed26082d | I have being distracted for a short time. | emergency | Epilepsy | yes | not_assessed | do you have trouble speaking? |
