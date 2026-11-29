import React from "react";
import {
  AbsoluteFill,
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
} from "remotion";

// Colours used everywhere: ember = real students, blue = simulated students.
export const C = {
  bg: "#0f1420",
  panel: "#1a2233",
  text: "#f3efe6",
  dim: "#8f9bb3",
  real: "#e8743b",
  sim: "#5aa9e6",
  good: "#7bc47f",
};

export const FONT =
  "-apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica, Arial, sans-serif";

const EASE = Easing.bezier(0.16, 1, 0.3, 1);
const CLAMP = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** Fades and slides its children in, starting at frame `at`. */
export const Appear: React.FC<{
  at: number;
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({ at, children, style }) => {
  const frame = useCurrentFrame();
  return (
    <div
      style={{
        opacity: interpolate(frame, [at, at + 20], [0, 1], { ...CLAMP, easing: EASE }),
        translate: interpolate(frame, [at, at + 20], ["0px 30px", "0px 0px"], {
          ...CLAMP,
          easing: EASE,
        }),
        ...style,
      }}
    >
      {children}
    </div>
  );
};

/** One scene: step number, headline, a visual in the middle, one takeaway line. */
export const Scene: React.FC<{
  step: string;
  title: string;
  takeaway: string;
  takeawayAt?: number;
  children: React.ReactNode;
}> = ({ step, title, takeaway, takeawayAt = 150, children }) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: C.bg,
        color: C.text,
        fontFamily: FONT,
        padding: "90px 130px",
        display: "flex",
        flexDirection: "column",
        gap: 40,
      }}
    >
      <Appear at={0}>
        <div style={{ fontSize: 34, color: C.dim, letterSpacing: 4, textTransform: "uppercase" }}>
          {step}
        </div>
        <Interactive.Div name="Headline" style={{ fontSize: 84, fontWeight: 700, lineHeight: 1.1, marginTop: 12 }}>
          {title}
        </Interactive.Div>
      </Appear>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", gap: 34 }}>
        {children}
      </div>
      <Appear at={takeawayAt}>
        <Interactive.Div
          name="Takeaway"
          style={{ fontSize: 50, lineHeight: 1.25, borderLeft: `8px solid ${C.good}`, paddingLeft: 30 }}
        >
          {takeaway}
        </Interactive.Div>
      </Appear>
    </AbsoluteFill>
  );
};

/** A horizontal bar that grows to `value` out of `max`, starting at frame `at`. */
export const Bar: React.FC<{
  label: string;
  value: number;
  max: number;
  at: number;
  color: string;
  unit?: string;
}> = ({ label, value, max, at, color, unit = "%" }) => {
  const frame = useCurrentFrame();
  const shown = interpolate(frame, [at, at + 35], [0, value], { ...CLAMP, easing: EASE });
  return (
    <Appear at={at} style={{ display: "flex", alignItems: "center", gap: 30 }}>
      <div style={{ width: 620, fontSize: 44, textAlign: "right", color: C.text }}>{label}</div>
      <div style={{ flex: 1, height: 64, backgroundColor: C.panel, borderRadius: 12 }}>
        <div
          style={{
            width: `${(shown / max) * 100}%`,
            height: "100%",
            backgroundColor: color,
            borderRadius: 12,
          }}
        />
      </div>
      <div style={{ width: 200, fontSize: 52, fontWeight: 700, color }}>
        {shown.toFixed(value % 1 === 0 ? 0 : 1)}
        {unit}
      </div>
    </Appear>
  );
};

/** A block of prompt text, as the model sees it. */
export const PromptCard: React.FC<{ at: number; children: React.ReactNode }> = ({ at, children }) => (
  <Appear
    at={at}
    style={{
      backgroundColor: C.panel,
      borderRadius: 20,
      padding: "34px 44px",
      fontFamily: "Menlo, Monaco, monospace",
      fontSize: 38,
      lineHeight: 1.5,
      whiteSpace: "pre-wrap",
    }}
  >
    {children}
  </Appear>
);
