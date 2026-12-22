// Plays the lines in order on one <audio> element, waiting when the next is still being made.
import { useCallback, useEffect, useRef, useState } from "react";
import { type Line, locate, startOf, step } from "./story";

export const SPEEDS = [0.75, 0.9, 1, 1.1, 1.25, 1.5, 1.75];

export function usePlayer(lines: Line[], generating: boolean) {
  const audio = useRef<HTMLAudioElement>(null);
  const loaded = useRef("");
  const seekTo = useRef(0);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [offset, setOffset] = useState(0);
  const [speed, setSpeed] = useState(() => Number(localStorage.getItem("storyvoice.speed")) || 1);
  const [volume, setVolume] = useState(() => Number(localStorage.getItem("storyvoice.volume") ?? 1));

  useEffect(() => {
    localStorage.setItem("storyvoice.speed", String(speed));
    localStorage.setItem("storyvoice.volume", String(volume));
    const element = audio.current;
    if (!element) return;
    // Changing playbackRate keeps the pitch, so no audio has to be made again.
    element.defaultPlaybackRate = speed;
    element.playbackRate = speed;
    element.volume = volume;
  }, [speed, volume]);

  const line = lines[index];

  useEffect(() => {
    const element = audio.current;
    if (!element) return;
    if (!line || line.status !== "ready") {
      element.pause();
      loaded.current = "";
      // Nothing more is coming: do not sit waiting for it.
      if (playing && line?.status === "waiting" && !generating) {
        setPlaying(false);
        setIndex(0);
        setOffset(0);
        return;
      }
      // Step over a line that will never have audio.
      if (playing && line && (line.status === "failed" || line.status === "skipped")) {
        const next = step(lines, index, 1);
        if (next === null) setPlaying(false);
        else setIndex(next);
      }
      return;
    }
    if (loaded.current !== line.clip.url) {
      loaded.current = line.clip.url;
      element.src = line.clip.url;
      element.currentTime = seekTo.current;
      setOffset(seekTo.current);
      seekTo.current = 0;
    }
    if (playing) element.play().catch(() => setPlaying(false));
    else element.pause();
  }, [line, lines, index, playing, generating]);

  const goTo = useCallback((target: number, at = 0) => {
    seekTo.current = at;
    loaded.current = "";
    setOffset(at);
    setIndex(target);
  }, []);

  const onEnded = () => {
    const next = step(lines, index, 1);
    if (next === null) {
      setPlaying(false);
      goTo(0);
    } else goTo(next);
  };

  const skip = (direction: 1 | -1) => {
    const target = step(lines, index, direction);
    if (target !== null) goTo(target);
  };

  const seek = (seconds: number) => {
    const target = locate(lines, seconds);
    if (!target) return;
    if (target.index === index && audio.current && loaded.current) {
      audio.current.currentTime = target.offset;
      setOffset(target.offset);
    } else goTo(target.index, target.offset);
  };

  const reset = useCallback(() => {
    setPlaying(false);
    goTo(0);
  }, [goTo]);

  return {
    audio,
    index,
    playing,
    waiting: playing && line !== undefined && (line.status === "waiting" || line.status === "generating"),
    position: startOf(lines, index) + offset,
    speed,
    volume,
    setSpeed,
    setVolume,
    setPlaying,
    goTo,
    skip,
    seek,
    reset,
    onEnded,
    onTimeUpdate: () => setOffset(audio.current?.currentTime ?? 0),
  };
}
