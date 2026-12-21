# Manual browser fixtures

Open `/demos/browser-agent-regression/run/`, choose **Notifications**, **Checkout** or
**Catalog**, and complete the original synthetic task. Each checkpoint reads the live control
or confirmation in the page. Tabs retain task state until reset or reload. The **Original
fixture** link follows the selected task. [Start the complete local Studio](../../docs/studio.md).

## Static website assembly

Copy `index.html`, `fixture.css`, and `fixture.mjs` from this directory into
`demos/browser-agent-regression/run/` under the static server root.

Use the [AlvenX UI modules release](https://github.com/AlbertXXuu/alvenx-liquid-glass/releases/tag/ui-modules-20261201)
at commit `60db1bef0d438781b15f97b7376c83fdbe50f717`.
The archive `alvenx-liquid-glass-1.5.0-agent.2.tgz` has SHA-256
`767f712d6f02595c2bab70676a62a3c31c8fdc78c68c69157c570192a2d53d93`.
Copy the following files from its `package/` directory into `demos/shared/`.

| Package path | Shared website path |
| --- | --- |
| `styles/brand-interface.css` | `alvenx-ui.css` |
| `styles/glass-controls.css` | `alvenx-glass-controls.css` |
| `styles/header-optics.css` | `alvenx-header-optics.css` |
| `dist/header/alvenx-header-transmission.mjs` | Same basename |
| `dist/header/alvenx-native.mjs` | `alvenx-native-core.mjs` |
| `assets/brand/alvenx-{wordmark,monogram}.svg` | Same basenames |
| `assets/fonts/` | `fonts/` |

Create `demos/shared/alvenx-native.css` and `demos/shared/alvenx-native.mjs` with these contents:

```css
@import "./alvenx-ui.css";
@import "./alvenx-glass-controls.css";
@import "./alvenx-header-optics.css";
```

```js
import { mountNativeGlass } from "./alvenx-native-core.mjs";
mountNativeGlass(document);
```

In `demos/shared/fonts.css`, register the pinned font asset:

```css
@import "./fonts/misans/misans.css";
@font-face {
  font-family: "Instrument Sans";
  src: url("./fonts/InstrumentSans-wdth-wght.woff2") format("woff2");
  font-weight: 400 700;
  font-style: normal;
  font-display: swap;
}
```

Serve `.mjs` as JavaScript and open the route with the trailing slash. A loopback preview
from the assembled directory can use:

```sh
python -c "import mimetypes,http.server; mimetypes.add_type('text/javascript','.mjs'); http.server.test(HandlerClass=http.server.SimpleHTTPRequestHandler, bind='127.0.0.1', port=8075)"
```

The completed fixtures each display **3 of 3 complete**. The **Evidence** link points to the
original website's project evidence route one level up.
