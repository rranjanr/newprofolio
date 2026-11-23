# CSS build (not deployed)

The site used to load Tailwind from `cdn.tailwindcss.com`, which compiles CSS in the visitor's browser and
blocks rendering. On a throttled phone that cost about 1.2 to 1.5 seconds of LCP. Each page now links one
prebuilt, purged bundle in `/css/tw-<key>.css`. The Tailwind theme for each bundle lives in `themes/`.

**When you add or change Tailwind classes in any page, rebuild:**

```
cd _build
npm install      # first time only
npm run build
```

A new page should copy the `<link rel="stylesheet" href="/css/tw-....css">` line from a similar page.
The build picks it up automatically. GitHub Pages (Jekyll) does not publish folders that start with `_`.
