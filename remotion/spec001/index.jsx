import React from "react";
import { AbsoluteFill, Composition, registerRoot, useCurrentFrame, useVideoConfig } from "remotion";

function VerticalCaptions({ events }) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const time = frame / fps;
  const caption = events.find(({ start, end }) => start <= time && time < end);

  return (
    <AbsoluteFill
      style={{
        alignItems: "center",
        background: "#11151c",
        color: "#fffaf7",
        display: "flex",
        justifyContent: "center",
        padding: "0 70px",
      }}
    >
      {caption && (
        <div style={{ fontFamily: "Arial, sans-serif", fontSize: 68, fontWeight: 700, textAlign: "center" }}>
          {caption.line.map((word, index) => (
            <React.Fragment key={index}>
              {index > 0 && " "}
              <span style={{ color: index === caption.active ? "#f9dc76" : undefined }}>{word}</span>
            </React.Fragment>
          ))}
        </div>
      )}
    </AbsoluteFill>
  );
}

function Root() {
  return (
    <Composition
      id="Spec001Vertical"
      component={VerticalCaptions}
      width={1080}
      height={1920}
      fps={24}
      durationInFrames={24 * 36}
      defaultProps={{ events: [], frames: 24 * 36 }}
      calculateMetadata={({ props }) => ({ durationInFrames: props.frames })}
    />
  );
}

registerRoot(Root);
