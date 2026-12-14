# PMCM01 presentation: who says what

About 5 minutes in total, about 1 minute per person, 2 slides each.
Speak in your own words. The text below is a guide, not something to read out.

| Slides | Presenter | Notebook | Lab task |
|---|---|---|---|
| 1–4 | [Name 1] | Export (JupyterHub) | 5 |
| 5–6 | Marco | 01 Data preparation | 7, 8 |
| 7–8 | [Name 3] | 02 Data exploration | 6 |
| 9–10 | Grecia | 03 Feature engineering | 9 |
| 11–13 | Sufyan | 04 Model + 05 Evaluation | 10 |

---

## [Name 1]: where the data comes from and what we predict

**Slide 1 (cover)**
> "Hello, we are group [X]. We built a model that looks at one wash cycle of the lab washing machine and says:
> was it normal or abnormal? Each of us presents one step of our code, in the order the data flows."

**Slide 2 (roadmap)**
> "These are our five steps, from the database to the prediction. Each notebook uses the result of the one before."

**Slide 3 (three data sources)**
> "All data is in an InfluxDB database. It has three tables: the machine controller, called the PLC, two values
> per second; two vibration sensors, 200 values per second; and the notes the groups wrote during each run.
> The database only works from the university JupyterHub. So our first notebook runs there: it finds every
> wash cycle (the door is locked while a cycle runs), gives each cycle its note, and saves one file per cycle."

**Slide 4 (labels)**
> "We predict one thing per cycle: normal or abnormal. The correct answer comes from the notes the groups wrote
> while the machine was running, so it is recorded, not guessed.
> We started with 231 cycles. 20 had no note, so no answer. Cycle 45 had notes that contradict each other.
> And 3 cycles stopped while filling with water, so they never washed or spun. That leaves 207 cycles:
> 139 normal and 68 abnormal."

Hand over: *"Now we have the raw files. Marco shows how we clean them."*

---

## Marco: cleaning the data (notebook 01)

**Slide 5 (4.5 s delay)**
> "The drum only shakes when the motor turns. But in our data, the shaking shows up 4.5 seconds after the motor
> starts. The vibration timestamps are simply late, probably because the sensor sends its data in blocks.
> We measured this delay by matching the vibration to the motor signal for every cycle: the typical value is
> 4.5 seconds. So we move all vibration data 4.5 seconds back."

**Slide 6 (four cleaning steps)**
> "We clean the data in four simple steps.
> One: the machine sends its state as one number made of 16 on/off switches: door, water, pump, motor.
> The database stored that number with a wrong minus sign, so the switches could not be read.
> We remove the sign, and then we know exactly when the motor, pump and water were on.
> Two: the sensor also measures gravity, we remove it so only the shaking is left.
> Three: we fix the 4.5-second delay.
> Four: we put both together, so every vibration point knows if the machine was washing or spinning.
> The picture shows it worked: green is washing, orange is spinning, and the colours match the shaking.
> Grey are the parts we don't use: water coming in, the prewash, and the water draining just before the spin."

Hand over: *"Now every vibration point is clean and has its phase. [Name 3] shows what the signals look like."*

---

## [Name 3]: looking at the data (notebook 02)

**Slide 7 (raw vibration)**
> "Here is the raw vibration of four cycles: two normal, two with weights in the drum. In the abnormal ones the
> spin shakes much harder. But we cannot trust the eye alone: the shaking also depends on how firmly the sensor
> was mounted and on the speed setting. So we need numbers and a model."

**Slide 8 (labels per day)**
> "This table is the biggest trap in our data. On some days only abnormal cycles were recorded, on others only
> normal ones, and the sensors were mounted differently each day. A model could learn 'which day' instead of
> 'which fault'. Many groups recorded on different dates, so we also test the model with one whole date left out.
> The results are on slide 12."

Hand over: *"So we need numbers that describe the fault. Grecia shows our features."*

---

## Grecia: features (notebook 03)

