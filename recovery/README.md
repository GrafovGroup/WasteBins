# Independent reconstruction

[Restore and edit](../docs/RESTORE.md) · [Project guide](PROJECT.md.in) · [Controls, forms and backend](FORMS.md) · [Live design gallery](reference/index.html) · [Measurements](reference/README.md)

From the repository root, run `python3 recovery/rebuild.py my-site`. This creates a standalone site directory. Open it in Codex and run `python3 project.py preview` from there. Point your browser at [localhost](http://127.0.0.1:8787/). Python’s standard library handles both building and previewing.

The extractor separates page markup, SEO metadata and data values from 19 templates. It retains the source CSS, fonts, icons, original and responsive media. It uses server-rendered content, the original JSON-LD and reconstructed client controls. It does not run downloaded JavaScript. The original Next.js and analytics runtime is absent from the export. Templates, UI code, page files and asset paths are ordinary editable files. The public archive contains the generator and all inputs. A generated working copy and a tested static export are also included in the private ZIP.

Read [the changes and evidence](../docs/VERIFICATION.md) before using the copy. The preserved raw HTML and scripts can contact outside services if served directly. Use the independent preview.
