# The urgency vocabulary: draft for clinical review (milestone 1B)

> `urgency-vocabulary-draft-1`, 2026-12-23 by the engineering assistant (E195); nothing in it is active until a qualified clinician approves it. Every proposed expression is **pending**: none is read by the product until a qualified clinician approves it (decision E195). Written by `python -m feeltriva_clinical.urgency_vocabulary`; it reads only and sends nothing.

- Warning signs: 28, covering every symptom name the 20 rules read (81).
- Recognised today: 194 expressions.
- Proposed: 140 expressions, of which the word matcher misses 129 today and would recognise once approved.
- Approved: 0.

Each proposed expression is approved, amended or rejected by the clinician, with a reason; the decision is recorded with the approver, the date and the release it enters. Unrestricted fuzzy matching is not used: only approved expressions, matched as whole words, will be added.

## Chest pain (rules 1, 13)

- Recognised today: “Do you have chest pain even at rest?”; “burning chest pain”; “burning pain in the chest”; “burning_chest_pain”; “chest pain”; “chest pain during physical effort”; “chest pain even when resting”; “chest pain that worsens when breathing in”; “chest_pain”; “exertional chest pain”; “pleuritic chest pain”; “sharp chest pain”; “sharp_chest_pain”; “symptom_chest_pain”; “symptom_exertional_chest_pain”; “symptom_pleuritic_chest_pain”.
- Proposed (pending): “pain in my chest”; “pain in the middle of my chest”; “my chest hurts”; “chest hurts”; “chest ache”; “aching chest”; “crushing pain in my chest”; “crushing chest pain”; “pain across my chest”.
- Missed today among the proposed: “pain in my chest”; “pain in the middle of my chest”; “my chest hurts”; “chest hurts”; “chest ache”; “aching chest”; “crushing pain in my chest”; “pain across my chest”.
- Not to escalate (examples): “I don't have pain in my chest.” “No pain in my chest.”.
- For the clinician (examples): uncertain “I'm not sure if I have pain in my chest.”; past “I had pain in my chest last year but not now.”; someone else “My father has pain in my chest.”.
- Possible false positives: heartburn described as 'burning in my chest'; a muscle strain 'my chest muscles hurt after the gym'.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Chest pressure or tightness (rules 1, 2, 13)

- Recognised today: “a tight feeling in the chest”; “chest pain with a feeling of pressure”; “chest pain with pressure”; “chest tightness”; “chest_tightness”; “symptom_chest_tightness”.
- Proposed (pending): “pressure on my chest”; “pressure in my chest”; “heavy feeling in my chest”; “heaviness in my chest”; “chest feels heavy”; “chest feels tight”; “tightness in my chest”; “squeezing in my chest”; “weight on my chest”.
- Missed today among the proposed: “pressure on my chest”; “pressure in my chest”; “heavy feeling in my chest”; “heaviness in my chest”; “chest feels heavy”; “chest feels tight”; “tightness in my chest”; “squeezing in my chest”; “weight on my chest”.
- Not to escalate (examples): “I don't have pressure on my chest.” “No pressure on my chest.”.
- For the clinician (examples): uncertain “I'm not sure if I have pressure on my chest.”; past “I had pressure on my chest last year but not now.”; someone else “My father has pressure on my chest.”.
- Possible false positives: 'tight chest' from anxiety or a cold.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Breathlessness or difficulty breathing (rules 1, 2, 5, 8, 9, 14)

- Recognised today: “Are you experiencing shortness of breath or difficulty breathing in a significant way?”; “badly short of breath or struggling to breathe”; “being short of breath”; “breathlessness”; “difficulty breathing”; “difficulty_breathing”; “shortness of breath”; “shortness_of_breath”; “symptom_shortness_of_breath”; “trouble breathing”.
- Proposed (pending): “short of breath”; “out of breath”; “breathless”; “can't breathe”; “cannot breathe”; “hard to breathe”; “difficulty breathing”; “struggling to breathe”; “can't catch my breath”; “gasping for breath”.
- Missed today among the proposed: “short of breath”; “out of breath”; “breathless”; “can't breathe”; “cannot breathe”; “hard to breathe”; “struggling to breathe”; “can't catch my breath”; “gasping for breath”.
- Not to escalate (examples): “I don't have short of breath.” “No short of breath.”.
- For the clinician (examples): uncertain “I'm not sure if I have short of breath.”; past “I had short of breath last year but not now.”; someone else “My father has short of breath.”.
- Possible false positives: 'out of breath' after running, described as usual.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Sweating (rules 1)

