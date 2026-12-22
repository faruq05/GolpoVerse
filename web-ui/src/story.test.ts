import { describe, expect, it } from "vitest";
import { genderOf, languageFor, type Line, locate, padWav, startOf, step, totalSeconds } from "./story";

const ready = (seconds: number): Line => ({ status: "ready", clip: { url: "blob:x", seconds } });
const failed: Line = { status: "failed", reason: "no" };
const waiting: Line = { status: "waiting" };

describe("voices", () => {
  const characters = [
    { name: "her brother", gender: "male" as const, description: "" },
    { name: "Rina", gender: "unknown" as const, description: "" },
  ];
  it("uses a character's gender when known, else the narrator's", () => {
    expect(genderOf("brother", characters, "female")).toBe("male");
    expect(genderOf("Rina", characters, "female")).toBe("female");
    expect(genderOf("narrator", characters, "male")).toBe("male");
    expect(genderOf("", characters, "female")).toBe("female");
  });
  it("never guesses a language for unsupported text", () => {
    expect(languageFor("auto", "und")).toBeNull();
    expect(languageFor("bn", "und")).toBe("bn");
    expect(languageFor("auto", "mixed")).toBe("mixed");
  });
});

describe("timeline", () => {
  const lines = [ready(2), failed, ready(3), waiting];
  it("adds up the ready lines only", () => {
    expect(totalSeconds(lines)).toBe(5);
    expect(startOf(lines, 2)).toBe(2);
  });
  it("finds the line at a moment", () => {
    expect(locate(lines, 1)).toEqual({ index: 0, offset: 1 });
    expect(locate(lines, 2.5)).toEqual({ index: 2, offset: 0.5 });
    expect(locate(lines, 99)?.index).toBe(2);
    expect(locate([waiting], 1)).toBeNull();
  });
  it("skips failed lines in both directions", () => {
    expect(step(lines, 0, 1)).toBe(2);
    expect(step(lines, 2, -1)).toBe(0);
    expect(step(lines, 2, 1)).toBe(3);
    expect(step(lines, 0, -1)).toBeNull();
  });
});

describe("pauses", () => {
  it("adds capped silence around the audio", () => {
    const wav = new ArrayBuffer(44 + 2000); // 1000 samples
    new DataView(wav).setUint32(24, 1000, true); // at 1000 samples a second
    new Int16Array(wav, 44).fill(5);
    const out = padWav(wav, 100, 3000);
    expect(out.seconds).toBeCloseTo(1.8); // 0.1 + 1 + 0.7
    const view = new DataView(out.data);
    expect(view.getUint32(40, true)).toBe(3600);
    expect(view.getInt16(44, true)).toBe(0);
    expect(view.getInt16(44 + 200, true)).toBe(5);
  });
});
