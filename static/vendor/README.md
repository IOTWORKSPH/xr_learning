# Browser AR dependencies

Self-hosted distribution files, pinned to the following npm releases:

- `@google/model-viewer@4.4.0`: `dist/model-viewer.min.js` (Apache-2.0).
- `mind-ar@1.2.5`: `dist/mindar-image-aframe.prod.js`, `mindar-image.prod.js`, `controller-mGt1s8dJ.js`, `ui-fBadYuor.js` (MIT).
- `aframe@1.5.0`: `dist/aframe-v1.5.0.min.js`, renamed `aframe.min.js` (MIT).

Upstream license files accompany each distribution. These bundles include their upstream rendering/ML dependencies. Install exact versions with npm in a temporary directory, copy only the listed distribution files and licenses, and retest compiler, viewer, and camera lifecycle before changing versions. No build-time npm packages or source maps are required in production. Images and camera frames are not sent to a third-party model-generation service by this implementation.
