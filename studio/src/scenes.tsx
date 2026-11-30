import React from "react";
import { interpolate, random, useCurrentFrame } from "remotion";
import { Appear, Bar, C, PromptCard, Scene } from "./kit";

// Every number below comes from results/*.json in this repo.

const CLAMP = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** Dots for students. `sameShare` of them take the majority colour. */
const Crowd: React.FC<{ sameShare: number; seed: string; label: string; at: number }> = ({
  sameShare,
  seed,
  label,
  at,
}) => {
  const palette = [C.real, C.sim, C.good, "#c58be0", "#e6c95a"];
  return (
    <Appear at={at} style={{ display: "flex", alignItems: "center", gap: 30 }}>
      <div style={{ width: 620, fontSize: 44, textAlign: "right" }}>{label}</div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 10, width: 900 }}>
        {new Array(40).fill(0).map((_, i) => {
          const majority = random(`${seed}-${i}`) < sameShare;
          const other = palette[1 + Math.floor(random(`${seed}-c-${i}`) * 4)];
          return (
            <div
              key={i}
              style={{ width: 34, height: 34, borderRadius: 17, backgroundColor: majority ? palette[0] : other }}
            />
          );
        })}
      </div>
    </Appear>
  );
};

/** 1. The question. */
export const S1Question: React.FC = () => (
  <Scene
    step="Step 1 · The question"
    title="Do simulated friends agree the way real friends do?"
    takeaway="The benchmark checks one person at a time. This checks pairs."
  >
    <Appear at={40} style={{ fontSize: 52, color: C.dim }}>
      Artificial Societies Benchmark: 11 tests, each compares one simulated person with the real one.
    </Appear>
    <Appear at={95} style={{ fontSize: 52 }}>
      Network validity: a 12th idea. Compare two friends, real and simulated.
    </Appear>
  </Scene>
);

/** 2. The data: students and who named whom as a friend. */
export const S2Data: React.FC = () => {
  const frame = useCurrentFrame();
  const dots = new Array(46).fill(0).map((_, i) => ({
    x: 60 + random(`x${i}`) * 1500,
    y: 20 + random(`y${i}`) * 330,
  }));
  const links = new Array(40).fill(0).map((_, i) => {
    const a = Math.floor(random(`a${i}`) * dots.length);
    // Link each dot to a nearby one, so the picture looks like friend groups.
    let b = a;
    let best = Infinity;
    dots.forEach((d, j) => {
      const dist = Math.hypot(d.x - dots[a].x, d.y - dots[a].y) + random(`n${i}-${j}`) * 160;
      if (j !== a && dist < best) {
        best = dist;
        b = j;
      }
    });
    return [a, b];
  });
  return (
    <Scene
      step="Step 2 · The data"
      title="639 students, 1,031 friend pairs"
      takeaway="Same NetHealth data the benchmark uses, plus the file that says who is friends with whom."
    >
      <svg width={1620} height={380}>
        {links.map(([a, b], i) => (
          <line
            key={i}
            x1={dots[a].x}
            y1={dots[a].y}
            x2={dots[b].x}
            y2={dots[b].y}
            stroke={C.real}
            strokeWidth={4}
            opacity={interpolate(frame, [70 + i * 2, 85 + i * 2], [0, 0.9], CLAMP)}
          />
        ))}
        {dots.map((d, i) => (
          <circle
            key={i}
            cx={d.x}
            cy={d.y}
            r={15}
            fill={C.text}
            opacity={interpolate(frame, [25 + i, 35 + i], [0, 1], CLAMP)}
          />
        ))}
      </svg>
    </Scene>
  );
};

/** 3. Measuring agreement on one question. */
export const S3Measure: React.FC = () => (
  <Scene
    step="Step 3 · Measure"
    title="“Drank wine or liquor last semester?”"
    takeaway="Friends give the same answer 14 points more often. That gap is the friend effect."
  >
    <Bar label="Two random students agree" value={27.7} max={50} at={40} color={C.dim} />
    <Bar label="Two friends agree" value={41.9} max={50} at={85} color={C.real} />
  </Scene>
);

/** 4. The shuffle: how much is just shared background? */
export const S4Shuffle: React.FC = () => (
  <Scene
    step="Step 4 · The shuffle"
    title="Is it only shared background?"
    takeaway="Gender, race and home region explain 1 point. The other 8.8 come from something else."
  >
    <Appear at={30} style={{ fontSize: 46, color: C.dim }}>
      Shuffle answers among students with the same profile, 2,000 times. What survives is background.
    </Appear>
    <Bar label="Explained by background" value={1.0} max={10} at={75} color={C.dim} unit=" pts" />
    <Bar label="Beyond background" value={8.8} max={10} at={115} color={C.real} unit=" pts" />
  </Scene>
);

