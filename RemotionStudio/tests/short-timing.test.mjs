import assert from 'node:assert/strict';
import {test} from 'node:test';
import {shortDurationInFrames, shortSceneFrames} from '../src/short/timing.ts';

test('the composition length equals the sum of the scene lengths', () => {
  const fps = 30;
  const scenes = Array.from({length: 20}, () => ({duration_s: 3.016}));
  const sceneFrames = scenes.map(({duration_s}) => shortSceneFrames(duration_s, fps));

  assert.equal(sceneFrames.reduce((total, frames) => total + frames, 0), 1800);
  assert.equal(shortDurationInFrames({scenes, fps}), 1800);
});

test('positive scene lengths get at least one frame and half frames round up', () => {
  assert.equal(shortSceneFrames(0.001, 60), 1);
  assert.equal(shortSceneFrames(0.025, 60), 2);
});

test('captions can end at the video boundary and fail just past it', () => {
  const fps = 60;
  const scenes = [{duration_s: 0.025}];
  const caption = {start_s: 0, end_s: 2 / fps, en: 'Ends at the video boundary'};

  assert.equal(shortDurationInFrames({scenes, fps, captions: [caption]}), 2);
  assert.throws(
    () => shortDurationInFrames({scenes, fps, captions: [{...caption, end_s: 0.034}]}),
    /caption 1 ends at .* past video duration/,
  );
});
