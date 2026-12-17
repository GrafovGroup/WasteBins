# Restore or edit WasteBins.ca

The preserved site is a public-site recovery. It provides an independent static front end with editable page files and local assets. You can work without the old host, DNS, GitHub or a connection once you have a copy. Use Python 3.9 or newer. Allow roughly 3 GB free for a working copy plus exports and several more GB if doing both restore drills. Keep an untouched master.

## From the private recovery ZIP

Compare the ZIP’s SHA-256 with the separately supplied checksum before opening it. On macOS, use `shasum -a 256 FILE.zip`. Extract into a **new** folder and open a terminal there. In Windows use a recent Python distribution with the `py -3` launcher in place of `python3`. Run the verification before editing anything.

```sh
shasum -a 256 -c PACKAGE-SHA256.txt
python3 tools/verify.py
python3 editable/project.py serve editable/dist
```

Open [the English home](http://127.0.0.1:8787/) or [the French home](http://127.0.0.1:8787/fr). Stop with Ctrl+C. Use `python3 editable/project.py preview` to build from your current edits and serve a temporary copy. The ZIP contains additional private information. Do not publish it.

## From GitHub

Clone [GrafovGroup/WasteBins](https://github.com/GrafovGroup/WasteBins). For a point-in-time restore, select the full commit printed in the ZIP’s START-HERE file or the handoff report. No Git LFS, submodules, npm install, original developer tools or cloud account are required.

```sh
git clone https://github.com/GrafovGroup/WasteBins.git WasteBins-restore
cd WasteBins-restore
git rev-parse HEAD
python3 tools/verify.py
python3 recovery/rebuild.py my-site
python3 my-site/project.py build
python3 recovery/check.py my-site/dist
python3 my-site/project.py serve
```

Open [the searchable index](lookup.html) and [visual gallery](../recovery/reference/index.html) directly from disk. Preview links in the index use port 8787. The server only listens on 127.0.0.1. If another task already uses that port, pass `--port 8790` to the serve or preview command and open the new address manually.

## Work independently

Copy `my-site` or the ZIP’s `editable` folder anywhere, even onto a disconnected machine. Read its README or the [source editing guide](../recovery/PROJECT.md.in). All input to the builder is in that directory. Do not edit files under `dist` as your source of truth. For example, edit `pages/quote/body.html`, update the header or footer in `templates/`, and then run the following from inside the editable project.

```sh
python3 project.py build revised
python3 project.py serve revised
```

The generator refuses to replace existing directories. Choose new names for subsequent revisions. Run the original comparison before editing. Intentional changes will naturally differ from the preserved pages. The searchable exports are independent editorial references. Editing JSON in the archive does not write into your site. See [component and client details](../recovery/FORMS.md) and [content dictionary](../archive/content/README.md).

## Check a second recovery

For the ZIP, independently extract a **new project** from the archived material, even though an editable one is already present. The following commands run in the extracted ZIP root.

```sh
python3 recovery/rebuild.py rebuilt
python3 rebuilt/project.py build
python3 recovery/check.py rebuilt/dist
python3 private/recovery.py compare editable/dist rebuilt/dist
```

The helper also provides `restore ZIP_FILE NEW_DIRECTORY --sha256 ZIP_SHA256`. Use the hash from outside the ZIP. You can use the same compare command with the path to a clean GitHub export in place of rebuilt/dist. Inspect [verification](VERIFICATION.md) to reproduce browser and HTTP checks.

## Rehosting

1. Keep the domain, nameservers, email forwarding and old hosting in service. Obtain the original project and any private data, server exports, quote and attribution logs, analytics and consent history, deployment configuration and administrative access if available. Export keys securely outside this repository.
2. Deploy only the generated static files to an isolated staging host. Keep the archive, notes, tools and lookup out of the web root. Serve each path from its index.html without changing the address. Retain query strings. Apply the response codes in `redirects.json` and redirect non-root trailing slashes with 308. Keep aliases until the [migration plan](SEO-AEO.md) has been reviewed. Supply an appropriate 404 body and status for missing pages. The preview blocks indexing through HTTP headers. Protect any public staging copy separately.
3. Implement and test real quote and contact handling, error handling, rate controls, storage, alerting, bilingual delivery and retention. Confirm who receives each message. Decide whether tracking is a demo or needs a working service. Configure analytics and consent separately. Check claims, prices, shipping, insurance, external links and legal text with the business.
4. Confirm both hostnames, TLS, email and redirects on the replacement. Compare sitemaps, canonicals, translations, structured answers, social cards and page content. Test the launch with synthetic submissions to the replacement only, including receipt, failure and retry paths. Check neither host is unintentionally blocked by staging restrictions.
5. Keep a rollback copy available, change traffic deliberately, then monitor crawl errors, lead delivery and inbound email. Only retire the old host when replacement service and data retention have been verified.