/** 5. Selection or influence? */
export const S5BeforeAfter: React.FC = () => (
  <Scene
    step="Step 5 · Before and after"
    title="Alike before they met, or after?"
    takeaway="Beer: they picked similar friends. Wine or liquor: they grew alike."
    takeawayAt={170}
  >
    <Bar label="Beer · before they met" value={11.1} max={14} at={35} color={C.dim} unit=" pts" />
    <Bar label="Beer · one semester later" value={9.6} max={14} at={60} color={C.real} unit=" pts" />
    <Bar label="Wine or liquor · before" value={5.7} max={14} at={100} color={C.dim} unit=" pts" />
    <Bar label="Wine or liquor · later" value={13.2} max={14} at={125} color={C.real} unit=" pts" />
  </Scene>
);

/** 6. Simulated alone: friendship cannot appear. */
export const S6Alone: React.FC = () => (
  <Scene
    step="Step 6 · Simulate one at a time"
    title="The AI never learns who is friends"
    takeaway="Near zero by design. It says how little three facts carry, not how good the model is."
    takeawayAt={170}
  >
    <PromptCard at={30}>
      {"You are role-playing a student.\n- Gender: Female\n- Race: White\n- Home region: Midwest\n\nQuestion: Drank wine or liquor?"}
    </PromptCard>
    <Bar label="Real friends, beyond background" value={8.8} max={10} at={105} color={C.real} unit=" pts" />
    <Bar label="Simulated friends (Claude Haiku)" value={1.7} max={10} at={135} color={C.sim} unit=" pts" />
  </Scene>
);

/** 7. How friends were encoded in the prompt. */
export const S7Encoding: React.FC = () => (
  <Scene
    step="Step 7 · Show friends’ answers"
    title="Friendship = one labelled list"
    takeaway="That block is the whole encoding. No profiles, no closeness, only answers."
    takeawayAt={140}
  >
    <PromptCard at={30}>
      <span style={{ color: C.dim }}>{"…profile as before…\n\n"}</span>
      <span style={{ color: C.real }}>
        {"Friends:\nThe students this person named as friends\nanswered this same question as follows:\n- Friend 1: Not at all\n- Friend 2: 1-2 times a month"}
      </span>
    </PromptCard>
  </Scene>
);

/** 8. The three controls. */
export const S8Controls: React.FC = () => (
  <Scene
    step="Step 8 · Controls"
    title="Who switches to the answer shown?"
    takeaway="It copies any list. A reminder of its own answer stops it."
    takeawayAt={175}
  >
    <Bar label="Shown friends’ answers" value={78} max={100} at={35} color={C.sim} />
    <Bar label="Shown strangers’ answers" value={74} max={100} at={80} color={C.sim} />
    <Bar label="Friends’ answers + own earlier answer" value={19} max={100} at={125} color={C.good} />
  </Scene>
);

/** 9. Variety drains away. */
export const S9Collapse: React.FC = () => (
  <Scene
    step="Step 9 · The cost"
    title="Everyone ends up the same"
    takeaway="Two random students agree: 27% real, 46% simulated, 76% after two rounds."
    takeawayAt={170}
  >
    <Crowd label="Real students" sameShare={0.27} seed="real" at={30} />
    <Crowd label="Simulated alone" sameShare={0.5} seed="alone" at={70} />
    <Crowd label="Shown friends once" sameShare={0.72} seed="r1" at={105} />
    <Crowd label="Shown friends twice" sameShare={0.86} seed="r2" at={135} />
  </Scene>
);

/** 10. The label control: same answers, four descriptions of who gave them. */
export const S10Labels: React.FC = () => (
  <Scene
    step="Step 10 · The label control"
    title="Same answers, different words"
    takeaway="The word moves switching by 13 points. Even “disliked” students get copied 63% of the time."
    takeawayAt={185}
  >
    <Appear at={25} style={{ fontSize: 44, color: C.dim }}>
      Who switches when the same list is described as coming from…
    </Appear>
    <Bar label="Students they dislike" value={63} max={100} at={55} color={C.dim} />
    <Bar label="Other students" value={71} max={100} at={85} color={C.sim} />
    <Bar label="Friends" value={76} max={100} at={115} color={C.real} />
    <Bar label="Closest friends" value={74} max={100} at={145} color={C.real} />
  </Scene>
);

