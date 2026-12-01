# Selectors against Streamlit's internal DOM

Streamlit's built-in widgets are BaseWeb/React-Aria components. Their `data-testid`
and `data-baseweb` attributes are **not a stable API** and change between minor
releases. A selector that reached the right element on one version matches nothing on
the next, and the failure is silent: the widget just keeps its default appearance.

Rule: **dump the DOM from the running app before writing the selector.**

## Dump the widget you are about to style

With the app open and logged in, take the first option of the target radio group:

```js
(() => {
  const g = document.querySelector('.st-key-<your_key> [role="radiogroup"]');
  return g ? g.firstElementChild.outerHTML : `no radiogroup under .st-key-<your_key>`;
})()
```

Scope by the container key (`.st-key-...`) rather than by widget testid — the key is
yours and stable, the widget internals are not. Use the returned HTML to build the
selector; do not guess at it from memory or from a design doc someone else wrote.

## Radio, Streamlit 1.66 (verified shape)

```html
<div data-rac data-selected="true">
  <label data-testid="stRadioOption">
    <span style="clip:rect(0 0 0 0); position:absolute; ..."><input type="radio"></span>
    <div>                                  <!-- content row -->
      <div><div></div></div>               <!-- circle outer + inner -->
      <div data-testid="stMarkdownContainer"><p>Label text</p></div>
    </div>
  </label>
</div>
```

- The circle is the **first child of the content row**:
  `label[data-testid="stRadioOption"] > div > div:first-child`.
- The circle's own inner dot is `> div > div:first-child > div:first-child`; hiding
  only the inner leaves the outer ring visible.
- The visible text is always inside `[data-testid="stMarkdownContainer"]`, so
  `> div > div:first-child` never collides with it.
- `data-selected="true"` sits on the wrapper **and** the label, and is a stable
  alternative to `:has(input:checked)`.
- There is no `label[data-baseweb="radio"]` and no `[data-testid="stRadio"] > label`
  on this version (the latter was the usual "hide the group's own label" trick and is
  now dead weight).

## Turning radios into nav rows / tabs / queue rows

Hide the circle, then style the `label` as the row:

```css
.st-key-nav_radio label[data-testid="stRadioOption"] > div > div:first-child,
.st-key-status_tabs label[data-testid="stRadioOption"] > div > div:first-child,
.st-key-rail_radio label[data-testid="stRadioOption"] > div > div:first-child{
  display:none !important;
}
```

`display:none` on the circle also collapses the flex gap it occupied, so the text
sits flush left with no extra reset. Keep `role="radiogroup"` styling for the
container-level layout (`display:flex; flex-direction:column; gap:1px` for a nav,
`overflow-x:auto; flex-wrap:nowrap` for a scrollable tab strip).

## Verify the result from computed style

Never conclude "the circles are gone" from a screenshot alone. Count:

```js
(() => {
  const SEL = '.st-key-nav_radio label[data-testid="stRadioOption"] > div > div:first-child';
  const all = [...document.querySelectorAll(SEL)];
  return {total: all.length,
          visible: all.filter(e => getComputedStyle(e).display !== 'none' && e.offsetHeight > 0).length};
})()
```

`{total: 9, visible: 0}` is proof. `total: 0` means your selector is wrong (or you are
on the login page — the container does not exist until after auth), not that the
circle is hidden.

## Verify a mobile layout

The built-in browser tool has no viewport control. Use the Playwright MCP tool:
`browser_resize` `{width: 390, height: 844}` after navigating and logging in, then
inspect with JS rather than trusting a screenshot's framing.

Compare a suspicious measurement against the real rect before editing CSS:

```js
const sb = document.querySelector('[data-testid="stSidebar"]');
const brand = document.querySelector('.brand');
({sidebar: sb.getBoundingClientRect(), brand: brand.getBoundingClientRect()});
```

If the sidebar is `left: 0, width: 300` and the brand sits at `left: 36`, nothing is
clipped — the screenshot was cropped and the CSS is fine.

## Other widgets

The same rule covers `st.selectbox` (`[data-baseweb="select"] > div`),
`st.number_input` (`stNumberInputContainer`), `stExpandSidebarButton` vs
`stSidebarCollapsedControl` (the name varies by version — target **both**), and
`stPopover`. Dump before styling; keep the selector scoped under your own
`.st-key-*` container so a version bump breaks styling loudly rather than leaking
into widgets elsewhere.
