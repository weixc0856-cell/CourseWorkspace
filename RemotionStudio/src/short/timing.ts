import type {ShortStoryboardProps} from './types';

export const shortSceneFrames = (duration: number, fps: number) =>
  Math.max(1, Math.round(duration * fps));

export const shortDurationInFrames = ({scenes, captions, fps}: ShortStoryboardProps) => {
  const frames = scenes.reduce((total, scene) => total + shortSceneFrames(scene.duration_s, fps), 0);
  const duration = frames / fps;
  captions?.forEach((caption, index) => {
    if (caption.end_s > duration) {
      throw new Error(`caption ${index + 1} ends at ${caption.end_s}s, past video duration ${duration}s`);
    }
  });
  return frames;
};
