import assert from "node:assert/strict";
import { test } from "node:test";
import { galleryUri, allowsNavigation, isExitMessage } from "../src/web-view.ts";

test("only the packaged gallery can be loaded in the WebView", () => {
  assert.equal(allowsNavigation(galleryUri), true);
  for (const url of [
    "about:blank",
    "https://artcommonstv.rabblelabs.com/",
    "file:///pkg/assets/other.html",
    "file:///pkg/assets/index.html?redirect=https://example.com",
    "file:///data/index.html",
  ]) assert.equal(allowsNavigation(url), false, url);
});

test("the bridge exits only for a confirmed gallery exit message", () => {
  const data = JSON.stringify({ type: "exit" });
  assert.equal(isExitMessage({ url: galleryUri, data }, true), true);
  assert.equal(isExitMessage({ url: "https://example.com", data }, true), false);
  assert.equal(isExitMessage({ data }, true), true);
  assert.equal(isExitMessage({ data }, false), false);
  assert.equal(isExitMessage({ url: galleryUri, data }, false), false);
  assert.equal(isExitMessage({ url: galleryUri, data: "exit" }, true), false);
  assert.equal(isExitMessage({ url: galleryUri, data: "{}" }, true), false);
  assert.equal(isExitMessage({ url: galleryUri, data: "null" }, true), false);
});
