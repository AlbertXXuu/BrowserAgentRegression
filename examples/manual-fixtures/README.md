# Manual browser fixtures

Open `/demos/browser-agent-regression/run/`, choose **Notifications**, **Checkout** or
**Catalog**, and complete the sample task. Each checkpoint reads the live control or
confirmation in your browser. **Recorded evidence** opens the published calibration viewer.
Tabs retain task state until reset or reload. The **Original fixture source** link follows
the selected task. [Start the complete local Studio](../../docs/studio.md).

The initial HTML is English. The native language selector saves an explicit Simplified Chinese
preference in the shared `alvenx-locale` cookie and clears it when English is selected. Incoming
`?lang=zh-CN`, `?lang=zh`, and `?lang=en` links set the language for that visit without writing
the preference. Browser locale is independent of the interface language. Changing languages
preserves the open task and entered values.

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

The completed tasks each display **3 of 3 complete**. To check edge states, submit a blank or
malformed checkout email, submit an empty Catalog search, search for an unknown product, and
reset each task. Block `fixture.mjs` to check the loading and retry notice. The **Recorded
evidence** link expects the website's evidence route one level up.

`index.html` holds English fallback copy, Simplified Chinese interface copy, and the load notice.
`fixture.mjs` updates the current language, form results, and nine live checkpoints without
changing the original fixtures. `fixture.css` styles the task controls and uses the shared
Instrument Sans and MiSans assets. The task tabs follow the [WAI-ARIA tabs pattern](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/),
and checkout uses [native constraint validation](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#the-constraint-validation-api)
with an in-page error message. References checked 2026-12-06.