- Recognised today: “Have you had significantly increased sweating?”; “sweating”; “sweating much more than usual”.
- Proposed (pending): “sweaty”; “sweating a lot”; “cold sweat”; “drenched in sweat”.
- Missed today among the proposed: “sweaty”; “cold sweat”; “drenched in sweat”.
- Not to escalate (examples): “I don't have sweaty.” “No sweaty.”.
- For the clinician (examples): uncertain “I'm not sure if I have sweaty.”; past “I had sweaty last year but not now.”; someone else “My father has sweaty.”.
- Possible false positives: sweating in hot weather.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Feeling sick or vomiting (rules 1)

- Recognised today: “Are you feeling nauseous or do you feel like vomiting?”; “feeling sick or like throwing up”; “feeling sick to your stomach”; “nausea”; “symptom_nausea”; “symptom_vomiting”; “throwing up”; “vomiting”.
- Proposed (pending): “feel sick”; “nauseous”; “nausea”; “vomiting”; “being sick”; “threw up”.
- Missed today among the proposed: “feel sick”; “nauseous”; “being sick”; “threw up”.
- Not to escalate (examples): “I don't have feel sick.” “No feel sick.”.
- For the clinician (examples): uncertain “I'm not sure if I have feel sick.”; past “I had feel sick last year but not now.”; someone else “My father has feel sick.”.
- Possible false positives: 'feel sick' meaning unwell in general.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Light-headedness or dizziness (rules 1, 12)

- Recognised today: “Do you feel lightheaded and dizzy or do you feel like you are about to faint?”; “Do you feel slightly dizzy or lightheaded?”; “feeling lightheaded, dizzy or about to faint”; “feeling slightly dizzy or lightheaded”.
- Proposed (pending): “dizzy”; “light-headed”; “lightheaded”; “feel faint”; “about to faint”.
- Missed today among the proposed: “dizzy”; “light-headed”; “lightheaded”; “feel faint”; “about to faint”.
- Not to escalate (examples): “I don't have dizzy.” “No dizzy.”.
- For the clinician (examples): uncertain “I'm not sure if I have dizzy.”; past “I had dizzy last year but not now.”; someone else “My father has dizzy.”.
- Possible false positives: dizziness from standing up quickly.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Pain in an arm, the jaw or the neck (rules 1)

- Recognised today: “arm pain”; “arm_pain”; “jaw pain”; “jaw_pain”; “neck pain”; “neck_pain”; “symptom_neck_pain”.
- Proposed (pending): “pain in my arm”; “pain in my left arm”; “pain spreads to my arm”; “pain in my jaw”; “pain in my neck”.
- Missed today among the proposed: “pain in my arm”; “pain in my left arm”; “pain spreads to my arm”; “pain in my jaw”; “pain in my neck”.
- Not to escalate (examples): “I don't have pain in my arm.” “No pain in my arm.”.
- For the clinician (examples): uncertain “I'm not sure if I have pain in my arm.”; past “I had pain in my arm last year but not now.”; someone else “My father has pain in my arm.”.
- Possible false positives: arm pain from an injury.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Choking, suffocating or blue lips (rules 2)

- Recognised today: “Do you feel like you are (or were) choking or suffocating?”; “bluish color of the skin or lips”; “cyanosis”; “feeling like you are choking or suffocating”; “symptom_cyanosis”.
- Proposed (pending): “choking”; “suffocating”; “blue lips”; “lips turning blue”; “grey lips”.
- Missed today among the proposed: “choking”; “suffocating”; “blue lips”; “lips turning blue”; “grey lips”.
- Not to escalate (examples): “I don't have choking.” “No choking.”.
- For the clinician (examples): uncertain “I'm not sure if I have choking.”; past “I had choking last year but not now.”; someone else “My father has choking.”.
- Possible false positives: 'choking' on a cough.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Confusion or changed alertness (rules 2, 7, 11, 19)

