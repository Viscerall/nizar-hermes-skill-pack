# Countdown timer on a hand-written site

Personal pages (invitation sites, "days until we meet" counters) drive a timer from one date in a config object. Three defects recur, and all three surface as the same complaint: *it says the day is already here.*

## 1. No initial render

`setInterval(fn, 1000)` fires its first tick a second later. The markup ships hardcoded zeros (`<span id="hari">0</span>`), so for that first second the page displays a complete, plausible, wrong answer: `0 Hari 0 Jam 0 Menit 0 Detik`.

Render once immediately, then start the interval, and let the render function stop it:

```js
if (renderCountdown()) {
    const timer = setInterval(() => { if (!renderCountdown()) clearInterval(timer); }, 1000);
}
```

Have `renderCountdown` return `false` once the target has passed, so the interval ends itself instead of being cleared from inside the callback.

## 2. The "today" branch locks the display forever

```js
if (distance < 0) {
    clearInterval(updateCountdown);
    countdownElement.innerHTML = "<h3>Hari ini kita bertemu!</h3>";
    return;
}
```

`distance < 0` is true for one second after the target and for every second of every month after it. Once the date passes, this replaces the timer permanently — so a page with a stale target does not show a wrong count, it shows a finished one. That is why the report reads *already the target day* rather than *wrong number*.

Bound the message to a window:

```js
if (distance <= 0) {
    const lewat = Math.abs(distance);
    countdownElement.innerHTML = lewat < 86400000
        ? "<h3>Hari ini kita bertemu!</h3>"
        : "<h3>Sampai jumpa di pertemuan berikutnya</h3>";
    return false;
}
```

## 3. No guard on the parsed date

`new Date("2026-13-06")` is `NaN`, every arithmetic result becomes `NaN`, and the boxes print `NaN`. Check once, before starting anything:

```js
if (isNaN(targetDate)) { /* plain message, no interval */ }
```

## Timezone: do not append `Z`

Per ECMAScript, `new Date("2026-12-06T10:00:00")` — a date-time with no offset — parses as **local time**. The same string with `Z` is UTC, which shifts the countdown by the viewer's offset (seven hours in WIB). Date-only forms (`"2026-12-06"`) parse as UTC, so always include the time component.

Write the date exactly as the user states it and leave the offset off. Never "normalise" it to UTC.

## Verify before pushing

```bash
node --check app.js
```

A syntax error here blanks the whole page, because all rendering lives in that one file. Then confirm the target is still in the future — a target that has already passed reproduces the exact bug just fixed:

```bash
python -c "from datetime import datetime; print(datetime(2026,12,6,10,0)-datetime.now())"
```

If that prints a negative interval, the year is wrong. Ask for `date` rather than assuming which year the user meant.

## Stale config is indistinguishable from broken code

`config.js` is fetched at runtime and cached by both browser and CDN. After changing the target date the user can still be served the old one — and an old *past* date triggers defect 2, producing a "still broken" report for a fix that already deployed. Verify what the server actually sends before touching logic:

```bash
curl -s "https://<site>/config.js?t=$(date +%s)" | grep -n 'tanggal'
```

Then tell the user to hard-refresh. Debugging code against a stale payload wastes a full round-trip and can end in "fixing" something that was already correct.
