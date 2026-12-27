# TANIT interface reference review

The dashboard uses original React, SVG, CSS and Three.js implementation. No community source, external imagery, institutional marks or registry dependencies were imported. Some 21st.dev pages expose usage demos and metadata only. No account-gated source was audited or reused. License labels below refer to public listings only.

| Reference | Public evidence and decision |
| --- | --- |
| [Sidebar](https://21st.dev/@manuarora700/components/sidebar) | MIT. Framer Motion with Next.js examples. One native navigation region, CSS transforms and Lucide support Vite without a routing dependency. |
| [Draggable widget grid](https://21st.dev/@carolinaraulino/components/draggable-widget-grid) | MIT. Motion listed. Native handle-only drag and explicit move buttons isolate plots and WebGL from reordering. |
| [Analytics bento](https://21st.dev/@romanvasnev/components/analytics-bento) and [Finance bento](https://21st.dev/@romanvasnev/components/finance-bento) | MIT React examples. No additional packages established from the examples. Used the idea of compact comparative panels. All labels and calculations are specific to thermal engineering. |
| [Black hole](https://21st.dev/@vgpu/components/black-hole) | [Indexed preview](https://preview.21st.dev/@vgpu/components/black-hole) lists MIT and a raymarching and bloom approach. Full dependency graph unavailable. Excluded lensing, disk and bloom. Only a lightweight independent Earth rim shader is used. |
| [Spinner 07](https://21st.dev/@shadcnspace/components/spinner-07) | [Indexed demo](https://dev.21st.dev/@shadcnspace/components/spinner-07) lists MIT, React, Tailwind and Motion. Original CSS ring and dot appear during real snapshot loading. |
| [COBE Globe](https://21st.dev/@shuding/components/cobe-globe) | MIT, depends on [COBE](https://github.com/shuding/cobe). Its lightweight globe and markers are appealing. The existing 3D scene supports explicit body axes, depth-tested physical orbit radius and shared Sun lighting without an additional projection layer. |
| [Icons](https://21st.dev/inspiration/icons) | [Catalog description](https://news.21st.dev/blog/introducing-icons) covers multiple families. No single license assumed. Existing lucide-react package retains its ISC and bundled icon notices. |
| [Adjustable glass dashboard](https://21st.dev/@automateflows/components/adjustable-glass-dashboard) | MIT. GSAP, React GSAP and Lucide listed. Used a fixed CSS surface without a settings panel. |
| [IEEE ENIM](https://ieee-enim-sb-website.vercel.app/) | Local design tokens and spotlight component inspected read-only. Cyan accents, navy surfaces and subtle pointer lighting informed the design. No project assets or code transferred. |

The original Black Hole, Spinner and Icons URLs were unavailable via direct retrieval. The indexed materials above supplied the accessible evidence. No third-party implementation was integrated on the basis of an incomplete review.

## Workspace initialization

The [AI Loader by Berat Berkay Gökdemir](https://21st.dev/@beratberkayg/components/ai-loader) lists React and Tailwind. Its public usage example mounts one component. The implementation is account-gated, and the public listing did not establish a reuse license or a full dependency list. TANIT uses an independent CSS and SVG animation for this role. No registry code, preview assets or additional packages are included. Smaller visualization fallbacks use the existing Spinner 07-inspired CSS indicator.

### Simulated playback

[Progressive Flux Loader](https://21st.dev/@ruixen.ui/components/progressive-flux-loader) by Ruixen UI. [Source](https://github.com/ruixenui/ruixen.com/blob/main/registry/ruixenui/progressive-flux-loader.tsx) uses React, motion/react and a local cn helper. The [repository README](https://github.com/ruixenui/ruixen.com) describes its free catalog as MIT. No standalone root LICENSE was available at inspection. TANIT independently implements the controlled gradient and moving highlight with CSS and a native seek slider. No upstream code or new dependencies were included.