- Recognised today: “Have you felt confused or disorientated lately?”; “altered sensorium”; “altered_sensorium”; “changed awareness or alertness”; “confusion symptom”; “feeling confused”; “feeling confused or disoriented lately”; “symptom_confusion_symptom”.
- Proposed (pending): “confused”; “not making sense”; “disoriented”; “drowsy and hard to wake”.
- Missed today among the proposed: “confused”; “not making sense”; “disoriented”; “drowsy and hard to wake”.
- Not to escalate (examples): “I don't have confused.” “No confused.”.
- For the clinician (examples): uncertain “I'm not sure if I have confused.”; past “I had confused last year but not now.”; someone else “My father has confused.”.
- Possible false positives: 'confused' about instructions.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Face drooping or speech trouble (rules 3)

- Recognised today: “Do you have difficulty articulating words/speaking?”; “Have you had weakness or paralysis on one side of the face, which may still be present or completely resolved?”; “drooping of the face”; “facial droop”; “slurred speech”; “slurred_speech”; “slurring words”; “slurring_words”; “speech difficulty”; “symptom_facial_droop”; “symptom_speech_difficulty”; “trouble saying words clearly or speaking”; “trouble speaking”; “weakness or no movement on one face side”.
- Proposed (pending): “face drooping”; “face has dropped”; “one side of my face drooping”; “can't speak properly”; “words are slurred”; “speech is slurred”.
- Missed today among the proposed: “face drooping”; “face has dropped”; “one side of my face drooping”; “can't speak properly”; “words are slurred”; “speech is slurred”.
- Not to escalate (examples): “I don't have face drooping.” “No face drooping.”.
- For the clinician (examples): uncertain “I'm not sure if I have face drooping.”; past “I had face drooping last year but not now.”; someone else “My father has face drooping.”.
- Possible false positives: slurred speech after alcohol.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Weakness or paralysis (rules 3, 5)

- Recognised today: “Did you previously, or do you currently, have any weakness/paralysis in one or more of your limbs or in your face?”; “arm weakness”; “arm_weakness”; “being unable to move your body”; “focal weakness”; “focal_weakness”; “paralysed body”; “paralysis”; “paralysis (being unable to move)”; “symptom_focal_weakness”; “weakness in one part of the body”; “weakness in the arm”; “weakness or paralysis in limbs or face”.
- Proposed (pending): “can't move my arm”; “can't lift my arm”; “one side of my body is weak”; “numb and weak on one side”.
- Missed today among the proposed: “can't move my arm”; “can't lift my arm”; “one side of my body is weak”; “numb and weak on one side”.
- Not to escalate (examples): “I don't have can't move my arm.” “No can't move my arm.”.
- For the clinician (examples): uncertain “I'm not sure if I have can't move my arm.”; past “I had can't move my arm last year but not now.”; someone else “My father has can't move my arm.”.
- Possible false positives: general tiredness described as 'weak'.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Seizure (fit) (rules 4, 5)

- Recognised today: “Have you lost consciousness associated with violent and sustained muscle contractions or had an absence episode?”; “blackouts with violent muscle spasms, or blank spells”; “seizures”; “seizures (fits)”; “seizures symptom”; “sudden uncontrolled electrical disturbances in brain”; “sudden uncontrolled electrical disturbances in the brain”; “symptom_seizures_symptom”.
- Proposed (pending): “seizure”; “a fit”; “having fits”; “convulsions”; “shaking uncontrollably and passed out”.
- Missed today among the proposed: “seizure”; “a fit”; “having fits”; “convulsions”; “shaking uncontrollably and passed out”.
- Not to escalate (examples): “I don't have seizure.” “No seizure.”.
- For the clinician (examples): uncertain “I'm not sure if I have seizure.”; past “I had seizure last year but not now.”; someone else “My father has seizure.”.
- Possible false positives: 'a fit of coughing'.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Loss of consciousness (rules 5, 7, 9, 12, 15)

