# david-gimeno.github.io

Personal website. Plain HTML and CSS, no framework.

## Put it online

1. On GitHub, create a **public** repository named exactly `david-gimeno.github.io`.
2. Choose **Add file > Upload files**, drag in everything inside this folder (including `fonts` and `images`), and commit.
3. Open **Settings > Pages**. Under *Build and deployment*, choose **Deploy from a branch**, then branch `main` and folder `/ (root)`, and save.
4. After a few minutes the site is at https://david-gimeno.github.io

## Update it

| To change | Edit |
| --- | --- |
| News, bio, research, data and code | `index.html` |
| Positions, awards, projects, teaching | `cv.html` |
| Publications | `publications.bib`, then run `python3 build.py` |
| Colours | the first lines of `style.css` |
| Photo | replace `images/profile.jpg` with another square photo |

`build.py` needs only Python 3.8 or newer. It rewrites the text between the `BUILD` markers in
`index.html` and `publications.html`, so don't edit those parts by hand.

Fonts: Familjen Grotesk and Atkinson Hyperlegible, both under the SIL Open Font License.