/** 11. The same question asked of real students. */
export const S11RealCloseness: React.FC = () => (
  <Scene
    step="Step 11 · Check against real students"
    title="Does closeness matter in real life?"
    takeaway="Same shape as the simulation: friendship matters, extra closeness barely does."
    takeawayAt={150}
  >
    <Bar label="Any two students agree" value={26.3} max={50} at={35} color={C.dim} />
    <Bar label="Friends, not especially close" value={35.5} max={50} at={70} color={C.real} />
    <Bar label="Especially close friends agree" value={37.7} max={50} at={105} color={C.real} />
  </Scene>
);

/** 12. The real target: how much real students actually moved. */
export const S12RealTarget: React.FC = () => (
  <Scene
    step="Step 12 · A real target"
    title="How much do real students move?"
    takeaway="Real: 15% move to their friends’ answer. Simulated: 76%. Five times too much."
    takeawayAt={185}
  >
    <Appear at={25} style={{ fontSize: 44, color: C.dim }}>
      Answer before university differed from friends’. One semester later…
    </Appear>
    <Bar label="Moved to friends’ answer" value={15} max={100} at={55} color={C.real} />
    <Bar label="Kept their own" value={55} max={100} at={85} color={C.real} />
    <Bar label="Gave a third answer" value={30} max={100} at={115} color={C.real} />
    <Bar label="Simulated: moved to friends’" value={76} max={100} at={150} color={C.sim} />
  </Scene>
);

/** 13. The two-by-two: memory and shared history. */
export const S13Grid: React.FC = () => (
  <Scene
    step="Step 13 · Memory and shared history"
    title="Two fixes, tested separately"
    takeaway="Memory is the big dial. Describing friends richly only matters once memory is there."
    takeawayAt={190}
  >
    <Bar label="List of answers, no memory" value={76} max={100} at={30} color={C.sim} />
    <Bar label="Friends described, no memory" value={77} max={100} at={60} color={C.sim} />
    <Bar label="List + own earlier answer" value={19} max={100} at={95} color={C.good} />
    <Bar label="Friends described + own answer" value={30} max={100} at={125} color={C.good} />
    <Bar label="Real students" value={15} max={100} at={160} color={C.real} />
  </Scene>
);

/** 14. Direction: real students often move away; simulated ones never do. */
export const S14Direction: React.FC = () => (
  <Scene
    step="Step 14 · Which way did they move?"
    title="Real students drift. Simulated ones don’t."
    takeaway="The model copies or repeats itself. Nothing in the prompt stands for a semester of life."
    takeawayAt={180}
  >
    <Appear at={25} style={{ fontSize: 44, color: C.dim }}>
      Share who moved further away from their friends’ answer
    </Appear>
    <Bar label="Real students" value={23} max={30} at={60} color={C.real} />
    <Bar label="Simulated, no memory" value={3} max={30} at={100} color={C.sim} />
    <Bar label="Simulated, with memory" value={1} max={30} at={135} color={C.good} />
  </Scene>
);

/** 15. A fix that failed: telling the student a semester has passed. */
export const S15Passage: React.FC = () => (
  <Scene
    step="Step 15 · A fix that failed"
    title="“A semester has passed”"
    takeaway="It loosened the memory, but the student went to its friends, not its own way."
    takeawayAt={190}
  >
    <Bar label="Memory: switched to friends" value={19} max={100} at={30} color={C.good} />
    <Bar label="+ semester passed: switched" value={54} max={100} at={65} color={C.sim} />
    <Bar label="Memory: moved away" value={1} max={100} at={105} color={C.good} />
    <Bar label="+ semester passed: moved away" value={3} max={100} at={135} color={C.sim} />
    <Bar label="Real students: moved away" value={23} max={100} at={165} color={C.real} />
  </Scene>
);

/** 16. The two-weight model fitted to real students. */
export const S16Weights: React.FC = () => (
  <Scene
    step="Step 16 · A two-weight model"
    title="How much is you, how much is your friends?"
    takeaway="Real students keep 74% of their own position and take 16% from friends. The campus moves underneath."
    takeawayAt={185}
  >
    <Appear at={25} style={{ fontSize: 42, color: C.dim }}>
      where you end up = w_own × where you were + w_friends × where your friends were
    </Appear>
    <Bar label="Weight on yourself" value={74} max={100} at={60} color={C.real} />
    <Bar label="Weight on your friends" value={16} max={100} at={95} color={C.real} />
    <Bar label="Weight on random non-friends" value={1} max={100} at={130} color={C.dim} />
  </Scene>
);