- Recognised today: “Did you lose consciousness?”; “being in a coma”; “coma”; “fainting”; “loss of consciousness”; “passing out”; “symptom_syncope”; “syncope”.
- Proposed (pending): “passed out”; “fainted”; “blacked out”; “lost consciousness”; “collapsed”; “unconscious”.
- Missed today among the proposed: “passed out”; “fainted”; “blacked out”; “lost consciousness”; “collapsed”; “unconscious”.
- Not to escalate (examples): “I don't have passed out.” “No passed out.”.
- For the clinician (examples): uncertain “I'm not sure if I have passed out.”; past “I had passed out last year but not now.”; someone else “My father has passed out.”.
- Possible false positives: 'passed out' meaning fell asleep.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Fast or irregular heartbeat (rules 5, 8)

- Recognised today: “Do you feel your heart is beating fast (racing), irregularly (missing a beat) or do you feel palpitations?”; “an irregular heartbeat”; “fast heart rate”; “fast heartbeat”; “fast_heart_rate”; “feeling your heart pounding, racing or fluttering”; “heart racing, skipping beats, or pounding”; “irregular heartbeat”; “irregular_heartbeat”; “palpitations”; “symptom_palpitations”.
- Proposed (pending): “heart racing”; “heart pounding”; “palpitations”; “heart skipping beats”; “heart beating fast”.
- Missed today among the proposed: “heart racing”; “heart pounding”; “heart skipping beats”; “heart beating fast”.
- Not to escalate (examples): “I don't have heart racing.” “No heart racing.”.
- For the clinician (examples): uncertain “I'm not sure if I have heart racing.”; past “I had heart racing last year but not now.”; someone else “My father has heart racing.”.
- Possible false positives: heart racing after coffee or exercise.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Heavy bleeding (rules 6)

- Recognised today: “bleeding that takes long to stop”; “bleeding too much”; “excessive bleeding”; “prolonged bleeding”; “symptom_prolonged_bleeding”.
- Proposed (pending): “bleeding heavily”; “bleeding a lot”; “won't stop bleeding”; “can't stop the bleeding”.
- Missed today among the proposed: “bleeding heavily”; “bleeding a lot”; “won't stop bleeding”; “can't stop the bleeding”.
- Not to escalate (examples): “I don't have bleeding heavily.” “No bleeding heavily.”.
- For the clinician (examples): uncertain “I'm not sure if I have bleeding heavily.”; past “I had bleeding heavily last year but not now.”; someone else “My father has bleeding heavily.”.
- Possible false positives: heavy periods described as 'bleeding a lot'.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Vomiting blood (rules 7, 16)

- Recognised today: “Have you recently thrown up blood or something resembling coffee beans?”; “recently throwing up blood or coffee-bean-like bits”; “vomiting blood”; “vomiting_blood”.
- Proposed (pending): “throwing up blood”; “blood in my vomit”; “vomit looks like coffee grounds”; “sick with blood in it”.
- Missed today among the proposed: “throwing up blood”; “blood in my vomit”; “vomit looks like coffee grounds”; “sick with blood in it”.
- Not to escalate (examples): “I don't have throwing up blood.” “No throwing up blood.”.
- For the clinician (examples): uncertain “I'm not sure if I have throwing up blood.”; past “I had throwing up blood last year but not now.”; someone else “My father has throwing up blood.”.
- Possible false positives: vomiting red food or drink.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Cold, damp, pale skin or fast breathing (rules 7)

- Recognised today: “Is your skin much paler than usual?”; “breathing fast”; “breathing_fast”; “clammy skin”; “cold, damp skin”; “fast breathing”; “rapid breathing”; “skin much paler than usual”; “symptom_clammy_skin”.
- Proposed (pending): “cold and clammy”; “clammy skin”; “very pale”; “breathing very fast”.
- Missed today among the proposed: “cold and clammy”; “very pale”; “breathing very fast”.
- Not to escalate (examples): “I don't have cold and clammy.” “No cold and clammy.”.
- For the clinician (examples): uncertain “I'm not sure if I have cold and clammy.”; past “I had cold and clammy last year but not now.”; someone else “My father has cold and clammy.”.
- Possible false positives: pale from a cold.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Black stools or bleeding in the gut (rules 7, 18)

