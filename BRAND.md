# XR Learning brand

Use the supplied `static/img/XR Logo Icon.png` icon unchanged. Render **XR Learning** as live text through `templates/brand/mark.html`; do not use the supplied full wordmark image for interface text. The icon has a white presentation tile so its indigo details remain legible on dark backgrounds. Browser favicons use the same official icon.

| Role | Color |
| --- | --- |
| Official indigo | `#2A3781` |
| Official lime | `#AED13B` |
| Midnight background | `#101426` |
| Indigo surface | `#1B2240` |
| Primary text | `#F3F5FD` |
| Secondary text | `#AEB8D3` |
| Learner accent | `#BCC6FF` |

Shared tokens, logo sizing, primary controls and focus treatments live in `static/css/brand.css`, loaded after page styles. Use lime for primary actions with dark indigo text. Use pale indigo for learner accents and secondary navigation; keep warning and error colors distinct. Uploaded reference photos and 3D models retain their own colors.

The branding stylesheet and page styles carry a release query string in templates so existing browsers receive the updated palette. Keep the text wordmark accessible, and preserve visible keyboard focus and mobile logo spacing when changing navigation layouts.
