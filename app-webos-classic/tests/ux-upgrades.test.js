'use strict';

var test = require('node:test');
var assert = require('node:assert/strict');

var exhibitions = require('../js/exhibitions.js');
var feedClient = require('../js/feed-client.js');
var tasteEngineModule = require('../js/taste-engine.js');

test('CommonsExhibitions provides 12 exhibitions and hoists ISO-week featured pick first', function () {
  assert.equal(exhibitions.EXHIBITIONS.length, 12);
  var d1 = new Date('2026-12-11T00:00:00Z');
  var weekly = exhibitions.getWeeklyExhibitionSlug(d1);
  assert.ok(exhibitions.getExhibition(weekly));
  var ordered = exhibitions.getOrderedExhibitions(d1);
  assert.equal(ordered.length, 12);
  assert.equal(ordered[0].slug, weekly);
});

test('CommonsExhibitions.matchesExhibition checks categories and optional mood constraints', function () {
  var warmPark = { id: 'p1', categories: ['national_parks'], mood: 'warm' };
  var moodyPark = { id: 'p2', categories: ['national_parks'], mood: 'moody' };
  var sea = { id: 's1', categories: ['seascapes'], mood: 'cool' };

  assert.equal(exhibitions.matchesExhibition(warmPark, 'parks_golden_hour'), true);
  assert.equal(exhibitions.matchesExhibition(moodyPark, 'parks_golden_hour'), false);
  assert.equal(exhibitions.matchesExhibition(sea, 'great_seascapes'), true);
  assert.equal(exhibitions.matchesExhibition(sea, 'botanical_plates'), false);
});

test('CommonsFeed.apiFeedParam forwards exh:, mood:, and artist: feeds', function () {
  assert.equal(feedClient.apiFeedParam('exh:edo_rain_mist'), 'exh:edo_rain_mist');
  assert.equal(feedClient.apiFeedParam('mood:warm'), 'mood:warm');
  assert.equal(feedClient.apiFeedParam('artist:Claude Monet'), 'artist:Claude Monet');
  assert.equal(feedClient.apiFeedParam('artist:   '), null);
});

test('CommonsFeed.buildFeedUrl includes media=painting and media=photo when selected', function () {
  var paintUrl = feedClient.buildFeedUrl('https://media.example', 'for_you', { media: 'painting', cursor: 0 });
  var photoUrl = feedClient.buildFeedUrl('https://media.example', 'for_you', { media: 'photo', cursor: 0 });
  var allUrl = feedClient.buildFeedUrl('https://media.example', 'for_you', { media: 'all', cursor: 0 });
  assert.ok(paintUrl.indexOf('&media=painting') !== -1);
  assert.ok(photoUrl.indexOf('&media=photo') !== -1);
  assert.equal(allUrl.indexOf('media='), -1);
});

test('CommonsTasteEngine filters exh:, mood:, and artist: feeds accurately', function () {
  var engine = tasteEngineModule.createTasteEngine(null, function () { return 0.5; });
  var catalog = [
    { id: 'a1', title: 'Wave', artist: 'Katsushika Hokusai', institution_slug: 'met', categories: ['ukiyo_e', 'seascapes'], mood: 'cool', tags: ['wave'] },
    { id: 'a2', title: 'Sunflowers', artist: 'Vincent van Gogh', institution_slug: 'nga', categories: ['botanical'], mood: 'warm', tags: ['flowers'] },
    { id: 'a3', title: 'Fuji', artist: 'Katsushika Hokusai', institution_slug: 'aic', categories: ['ukiyo_e'], mood: 'warm', tags: ['mountain'] },
  ];

  var artistPick = engine.nextArtwork(catalog, { feedId: 'artist:katsushika hokusai' });
  assert.ok(artistPick && artistPick.artist === 'Katsushika Hokusai');

  var moodPick = engine.nextArtwork(catalog, { feedId: 'mood:cool' });
  assert.equal(moodPick.id, 'a1');

  var exhPick = engine.nextArtwork(catalog, { feedId: 'exh:botanical_plates' });
  assert.equal(exhPick.id, 'a2');
});