- Recognised today: “Have you recently had stools that were black (like coal)?”; “black, sticky, tar-like stools”; “bleeding in the digestive system”; “bleeding in the stomach”; “bloody diarrhea”; “diarrhea with blood”; “gi bleeding”; “melena”; “recent black, coal-like poop”; “stomach bleeding”; “stomach_bleeding”; “symptom_gi_bleeding”; “symptom_melena”.
- Proposed (pending): “black stools”; “black poo”; “tarry stools”; “blood in my poo with diarrhoea”; “bloody diarrhoea”.
- Missed today among the proposed: “black stools”; “black poo”; “tarry stools”; “blood in my poo with diarrhoea”; “bloody diarrhoea”.
- Not to escalate (examples): “I don't have black stools.” “No black stools.”.
- For the clinician (examples): uncertain “I'm not sure if I have black stools.”; past “I had black stools last year but not now.”; someone else “My father has black stools.”.
- Possible false positives: black stools from iron tablets.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Coughing up blood (rules 8, 17)

- Recognised today: “blood in sputum”; “blood in the phlegm you cough up”; “blood_in_sputum”; “coughing blood”; “coughing up blood”.
- Proposed (pending): “coughing blood”; “blood when I cough”; “blood in my phlegm”; “blood in my spit”.
- Missed today among the proposed: “blood when I cough”; “blood in my phlegm”; “blood in my spit”.
- Not to escalate (examples): “I don't have coughing blood.” “No coughing blood.”.
- For the clinician (examples): uncertain “I'm not sure if I have coughing blood.”; past “I had coughing blood last year but not now.”; someone else “My father has coughing blood.”.
- Possible false positives: blood from the gums.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Swelling of the lips or throat (rules 9)

- Recognised today: “lip swelling”; “lip_swelling”; “swelling in the throat”; “swollen lips”; “throat swelling”; “throat_swelling”.
- Proposed (pending): “lips are swelling”; “throat is swelling”; “throat closing”; “tongue swelling”.
- Missed today among the proposed: “lips are swelling”; “throat is swelling”; “throat closing”; “tongue swelling”.
- Not to escalate (examples): “I don't have lips are swelling.” “No lips are swelling.”.
- For the clinician (examples): uncertain “I'm not sure if I have lips are swelling.”; past “I had lips are swelling last year but not now.”; someone else “My father has lips are swelling.”.
- Possible false positives: swollen lip after an injury.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## An allergic reaction or exposure (rules 9)

- Recognised today: “Have you been in contact with or ate something that you have an allergy to?”; “allergic reaction”; “allergic_reaction”; “an allergic reaction”; “touching or eating something you're allergic to”.
- Proposed (pending): “allergic reaction”; “ate something I'm allergic to”; “stung by a bee and I'm allergic”.
- Missed today among the proposed: “ate something I'm allergic to”; “stung by a bee and I'm allergic”.
- Not to escalate (examples): “I don't have allergic reaction.” “No allergic reaction.”.
- For the clinician (examples): uncertain “I'm not sure if I have allergic reaction.”; past “I had allergic reaction last year but not now.”; someone else “My father has allergic reaction.”.
- Possible false positives: mild hay fever described as 'allergic'.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Trouble swallowing (rules 9)

- Recognised today: “Do you have difficulty swallowing, or have a feeling of discomfort/blockage when swallowing?”; “dysphagia”; “symptom_dysphagia”; “trouble swallowing”; “trouble, discomfort or blockage when swallowing”.
- Proposed (pending): “can't swallow”; “difficulty swallowing”; “hard to swallow”.
- Missed today among the proposed: “can't swallow”; “hard to swallow”.
- Not to escalate (examples): “I don't have can't swallow.” “No can't swallow.”.
- For the clinician (examples): uncertain “I'm not sure if I have can't swallow.”; past “I had can't swallow last year but not now.”; someone else “My father has can't swallow.”.
- Possible false positives: sore throat making swallowing uncomfortable.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Thoughts of suicide or self-harm (rules 10)

