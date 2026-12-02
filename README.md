# Free Windows builds of open-source tools (unofficial)

The source of the download page, published with GitHub Pages.

- `index.html` is the whole site: one file, no external scripts, fonts or images.
- The download buttons, version, size and SHA-256 are filled in by a small script that asks the GitHub API for the latest release of each tool's repository. **Publishing a new release updates the page by itself; no edit is needed.** If GitHub cannot be reached, the page falls back to a plain link to the release page.
- To change wording (what was tested, good to know), edit the text in `index.html` and commit.
- To add a tool: copy one `<article class="card" data-repo="REPO-NAME">` block, change its text and links, and set `data-repo` to the repository name (it must belong to the same GitHub user as set by `OWNER` in the script).

The page sets no cookies and has no analytics.
