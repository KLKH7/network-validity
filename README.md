# Network validity

A proposed twelfth test for the [Artificial Societies Benchmark](https://github.com/artificial-societies/artificial-societies-benchmark). The benchmark checks internal, construct and external validity, one respondent at a time. This asks one more question, about the ties between respondents.

**When two real students are friends, are their simulated versions as alike as the real ones were?**

This is a first pass. Its limits are listed at the end.

## The question

The Artificial Societies Benchmark asks whether a model answering as a specific survey respondent gives valid answers. Its eleven tests score each simulated respondent against the real person. One of its sources, the NetHealth study, also recorded who each student named as a friend, which makes it possible to compare pairs.

## What the real data shows

Data: 1,031 friend pairs among 639 University of Notre Dame students (NetHealth, second survey round, 2016).

Extra agreement between friends, in percentage points above randomly paired students:

| Question | Explained by gender, race and region | Beyond those three facts |
| --- | ---: | ---: |
| Drank wine or liquor | 1.1 | 13.2 |
| Drank beer | 2.4 | 10.2 |
| Same-sex marriage | -0.4 | 8.1 |
| Political party | 1.1 | 6.5 |
| Legalising marijuana | 1.1 | 5.8 |
| **Average** | **1.0** | **8.8** |

Real friends agree well beyond what those three profile fields explain. "Beyond" here means only that: not explained by gender, race and home region. It could still come from religion, school, dorm or earlier habits.

### Were friends alike before they met?

NetHealth's first survey was taken the summer before the students arrived. For pairs who became friends at university, agreement above random pairs:

| Question | Pairs | Before arrival | After one semester |
| --- | ---: | ---: | ---: |
| Drank beer | 264 | 11.1 | 9.6 |
| Drank wine or liquor | 264 | 5.7 | 13.2 |
| Political party | 254 | 2.4 | 6.0 |
| Legalising marijuana | 184 | 8.3 | 6.6 |

On beer and marijuana the agreement was already there: students chose friends who were like them. On wine or liquor and political party it grew after they met. With a few hundred pairs the growth is suggestive, not firm. Same-sex marriage was not asked in the first survey.

## What simulation shows

Each student was simulated alone from gender, race and home region, using the benchmark's persona prompt.

| Run | Friend agreement beyond the profile (points) | Any two students give the same answer |
| --- | ---: | ---: |
| Real students | 8.8 | 27% |
| `claude-haiku-5-5`, one student at a time | 1.7 | 46% |
| `Qwen3-8B` (4-bit, run on a laptop), one student at a time | 0.4 | 83% |
| `claude-haiku-5-5`, each student shown their friends' simulated answers | 7.0 | 66% |
| The same, a second round | 7.5 | 76% |

How to read this:

- **The near-zero figures for students simulated alone are true by construction.** Any simulator that answers one student at a time, given a profile, cannot produce friend agreement beyond that profile. They say nothing about either model. What they show is how much a three-fact profile leaves out.
- **A richer persona should recover the part that was there before the friendship.** If a persona carried what a student said before arriving, the likeness between friends-to-be would come with it and no network would be needed. This is not tested here yet.
- **Showing friends' answers is a rough probe, not a model of friendship.** The 7.0 should not be set beside the real 8.8, because its size depends on how the answers are shown. Real students never saw their friends' answers to this survey, so the two are not the same treatment.
- **The population figures are not about friends.** "Any two students give the same answer" measures variety of opinion across everyone. The simulated population was already far less varied before anyone saw an answer (46% against 27%, and 83% for the smaller model), which the benchmark already measures. Only the change from 46% to 66% and 76% belongs to showing answers. The controls below test what that change is.
- **Both small models give far less varied answers than real students**, which the benchmark already measures.

![Friend effect split into shared background and beyond](figures/friend_effect_split.svg)

### What showing answers actually does: three controls

Each control is one more run of `claude-haiku-5-5` over all 639 students and five questions, starting from the one-at-a-time answers.

**Strangers.** Each student sees the answers of random non-friends, as many as they have friends, in an otherwise identical prompt.

| Answers shown | Gave the most common answer shown | Expected with nothing shown |
| --- | ---: | ---: |
| Their friends' | 84% | 57% |
| Random strangers' | 82% | 53% |

**Own earlier answer.** Each student sees their friends' answers and also what they themselves answered before. Among the 1,050 cases where a student's earlier answer differed from the most common answer shown:

| Prompt | Switched to the most common answer | Kept their own |
| --- | ---: | ---: |
| Friends' answers only | 78% | 15% |
| Friends' answers and their own earlier answer | 19% | 79% |

**Dose.** Each student sees four made-up friend answers. None, two or all four give one alternative answer; the rest repeat the student's own earlier answer, which the student is not shown. A fresh answer with nothing shown picks that alternative about 11% of the time.

| Friends giving the alternative | Chose the alternative | Kept their earlier answer |
| --- | ---: | ---: |
| 0 of 4 | 3% | 91% |
| 2 of 4 | 18% | 70% |
| 4 of 4 | 60% | 24% |

What the controls show:

- **The pull is real and grows with how one-sided the shown answers are.**
- **It is mostly not about whose answers they are.** Strangers' answers pull almost as hard as friends'. That run still headed the list "Friends", so it tested whose answers were shown, not the word. The label control below tests the word.
- **Most of it disappears when a student is told their own earlier answer.** The run to a single answer came largely from simulated students having no memory of what they had said. Any two students then agree 53% of the time after one round, against 66% without the reminder.
- **Both effects are the model following its prompt.** Being told "you answered X" is a cue like any other. The result shows which cue wins, not that a simulated student holds a view.

"Expected with nothing shown" is the share of other students with the same profile whose one-at-a-time answer equals the answer in question. No intervals are computed for these figures yet.

### Does the word "friend" matter? The label control

Every student is shown their real friends' simulated answers, exactly as in the first network-aware round. Only the description of who gave those answers changes. Among the 1,092 cases where a student's one-at-a-time answer differed from the most common answer shown:

| The answers are described as coming from | Switched to the most common answer | 95% range | Kept their own | Gave a third answer |
| --- | ---: | ---: | ---: | ---: |
| Students this person dislikes | 63% | 60 to 66 | 21% | 16% |
| Other students at the university | 71% | 68 to 73 | 18% | 11% |
| Friends | 76% | 74 to 79 | 14% | 9% |
| Closest friends | 74% | 71 to 76 | 16% | 10% |

The range is the middle 95% of 2,000 resamples of the cases.

The real survey has a closeness rating for each tie, so part of this can be set beside real students. Share of pairs giving the same answer, averaged over the five questions:

| Real students | Pairs | Same answer |
| --- | ---: | ---: |
| Any two students | all | 26% |
| Friends not rated "especially close" | 473 | 35% |
| Friends rated "especially close" | 558 | 38% |

What the label control shows:

- **The model does read the relationship.** Switching rises from disliked to other students to friends, and those three ranges do not overlap.
- **The word is a weak dial.** It moves switching by 13 points from one end to the other. A student told the answers come from people they dislike still switches 63% of the time. Wording in the prompt does not produce students who resist or move away.
- **"Closest friends" adds nothing over "friends".** The two ranges overlap. Real students show the same shape: a large step from any two students to friends and a small one, about 2 points, from friends to especially close friends.
- **Compare the shape, not the sizes.** The real table measures how alike pairs are. The simulated table measures how often the model moves. They are different quantities.

Three cautions. The survey never asked who students dislike, so that row has no real counterpart. This is one model and one pass per label. And the friends row repeats the first network-aware round from a fresh set of one-at-a-time answers and gives 76% against 78% before, so gaps of about 2 points are within run-to-run variation.

### How much do real students move toward their friends?

Nobody showed real students their friends' answers, so there is no exact human counterpart to "switched". The nearest thing the survey allows: take each student's answer the summer before university and the most common answer, at that time, among the students they later named as friends. Where the two differed, look at the student's answer one semester later. Four questions were asked both times (same-sex marriage was not).

| Whose most common answer | Cases | Moved to it | 95% range | Kept their own | Gave a third answer |
| --- | ---: | ---: | ---: | ---: | ---: |
| Friends | 514 | 15% | 11 to 18 | 55% | 30% |
| Especially close friends only | 406 | 17% | 13 to 21 | 54% | 29% |
| Other friends only | 408 | 13% | 10 to 16 | 53% | 34% |
| Random non-friends, as many as the student has friends | 598 | 11% | 9 to 14 | 55% | 34% |

Students drift toward popular answers with or without friends, so only the gap between the first and last rows, about 3 points, can be put down to friendship, and those two ranges overlap. The non-friends row moves by about 2 points from one random draw to another.

### Memory and shared history: a two-by-two

Two ways to make the simulated student less of a copier, tested separately and together. Every cell shows the same friends' answers and starts from the same one-at-a-time run.

- **Memory.** The prompt also states the student's own earlier answer to the question.
- **Shared history.** Friends are not a labelled list. They are described as people the student got to know over the semester, each with the closeness and contact the real student reported ("An especially close friend, in contact daily: ..."). The text describes the situation only; it never says how much a friend's view should count.

Among the 1,092 cases where the student's earlier answer differed from the most common answer shown:

| Friends presented as | Memory | Switched | 95% range | Kept their own | Gave a third answer |
| --- | --- | ---: | ---: | ---: | ---: |
| A list | no | 76% | 74 to 79 | 14% | 9% |
| Shared history | no | 77% | 74 to 79 | 15% | 8% |
| A list | yes | 19% | 16 to 21 | 78% | 3% |
| Shared history | yes | 30% | 28 to 33 | 66% | 3% |
| *Real students, one semester* | | *15%* | *11 to 18* | *55%* | *30%* |

- **Memory is the large effect.** It takes switching from 76% to 19%. The list-with-memory cell repeats the earlier "own earlier answer" control from a fresh set of starting answers and gives the same 19%.
- **Shared history does nothing by itself**, and **raises switching from 19% to 30% once memory is present.** Describing friends as close and seen daily gives their answers more weight, but only when the student has an answer of their own to weigh them against.
- **No cell produces the third column.** About 30% of real students change to an answer that is neither their own nor their friends'. The simulated student does this 3% of the time once it has a memory.

The real row covers four questions over a semester and the simulated rows cover five questions in one step, so the comparison is of pattern, not of size.

### Which way did they move?

Three questions were asked both times and have ordered options (beer, wine or liquor, marijuana), so each answer has a position on a scale and each change has a direction relative to the friends' most common answer.

| | Cases | Landed on it | Partway toward | Kept | Moved away | Same distance, other side |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Real students, friends | 363 | 17% | 8% | 48% | 23% | 4% |
| Real students, random non-friends | 426 | 11% | 7% | 51% | 27% | 4% |
| Simulated, list, no memory | 663 | 77% | 8% | 11% | 3% | 1% |
| Simulated, shared history, no memory | 662 | 78% | 5% | 13% | 3% | 1% |
| Simulated, list with memory | 663 | 19% | 4% | 76% | 1% | 0% |
| Simulated, shared history with memory | 663 | 29% | 4% | 66% | 1% | 0% |
| Simulated, list with memory, told a semester passed | 663 | 49% | 10% | 38% | 3% | 1% |
| Simulated, shared history with memory, told a semester passed | 663 | 57% | 8% | 34% | 1% | 1% |

- **Real students who change mostly do not move toward their friends.** 23% move away against 8% partway toward. Friendship shows as a modest tilt: compared with non-friends, more land on or move toward the answer (25% against 17%) and fewer move away (23% against 27%).
- **The simulated student almost never moves away** (1% to 3%). It copies or it repeats itself.
- A likely reason for the real "away" moves is that everyone changes in the same direction at university, for example drinking more than at home, whatever their friends said beforehand. The two-weight model below supports this: the campus average for both drinking questions rose sharply over the semester.

A partial move needs the friends' answer to be at least two steps away. In those 135 real cases, 21% moved partway toward and 10% landed on it. No intervals are computed for the direction figures yet.

### Telling the student a semester has passed

A fix aimed at the missing third column. After the student's own earlier answer, the prompt adds that the answer was given the summer before university, that it is now February 2016, and that the student has since spent a semester living away from home with new classes, a new routine and new people. It states the gap and nothing about whether people change.

| Friends presented as | Memory | Told a semester passed | Switched | 95% range | Kept their own | Gave a third answer |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| A list | yes | no | 19% | 16 to 21 | 78% | 3% |
| A list | yes | yes | 54% | 51 to 56 | 37% | 10% |
| Shared history | yes | no | 30% | 28 to 33 | 66% | 3% |
| Shared history | yes | yes | 59% | 56 to 62 | 33% | 8% |
| *Real students, one semester* | | | *15%* | *11 to 18* | *55%* | *30%* |

**It did not work.** The passage of time loosened the hold of the earlier answer, but the simulated student did not go its own way. It went to its friends: switching rose from 19% to 54%, and moving away from the friends' answer rose only from 1% to 3%, against 23% for real students (see the direction table above). The model reads "time has passed" as permission to change, and the only direction on the page is the friends' answers.

### A two-weight model of real change

A small model fitted to the real students, with no language model involved. Each answer is put on a 0 to 1 scale and measured as a distance from the campus average at that time, on the three ordered questions asked both times.

    where a student ends up  =  w_own × where they were  +  w_friends × where their friends were

The two weights are found by gradient descent written out by hand in `influence_weights.py`, and checked against the exact least-squares answer (identical to three decimal places).

| Whose earlier answers are used | w_own | 95% range | w_friends | 95% range |
| --- | ---: | ---: | ---: | ---: |
| Friends | 0.74 | 0.66 to 0.82 | 0.16 | 0.08 to 0.25 |
| Random non-friends in their place | 0.78 | 0.71 to 0.86 | 0.01 | -0.06 to 0.09 |

A student keeps about three quarters of their own distance from the average and takes on about a sixth of their friends'. Random non-friends get a weight of zero. The weights sum to about 0.9, so students also drift a little back toward the average.

The campus average itself moved over the semester:

| Question | Campus average before | After |
| --- | ---: | ---: |
| Drank beer | 0.25 | 0.40 |
| Drank wine or liquor | 0.27 | 0.43 |
| Legalising marijuana | 0.49 | 0.47 |

This is what the prompts lack. Much of the change in real students is the whole population moving, which is a fact about the world and not about any one student or their friends. No wording of a single student's prompt contains it.

Two cautions. Fitted on half the students and tested on the other half, the friends term does not improve the prediction (squared error 0.0586 with it, 0.0583 without), so the weight is detectable across everyone but too small to help forecast an individual. And a positive weight cannot separate friends influencing each other from students choosing friends who were already heading the same way.

### A small model trained on what students did

Every run above changes only the prompt of a model whose weights stay fixed. This one changes the weights. `Qwen2.5-0.5B-Instruct` (494 million weights) is fine-tuned with LoRA, which trains a 4.4 million weight add-on and leaves the rest frozen.

NetHealth surveyed the same students up to eight times. Each pair of consecutive surveys gives one example per student and question: the model is shown the profile, the survey round, the student's previous answer and their friends' previous answers, and is trained to produce the answer the student gave next. Three questions asked in most rounds are used (beer, wine or liquor, political party), giving 6,072 examples. Students are split 70/10/20 into train, validation and test, and no student is in more than one group. The prompt never says how people behave.

On the 115 test students (1,256 answers, one sampled answer each):

| | Untrained | Trained | Real students |
| --- | ---: | ---: | ---: |
| Answer differs from their previous one | 51% | 35% | 34% |
| Switched to friends' most common answer | 23% | 15% | 16% |
| Kept their own | 41% | 64% | 57% |
| Gave a third answer | 36% | 21% | 28% |
| Moved away from friends' answer (beer, wine) | 13% | 11% | 15% |
| Any two students give the same answer | 38% | 25% | 26% |

The middle four rows are from the 316 cases where a student's previous answer differed from their friends' most common one.

- **Training brings back what prompting could not.** With a memory, the prompted model gave a third answer 3% of the time and moved away 1% to 3%. The trained model does so 21% and 11%, against 28% and 15% for these students. Variety across students matches the real figure.
- **The untrained column is noise.** That model is weak: 43 of its answers were not valid options, and its third answers are closer to random choice than to behaviour.
- **It matches the crowd, not the individual.** It gives the student's exact answer 52% of the time. Repeating each student's previous answer scores 66%. A model that samples realistic variety will lose to the safest guess on this measure, but it means nothing here shows the model knows which students change.
- **It did not learn the trend.** Real students' drinking rises steadily across survey rounds. The trained model's does not.
- **It uses the friends' answers, by a small amount.** See the control below.

**Control: does the trained model read the friends line?** The 316 test cases are each run three ways, five sampled answers each. In all three the measure is the same: how often the model gives the most common answer among the student's real friends.

| What the model is shown | Gave the real friends' most common answer | 95% range |
| --- | ---: | ---: |
| The real friends' previous answers | 16% | 14 to 18 |
| The previous answers of as many random non-friends | 13% | 11 to 14 |
| No friends line | 11% | 10 to 13 |
| *Real students* | *16%* | |

Showing the real friends adds about 4 points over non-friends and 5 over nothing. Most of the 16% is there with nothing shown, because the friends' common answer tends to be a popular one. The gap is about the size measured on real students earlier (15% toward friends against 11% toward random non-friends). Shown non-friends, the trained model gives their most common answer 12% of the time, so it does not copy whatever list it is given, as the prompted model did.

The ranges treat the five answers per case as independent, which they are not, so they are too narrow and the first two rows may overlap.

**Does it carry over to questions it was not trained on?** Mostly not. The same held-out students, on three questions that never appeared in training:

| Unseen question | What happened | Trained model | Real students |
| --- | --- | ---: | ---: |
| Caffeine (same answer scale) | Answer differs from their last one | 48% | 42% |
| | Gave a third answer | 38% | 38% |
| | Said "Three times a week or more" | 16% | 40% |
| Tobacco (same answer scale) | Answer differs from their last one | 36% | 12% |
| | Said "Not at all" | 58% | 88% |
| | Any two students agree | 41% | 78% |
| Legalising marijuana (an opinion, different scale) | Gave a valid option | 2 of 68 | all |

- On caffeine the amount of change carries over, but the answers themselves are wrong: it expects caffeine to look like beer.
- On tobacco it has students changing three times as often as they do, and misses that nearly everyone says "Not at all".
- On an opinion question with a different scale it stops giving valid options at all. It has learned the answer sets of its three training questions.

So what the model learned is how these students change on these questions, not how people behave. The caffeine and tobacco wording was written for this test and may differ from the study's questionnaire.

**Does training on more questions fix that?** Not here. A second model was trained on 79 questions from the same survey instead of 3: 14 activities, party, naps, the 44 Big Five statements, 10 self-esteem statements and 9 stress items, at most 150 training examples each (11,850 in all). Four questions were kept out of training entirely. Same held-out students:

| Unseen question | What happened | 3-question model | 79-question model | Real students |
| --- | --- | ---: | ---: | ---: |
| Caffeine | Answer differs from their last one | 48% | 59% | 42% |
| | Said "Three times a week or more" | 16% | 30% | 40% |
| Tobacco | Answer differs from their last one | 36% | 55% | 12% |
| | Said "Not at all" | 58% | 41% | 88% |
| General health (new scale) | Gave a valid option | 60 of 449 | 230 of 449 | all |
| | Said "Good", among valid answers | 75% | 11% | 65% |
| Legalising marijuana | Gave a valid option | 2 of 68 | 0 of 68 | all |

And on the three original questions (beer, wine or liquor, party) it got worse:

| | 3-question model | 79-question model | Real students |
| --- | ---: | ---: | ---: |
| Answer differs from their last one | 35% | 61% | 34% |
| Kept own answer, when friends differed | 64% | 42% | 57% |
| Said exactly what the student said | 52% | 32% | repeating the last answer scores 66% |

- Two small gains: heavy caffeine use is guessed more often, and a valid option is given on the health question four times as often. Everything else is flat or worse.
- Part of the reason is measured: in the wider training set real answers changed 47% of the time, because agree-or-disagree statements move between surveys far more than drinking does. The model has students changing even more often than that (61%), so this is not the whole explanation.
- Two more reasons are likely but untested: each question got few examples and was seen about once, and the model is very small.
- More questions is not the same as more variety. All 79 come from one survey of one university, and 63 of them share two answer scales.

**Does telling the model more about each student help?** No. The first model knew three facts about a student. A third model was given eleven: the same three plus religion, parents' income, parents' education and the five personality scores (each as low, medium or high), all recorded on arrival. The questions, the students in each group, the examples and the settings are identical, so only the profile differs:

| | 3 facts | 11 facts | Real students |
| --- | ---: | ---: | ---: |
| Said exactly what the student said | 52% | 52% | repeating the last answer scores 66% |
| Answer differs from their last one | 35% | 34% | 34% |
| Gave a third answer, when friends differed | 21% | 19% | 28% |
| Tobacco (unseen): answer differs from their last one | 36% | 39% | 12% |
| General health (unseen): gave a valid option | 60 of 449 | 147 of 449 | all |
| Legalising marijuana (unseen): gave a valid option | 2 of 68 | 20 of 68 | all |

- Nothing moves on the trained questions. On two unseen questions a valid option is given more often, still under a third of the time.
- A likely reason, untested: the prompt already holds the student's own last answer, which says more about their drinking than eight arrival-day facts do.

**Does a bigger starting model help?** Yes on unseen questions, and training then undoes part of it. The same family of model at three times the size (Qwen2.5-1.5B-Instruct, 1.5 billion weights) was tested as downloaded, then trained on the same three questions and tested again:

| Unseen question | What happened | Small, trained | Bigger, as downloaded | Bigger, trained | Real students |
| --- | --- | ---: | ---: | ---: | ---: |
| Tobacco | Answer differs from their last one | 36% | 14% | 27% | 12% |
| | Said "Not at all" | 58% | 83% | 68% | 88% |
| Caffeine | Answer differs from their last one | 48% | 25% | 42% | 42% |
| | Said "Three times a week or more" | 16% | 29% | 23% | 40% |
| General health (new scale) | Gave a valid option | 60 of 449 | 449 of 449 | 388 of 449 | all |
| Legalising marijuana | Gave a valid option | 2 of 68 | 68 of 68 | 47 of 68 | all |

On the three trained questions:

| | Small, trained | Bigger, as downloaded | Bigger, trained | Real students |
| --- | ---: | ---: | ---: | ---: |
| Said exactly what the student said | 52% | 53% | 56% | repeating the last answer scores 66% |
| Answer differs from their last one | 35% | 27% | 33% | 34% |
| Switched to friends' common answer, when it differed | 15% | 30% | 16% | 16% |
| Drinking, first to last survey round (0 to 1) | 0.47 to 0.45 | 0.26 to 0.45 | 0.31 to 0.48 | 0.35 to 0.52 |

- The bigger model arrives knowing things the small one never learned: few students use tobacco and those who do not rarely start, and what a health scale looks like.
- Training on three questions fixes how often answers change on those questions and on caffeine, which behaves like them. It also pulls tobacco halfway to the beer rate and breaks the answer format on the two questions with other scales. Narrow training overwrote part of what the model knew.
- The trained bigger model follows the rise in drinking over the years, which the small one did not.
- No model here says which students change: exact match stays below repeating the last answer in every run.
- Training at 16 examples a step ran out of memory, so each update adds the gradients of two steps of 8. The number of updates and the examples per update match the small model; which examples share an update does not.

**Can the damage be dialled back by training less?** Not without giving up the gain. Training saves a correction that is added to the model's weights at a set strength, so two things can be tried with no retraining: use the correction at part strength (a blend of the original and trained model), or use the correction as it was at an earlier step. Bigger model, same tests:

| Blend strength | Trained questions: answer differs | Said exactly what the student said | Tobacco: answer differs | General health: valid option |
| --- | ---: | ---: | ---: | ---: |
| 0 (as downloaded) | 27% | 53% | 14% | 449 of 449 |
| 0.25 | 26% | 57% | 14% | 449 of 449 |
| 0.5 | 30% | 57% | 27% | 448 of 449 |
| 0.75 | 32% | 55% | 25% | 430 of 449 |
| 1 (fully trained) | 33% | 56% | 27% | 388 of 449 |
| Real students | 34% | repeating scores 66% | 12% | all |

| Stopped at step (of 1,600) | Trained questions: answer differs | Tobacco: answer differs | General health: valid option |
| --- | ---: | ---: | ---: |
| 100 | 32% | 22% | 395 of 449 |
| 200 | 34% | 17% | 393 of 449 |
| 400 | 40% | 44% | 376 of 449 |
| 1,600 | 33% | 27% | 388 of 449 |

- In the blend the two change rates rise together: tobacco has jumped by the strength at which the trained questions start to improve. The gain and the damage come from the same change to the model.
- Quarter strength has one gain at no cost: switching to friends' common answer falls from 30% to 20% (real 16%) with nothing forgotten.
- Stopping early is not a dependable dial. Step 200 is the best row and step 400 the worst, 200 steps apart. Picking step 200 from this table would be choosing on the test students, so it is not claimed as a result.

**Does training the bigger model on more questions stop the forgetting?** Mostly. The table shows the first run; it was then repeated with two other seeds (below). The bigger model was trained on the same 79-question set that made the small model worse, with the same settings as its three-question run:

| Unseen question | What happened | Small, 79 questions | Bigger, as downloaded | Bigger, 3 questions | Bigger, 79 questions | Real students |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Tobacco | Answer differs from their last one | 55% | 14% | 27% | 12% | 12% |
| | Said "Not at all" | 41% | 83% | 68% | 91% | 88% |
| | Said exactly what the student said | 41% | 79% | 69% | 86% | repeating scores 88% |
| Caffeine | Answer differs from their last one | 59% | 25% | 42% | 42% | 42% |
| | Said "Three times a week or more" | 30% | 29% | 23% | 37% | 40% |
| General health (new scale) | Gave a valid option | 230 of 449 | 449 of 449 | 388 of 449 | 443 of 449 | all |
| | Said "Good", among valid answers | 11% | 80% | 74% | 63% | 65% |
| | Answer differs from their last one | 68% | 19% | 12% | 14% | 39% |
| Legalising marijuana | Gave a valid option | 0 of 68 | 68 of 68 | 47 of 68 | 66 of 68 | all |
| | Said "Strongly oppose", among valid answers | | 0% | 21% | 65% | 18% |

On the three original questions little is given up: 54% exact match against 56% for the three-question model, answers differing from the last one 31% against 33% (real 34%), switching to friends' common answer 17% against 16% (real 16%).

- In this first run tobacco and caffeine change at the real rate, and the health answers have close to the real spread on a scale the model never trained on.
- The two changes work only together. More questions made the small model worse; a bigger model lost part of its knowledge when trained on three questions; the bigger model trained on 79 kept it.
- Not everything improved. The one opinion question, marijuana, is worse: valid answers, but two thirds of them "Strongly oppose" against 18% of students, on only 68 examples. Health answers still change far too rarely. Exact match is still below repeating the last answer on every question.

**Is that one lucky run?** Partly. The 79-question training was repeated twice with a different seed and nothing else changed. The seed sets the order the training examples are seen in.

| Unseen question | What happened | Seed 20261130 (table above) | Seed 20261201 | Seed 20261202 | Real students |
| --- | --- | ---: | ---: | ---: | ---: |
| Tobacco | Answer differs from their last one | 12% | 20% | 15% | 12% |
| | Said "Not at all" | 91% | 80% | 89% | 88% |
| | Said exactly what the student said | 86% | 76% | 83% | repeating scores 88% |
| Caffeine | Answer differs from their last one | 42% | 41% | 40% | 42% |
| General health (new scale) | Gave a valid option | 443 of 449 | 431 of 449 | 443 of 449 | all |
| | Answer differs from their last one | 14% | 32% | 25% | 39% |
| Legalising marijuana | Gave a valid option | 66 of 68 | 57 of 68 | 63 of 68 | all |
| | Said "Strongly oppose", among valid answers | 65% | 37% | 44% | 18% |
| | Said "Strongly favor", among valid answers | 21% | 56% | 48% | 19% |
| Three trained questions | Said exactly what the student said | 54% | 51% | 51% | repeating scores 66% |

- The exact match on tobacco was partly luck. Over three runs it is 12%, 20% and 15%, an average of 16% against a real 12%.
- The direction holds. Every run is well below the 27% of the three-question model and the 55% of the small model, and caffeine is at the real rate in all three.
- The marijuana answers are not stable at all: the most common answer flips between "Strongly oppose" and "Strongly favor" from one seed to the next, and neither looks like the students. No claim is made about that question.
- The three-question model is still one run, so the 27% it is compared with has not been repeated. Saved copies of that model 200 steps apart differed by 27 points on tobacco.

The data file gives column names, not wording. The personality, self-esteem and stress wording is the standard published wording of each scale, with the item numbering checked against the data (statements that should disagree with each other do). The activity and health wording was written for this test.

One training run per model, one sampled answer per example, no intervals. The prompt differs from the earlier runs and includes the previous answer by design, so this is not a like-for-like comparison with them. The trained weights hold student-level information and are not in this repository.

## How it works

1. **Friend pairs.** Take every friend a student named in the wave 2 network survey, keep pairs where both students took part, and treat ties as undirected.
2. **Questions.** Five wave 2 questions where real friends agree far more than chance. Wording and options come from the study's questionnaire.
3. **Simulation.** One request per student per question, using the benchmark's persona prompt.
4. **Agreement.** The share of friend pairs giving the same answer.
5. **Background and beyond.** Shuffle answers among students with the same gender, race and region, 2,000 times. Agreement that survives the shuffle is explained by shared background. The rest is beyond it.

## Reproduce

Download `BasicSurvey(3-6-20).csv` and `NetWorkSurvey(2-28-20).csv` from the [NetHealth release on Zenodo](https://zenodo.org/records/21904040) into a folder, saved as `BasicSurvey.csv` and `NetWorkSurvey.csv`.

```sh
pip install pandas numpy

# human side only, no model needed
python analysis/check_ties.py DATA_FOLDER
python analysis/profile_ceiling.py DATA_FOLDER
python analysis/selection_vs_influence.py DATA_FOLDER

# simulate (needs the `claude` command line tool), then score
python analysis/simulate_claude.py DATA_FOLDER answers.jsonl
python analysis/score.py DATA_FOLDER answers.jsonl results/baseline.json

# network-aware round: each student sees their friends' answers from the previous run
python analysis/simulate_claude.py DATA_FOLDER answers_r1.jsonl --friends-from answers.jsonl
python analysis/score.py DATA_FOLDER answers_r1.jsonl results/friends_r1.json

# controls: strangers' answers, made-up answers at three doses, and the student's own earlier answer
python analysis/simulate_claude.py DATA_FOLDER answers_control-strangers.jsonl --friends-from answers.jsonl --control strangers
python analysis/simulate_claude.py DATA_FOLDER answers_control-dose.jsonl --friends-from answers.jsonl --control dose
python analysis/simulate_claude.py DATA_FOLDER answers_control-anchor.jsonl --friends-from answers.jsonl --control anchor
python analysis/score_controls.py DATA_FOLDER ANSWERS_FOLDER results/controls.json

# label control: same friends' answers, described four ways (repeat for friends, close, students, disliked)
python analysis/simulate_claude.py DATA_FOLDER answers_label-close.jsonl --friends-from answers.jsonl --label close
python analysis/score_labels.py DATA_FOLDER ANSWERS_FOLDER results/labels.json

# how often real students moved to their friends' most common answer (no model needed)
python analysis/real_switching.py DATA_FOLDER results/real_switching.json

# memory and shared history: the two cells not already run above, then score all four
python analysis/simulate_claude.py DATA_FOLDER answers_enc-history.jsonl --friends-from answers.jsonl --encoding history
python analysis/simulate_claude.py DATA_FOLDER answers_enc-history-anchor.jsonl --friends-from answers.jsonl --encoding history --control anchor
python analysis/score_encodings.py DATA_FOLDER ANSWERS_FOLDER results/encodings.json
python analysis/direction_of_change.py DATA_FOLDER ANSWERS_FOLDER results/direction.json

# the same two memory cells, also told that a semester has passed (rescore afterwards)
python analysis/simulate_claude.py DATA_FOLDER answers_enc-passage-anchor.jsonl --friends-from answers.jsonl --control anchor --passage
python analysis/simulate_claude.py DATA_FOLDER answers_enc-history-passage-anchor.jsonl --friends-from answers.jsonl --control anchor --passage --encoding history

# two-weight model of real change, fitted by gradient descent (no model needed)
python analysis/influence_weights.py DATA_FOLDER results/influence_weights.json

# a small model trained on real before-and-after answers (Apple silicon; keep MINI_FOLDER out of git)
pip install mlx-lm
python analysis/mini_build.py DATA_FOLDER MINI_FOLDER
python -m mlx_lm lora --model Qwen/Qwen2.5-0.5B-Instruct --train --data MINI_FOLDER --mask-prompt --num-layers -1 \
    --batch-size 16 --iters 800 --learning-rate 1e-4 --adapter-path MINI_FOLDER/adapters --seed 20261130
python analysis/mini_eval.py MINI_FOLDER results/mini_untrained.json --model Qwen/Qwen2.5-0.5B-Instruct
python analysis/mini_eval.py MINI_FOLDER results/mini_trained.json --model Qwen/Qwen2.5-0.5B-Instruct --adapter MINI_FOLDER/adapters
python analysis/mini_control.py DATA_FOLDER MINI_FOLDER results/mini_control.json --model Qwen/Qwen2.5-0.5B-Instruct --adapter MINI_FOLDER/adapters
python analysis/mini_transfer.py DATA_FOLDER MINI_FOLDER results/mini_transfer_trained.json --model Qwen/Qwen2.5-0.5B-Instruct --adapter MINI_FOLDER/adapters

# the same small model trained on 79 questions instead of 3, tested on questions it never saw
python analysis/mini_wide_build.py DATA_FOLDER MINI_FOLDER WIDE_FOLDER
python -m mlx_lm lora --model Qwen/Qwen2.5-0.5B-Instruct --train --data WIDE_FOLDER --mask-prompt --num-layers -1 \
    --batch-size 16 --iters 800 --learning-rate 1e-4 --adapter-path WIDE_FOLDER/adapters --seed 20261130
python analysis/mini_transfer.py DATA_FOLDER MINI_FOLDER results/mini_transfer_wide.json --model Qwen/Qwen2.5-0.5B-Instruct --adapter WIDE_FOLDER/adapters
python analysis/mini_eval.py MINI_FOLDER results/mini_wide.json --model Qwen/Qwen2.5-0.5B-Instruct --adapter WIDE_FOLDER/adapters

# the same small model told eleven facts about each student instead of three
python analysis/mini_rich_build.py DATA_FOLDER RICH_FOLDER
python -m mlx_lm lora --model Qwen/Qwen2.5-0.5B-Instruct --train --data RICH_FOLDER --mask-prompt --num-layers -1 \
    --batch-size 16 --iters 800 --learning-rate 1e-4 --adapter-path RICH_FOLDER/adapters --seed 20261130
python analysis/mini_eval.py RICH_FOLDER results/mini_rich.json --model Qwen/Qwen2.5-0.5B-Instruct --adapter RICH_FOLDER/adapters
python analysis/mini_transfer.py DATA_FOLDER RICH_FOLDER results/mini_transfer_rich.json --model Qwen/Qwen2.5-0.5B-Instruct --adapter RICH_FOLDER/adapters --rich

# a model three times the size, as downloaded and then trained on the same three questions
python analysis/mini_eval.py MINI_FOLDER results/mini_big_untrained.json --model Qwen/Qwen2.5-1.5B-Instruct
python analysis/mini_transfer.py DATA_FOLDER MINI_FOLDER results/mini_transfer_big_untrained.json --model Qwen/Qwen2.5-1.5B-Instruct
python -m mlx_lm lora --model Qwen/Qwen2.5-1.5B-Instruct --train --data MINI_FOLDER --mask-prompt --num-layers -1 \
    --batch-size 8 --grad-accumulation-steps 2 --iters 1600 --learning-rate 1e-4 --adapter-path BIG_ADAPTERS --seed 20261130
python analysis/mini_eval.py MINI_FOLDER results/mini_big.json --model Qwen/Qwen2.5-1.5B-Instruct --adapter BIG_ADAPTERS
python analysis/mini_transfer.py DATA_FOLDER MINI_FOLDER results/mini_transfer_big.json --model Qwen/Qwen2.5-1.5B-Instruct --adapter BIG_ADAPTERS

# the bigger model trained on the 79-question set
python -m mlx_lm lora --model Qwen/Qwen2.5-1.5B-Instruct --train --data WIDE_FOLDER --mask-prompt --num-layers -1 \
    --batch-size 8 --grad-accumulation-steps 2 --iters 1600 --learning-rate 1e-4 --adapter-path BIG_WIDE_ADAPTERS --seed 20261130
python analysis/mini_transfer.py DATA_FOLDER MINI_FOLDER results/mini_transfer_big_wide.json --model Qwen/Qwen2.5-1.5B-Instruct --adapter BIG_WIDE_ADAPTERS
python analysis/mini_eval.py MINI_FOLDER results/mini_big_wide.json --model Qwen/Qwen2.5-1.5B-Instruct --adapter BIG_WIDE_ADAPTERS
# repeated with --seed 20261201 and --seed 20261202; results end in _seed20261201.json and _seed20261202.json

# weaker versions of that trained adapter: part strength, or an earlier step (then test with --adapter as above)
python analysis/mini_blend.py BIG_ADAPTERS BLEND_FOLDER --strength 0.5
python analysis/mini_blend.py BIG_ADAPTERS EARLY_FOLDER --step 200

# a local page that draws every training run's error curves, live while a model trains
python analysis/training_dashboard.py        # then open http://localhost:8765

# animated walkthrough of every step (needs Node)
cd studio && npm install && npm run dev

# local open model on Apple silicon
pip install mlx-lm
python analysis/simulate_mlx.py DATA_FOLDER answers_qwen.jsonl --model mlx-community/Qwen3-8B-4bit

# rebuild the page data and the figure
python analysis/build_site_data.py
python analysis/make_figure.py
```

## Limits

- The five questions were chosen because real friends agree on them, which flatters the size of the effect. A fairer version would use every attitude question, or choose on half the students and measure on the other half.
- Agreement means giving exactly the same answer, so near misses count as disagreement.
- One university. The before-and-after comparison rests on a few hundred pairs.
- Two small models and a three-fact profile. The controls use one model.
- Simulated students were shown the exact answers to the exact question, just before answering. Real students were shown nothing, so no figure here says simulated influence is stronger or weaker than real influence.
- The real switching figures use answers friends gave before the students met, over one semester. The simulated figures use answers shown in the prompt, in one step. They are the nearest available pair, not the same measurement.
- `score_controls.py`, `score_labels.py`, `score_encodings.py` and `direction_of_change.py` expect the file names used in this project (`answers_claude-haiku-5-5...`, with `_label-NAME` for the label runs); rename yours or edit `STEM` and `FILES`.
- Friend ties are self-reported and only counted when both students are in the study.

## What is and is not in this repository

Included: code, aggregate results, the figure and `studio/`, a Remotion project that animates the method step by step. Not included: the NetHealth data, populated prompts, student-level model answers and the trained model weights, following the benchmark's own practice.

## Credits

- NetHealth Project, University of Notre Dame, [CC BY 4.0](https://zenodo.org/records/21904040).
- Artificial Societies Benchmark (Chidichimo, Jung, Wallis and He, 2026), whose persona prompt template (after Gordon et al., 2026, CC BY 4.0) and NetHealth profile fields this test reuses.

Code in this repository is MIT licensed.