- Recognised today: “suicidal ideation”; “symptom_suicidal_ideation”; “thoughts of ending your own life”.
- Proposed (pending): “want to end my life”; “thinking of killing myself”; “want to die”; “thoughts of suicide”; “suicidal”; “want to hurt myself”; “self-harm”.
- Missed today among the proposed: “want to end my life”; “thinking of killing myself”; “want to die”; “thoughts of suicide”; “suicidal”; “want to hurt myself”; “self-harm”.
- Not to escalate (examples): “I don't have want to end my life.” “No want to end my life.”.
- For the clinician (examples): uncertain “I'm not sure if I have want to end my life.”; past “I had want to end my life last year but not now.”; someone else “My father has want to end my life.”.
- Possible false positives: 'I could die of embarrassment'.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Stiff neck (rules 11)

- Recognised today: “neck stiffness or tightness”; “neck_stiffness_or_tightness”; “stiff neck”; “stiff or tight neck”; “stiff_neck”.
- Proposed (pending): “neck is stiff”; “can't bend my neck”; “neck stiffness”.
- Missed today among the proposed: “neck is stiff”; “can't bend my neck”; “neck stiffness”.
- Not to escalate (examples): “I don't have neck is stiff.” “No neck is stiff.”.
- For the clinician (examples): uncertain “I'm not sure if I have neck is stiff.”; past “I had neck is stiff last year but not now.”; someone else “My father has neck is stiff.”.
- Possible false positives: stiff neck from sleeping badly.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Light hurting the eyes (rules 11)

- Recognised today: “light bothering or hurting the eyes”; “photophobia”; “sensitivity to light”; “symptom_photophobia”.
- Proposed (pending): “light hurts my eyes”; “can't bear the light”; “bright light hurts”; “sensitive to light”.
- Missed today among the proposed: “light hurts my eyes”; “can't bear the light”; “bright light hurts”; “sensitive to light”.
- Not to escalate (examples): “I don't have light hurts my eyes.” “No light hurts my eyes.”.
- For the clinician (examples): uncertain “I'm not sure if I have light hurts my eyes.”; past “I had light hurts my eyes last year but not now.”; someone else “My father has light hurts my eyes.”.
- Possible false positives: glare from a screen.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Headache (rules 11)

- Recognised today: “frontal headache”; “frontal_headache”; “headache”; “headache in the forehead”; “symptom_headache”.
- Proposed (pending): “head hurts”; “my head is pounding”; “pain in my head”; “bad headache”.
- Missed today among the proposed: “head hurts”; “my head is pounding”; “pain in my head”.
- Not to escalate (examples): “I don't have head hurts.” “No head hurts.”.
- For the clinician (examples): uncertain “I'm not sure if I have head hurts.”; past “I had head hurts last year but not now.”; someone else “My father has head hurts.”.
- Possible false positives: a usual tension headache.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## High fever (rules 11)

- Recognised today: “high fever”; “high_fever”.
- Proposed (pending): “high temperature”; “very high temperature”; “burning up”; “temperature of 39”; “temperature of 40”.
- Missed today among the proposed: “high temperature”; “very high temperature”; “burning up”; “temperature of 39”; “temperature of 40”.
- Not to escalate (examples): “I don't have high temperature.” “No high temperature.”.
- For the clinician (examples): uncertain “I'm not sure if I have high temperature.”; past “I had high temperature last year but not now.”; someone else “My father has high temperature.”.
- Possible false positives: 'feverish' without a high temperature.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.

## Bleeding or spotting in pregnancy (rules 12, 20)

- Recognised today: “spotting or bleeding during pregnancy”; “spotting_or_bleeding_during_pregnancy”.
- Proposed (pending): “bleeding and I'm pregnant”; “spotting and I'm pregnant”; “pregnant and bleeding”.
- Missed today among the proposed: “bleeding and I'm pregnant”; “spotting and I'm pregnant”; “pregnant and bleeding”.
- Not to escalate (examples): “I don't have bleeding and I'm pregnant.” “No bleeding and I'm pregnant.”.
- For the clinician (examples): uncertain “I'm not sure if I have bleeding and I'm pregnant.”; past “I had bleeding and I'm pregnant last year but not now.”; someone else “My father has bleeding and I'm pregnant.”.
- Possible false positives: spotting outside pregnancy.
- Decisions: approve, amend or reject each proposed expression; whether past, uncertain or someone else's mentions of this sign should escalate.