/** 17. Train a small model on what real students did. */
export const S17Trained: React.FC = () => (
  <Scene
    step="Step 17 · Train it instead"
    title="A small model, trained on real answers"
    takeaway="Trained on 4,190 real before-and-after answers, tested on students it never saw."
    takeawayAt={190}
  >
    <Appear at={25} style={{ fontSize: 44, color: C.dim }}>
      Share who changed to an answer that was neither their own nor their friends’
    </Appear>
    <Bar label="Prompted, with memory" value={3} max={40} at={60} color={C.sim} />
    <Bar label="Small model, untrained (noise)" value={36} max={40} at={95} color={C.dim} />
    <Bar label="Small model, trained" value={21} max={40} at={130} color={C.good} />
    <Bar label="Real students" value={28} max={40} at={165} color={C.real} />
  </Scene>
);

/** 18. The control: does the trained model read the friends line? */
export const S18TrainedControl: React.FC = () => (
  <Scene
    step="Step 18 · Check it uses friends"
    title="Does the trained model read its friends?"
    takeaway="A small friend effect, about the size real students show. It no longer copies any list."
    takeawayAt={185}
  >
    <Appear at={25} style={{ fontSize: 44, color: C.dim }}>
      How often it gives the real friends’ most common answer, when shown…
    </Appear>
    <Bar label="The real friends’ answers" value={16} max={30} at={60} color={C.good} />
    <Bar label="Random non-friends’ answers" value={13} max={30} at={95} color={C.sim} />
    <Bar label="Nothing" value={11} max={30} at={130} color={C.dim} />
    <Bar label="Real students" value={16} max={30} at={165} color={C.real} />
  </Scene>
);

/** 19. The limit: it does not carry over to questions it never saw. */
export const S19Transfer: React.FC = () => (
  <Scene
    step="Step 19 · The limit"
    title="New questions? Mostly no."
    takeaway="It learned how these students change on these questions, not how people behave."
    takeawayAt={190}
  >
    <Appear at={25} style={{ fontSize: 44, color: C.dim }}>
      Tobacco, never seen in training: share whose answer changed
    </Appear>
    <Bar label="Trained model" value={36} max={100} at={60} color={C.good} />
    <Bar label="Real students" value={12} max={100} at={90} color={C.real} />
    <Appear at={125} style={{ fontSize: 44, color: C.dim }}>
      An opinion question with a different scale: valid answers
    </Appear>
    <Bar label="Trained model" value={3} max={100} at={150} color={C.good} />
  </Scene>
);

/** 20. More questions from the same survey did not fix it. */
export const S20Wider: React.FC = () => (
  <Scene
    step="Step 20 · Train on more questions"
    title="79 questions instead of 3. Still no."
    takeaway="More questions from one survey is not more variety."
    takeawayAt={200}
  >
    <Appear at={25} style={{ fontSize: 44, color: C.dim }}>
      Tobacco, never seen in training: share whose answer changed
    </Appear>
    <Bar label="Trained on 3 questions" value={36} max={100} at={55} color={C.good} />
    <Bar label="Trained on 79 questions" value={55} max={100} at={85} color={C.sim} />
    <Bar label="Real students" value={12} max={100} at={115} color={C.real} />
    <Appear at={145} style={{ fontSize: 44, color: C.dim }}>
      Beer, wine and party, the original three: share whose answer changed
    </Appear>
    <Bar label="Trained on 79 questions" value={61} max={100} at={165} color={C.sim} />
    <Bar label="Real students" value={34} max={100} at={185} color={C.real} />
  </Scene>
);

export const SCENES: { id: string; component: React.FC }[] = [
  { id: "01-Question", component: S1Question },
  { id: "02-Data", component: S2Data },
  { id: "03-Measure", component: S3Measure },
  { id: "04-Shuffle", component: S4Shuffle },
  { id: "05-BeforeAfter", component: S5BeforeAfter },
  { id: "06-SimulatedAlone", component: S6Alone },
  { id: "07-Encoding", component: S7Encoding },
  { id: "08-Controls", component: S8Controls },
  { id: "09-Collapse", component: S9Collapse },
  { id: "10-LabelControl", component: S10Labels },
  { id: "11-RealCloseness", component: S11RealCloseness },
  { id: "12-RealTarget", component: S12RealTarget },
  { id: "13-MemoryAndHistory", component: S13Grid },
  { id: "14-Direction", component: S14Direction },
  { id: "15-SemesterPassed", component: S15Passage },
  { id: "16-TwoWeights", component: S16Weights },
  { id: "17-TrainedModel", component: S17Trained },
  { id: "18-TrainedControl", component: S18TrainedControl },
  { id: "19-TransferLimit", component: S19Transfer },
  { id: "20-WiderTraining", component: S20Wider },
];