**Slide 9 (20 features)**
> "One cycle has about 40,000 measurements per sensor, far too many. So we summarise each cycle with a few
> numbers. We only look at washing and spinning, because the drum moves there and every programme has them.
> For each, and for both sensors, we compute five numbers: how strong the shaking is, how much it changes,
> the biggest swing, how many sudden hits there are, and the main frequency. 2 phases × 2 sensors × 5 = 20 numbers per cycle."

**Slide 10 (two best features)**
> "Two numbers separate normal and abnormal best, and both make physical sense.
> First, the main frequency in the spin: weights in the drum make it shake once per turn, so the frequency drops
> to about 13 Hz, compared with 89 Hz for normal cycles.
> Second, the 'sudden hits' value in the wash: loose weights hit the drum, so it is about 27 instead of 7."

Hand over: *"Single numbers already help. Sufyan combines all 20 in one model."*

---

## Sufyan: model and results (notebooks 04 and 05)

**Slide 11 (Random Forest)**
> "Our model is a Random Forest, as suggested in the lab guide. It is 100 small decision trees that each vote
> 'normal' or 'abnormal', and the majority wins. It needs no tuning, and it shows which numbers it used:
> mostly the spin frequency and the wash shaking from the drum sensor, which fits the physics."

**Slide 12 (results)**
> "To test it fairly, we split the cycles into 5 groups. We train on 4 groups and test on the 5th, five times,
> so every cycle is tested by a model that never saw it.
> Result: 90 % of cycles correct. For comparison, always saying 'normal' would already give 67 %, because most
> cycles are normal. More important: we find 57 of 68 faults, that is 84 %, and only 10 of 139 normal cycles
> get a false alarm, that is 7 %.
> And the day trap: if we hide a whole recording day from training, we still get 86 % right.
> So the model mostly learns the faults, not the day."

**Slide 13 (summary)**
> "To sum up the four questions: we predict normal or abnormal per cycle; we test with 5-fold cross-validation
> against the operators' notes; the model is a Random Forest; and it reaches 90 % accuracy and finds 84 % of faults.
> Limits: 'abnormal' mixes four kinds of faults, the sensor mounting changed between days, and 207 cycles is a
> small dataset. Thank you, we are happy to answer questions."

---

## Questions the prof may ask (short answers)

| Question | Answer |
|---|---|
| Why not only accuracy? | Always saying "normal" already gives 67 %. So we also report recall (84 % of faults found), false alarms (7 %) and F1. |
| Where do the labels come from? | From the notes the groups wrote while each cycle was running. |
| Which cycles did you drop and why? | 20 without a note, cycle 45 with contradicting notes, and 223–225, which stopped while filling. |
| Why only washing and spinning? | The drum moves only there, and every programme has these two phases. |
| What is the 4.5 s delay? | The vibration timestamps are 4.5 s late compared with the machine signals. We measured it by matching the vibration to the motor signal and shifted the data back. |
| What does `& 0xFFFF` do? | The PLC number holds 16 on/off switches. The database stored it as signed, so with the motor switch (bit 15) on it looks negative: −30720 instead of 34816. `& 0xFFFF` keeps only the 16 switches and gives back 34816 (lab guide 5.2.1). |
| Why remove gravity block by block? | The sensor sends blocks of 960 values; about 5 % arrive without gravity. Subtracting each block's average treats both kinds the same. |
| Why Random Forest? | Suggested by the lab guide, works without tuning, and shows which features it uses. |
| What is cross-validation? | Train on 4 of 5 groups of cycles, test on the 5th, five times, so every cycle is tested by a model that never saw it. |
| Does the model just learn the day? | We hide one whole day at a time: 86 % instead of 90 %, so mostly not. |
| What is an AUC of 0.15? | Below 0.5 means the number is lower for abnormal cycles. 0.15 separates as well as 0.85, just the other way round. |
| Did you use data augmentation? | No. 207 real cycles were enough, and copies would leak between training and test. |
