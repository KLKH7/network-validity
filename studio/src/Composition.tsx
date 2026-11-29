import React from "react";
import { Composition, Folder, Series } from "remotion";
import { SCENES } from "./scenes";

const FPS = 30;
const SCENE_FRAMES = 9 * FPS; // each step is on screen for nine seconds

/** The whole walkthrough: every step, one after another. */
const Walkthrough: React.FC = () => (
  <Series>
    {SCENES.map(({ id, component: Step }) => (
      <Series.Sequence key={id} name={id} durationInFrames={SCENE_FRAMES}>
        <Step />
      </Series.Sequence>
    ))}
  </Series>
);

export const MyComposition = () => {
  return (
    <>
      <Composition
        id="Walkthrough"
        component={Walkthrough}
        durationInFrames={SCENE_FRAMES * SCENES.length}
        fps={FPS}
        width={1920}
        height={1080}
      />
      {/* Each step on its own, so you can study one at a time in the Studio sidebar. */}
      <Folder name="Steps">
        {SCENES.map(({ id, component }) => (
          <Composition
            key={id}
            id={id}
            component={component}
            durationInFrames={SCENE_FRAMES}
            fps={FPS}
            width={1920}
            height={1080}
          />
        ))}
      </Folder>
    </>
  );
};
