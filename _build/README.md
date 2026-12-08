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

## Icons

Pages link `/css/icons.css`, a copy of Font Awesome Free holding only the icons the site uses (about 24 KB
instead of about 287 KB). The usual `fas fa-...` and `fab fa-...` classes still work for the icons in it.

**After using a new icon, check it is included:** `python _build/icons.py --check`

If one is missing, download `@fortawesome/fontawesome-free` 6.5.1, unpack it, then run
`python _build/icons.py --source <unpacked folder>` (needs `pip install fonttools brotli`) and bump
`VERSION` in the script so browsers fetch the new fonts.
