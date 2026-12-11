// Clean publication-grade Typst template for clinical & vision-science preprints.
// Enforces receipt-bound values via R(data, key): missing key aborts compilation.

#let R(data, key) = {
  if key not in data {
    panic("Missing receipt key in paper: " + key)
  }
  str(data.at(key))
}

#let opto_paper(
  title: "",
  header_title: "",
  subtitle: none,
  authors: (),
  affiliations: (),
  date: "",
  abstract: [],
  keywords: (),
  epistemic_note: none,
  coi_note: none,
  body,
) = {
  let running_title = if header_title != "" { header_title } else { title }
  set document(title: title, author: authors)
  set page(
    paper: "us-letter",
    margin: (x: 0.84in, y: 0.76in),
    numbering: "1",
    number-align: center,
    header: context {
      if counter(page).get().first() > 1 {
        set text(size: 8.3pt, fill: luma(100))
        grid(
          columns: (1fr, auto),
          align(left)[#running_title],
          align(right)[Preprint — C. Hamilton, O.D.],
        )
        line(length: 100%, stroke: 0.4pt + luma(180))
      }
    },
  )
  set text(font: "New Computer Modern", size: 9.8pt, lang: "en")
  set par(justify: true, leading: 0.55em)
  set heading(numbering: "1.1")
  show heading.where(level: 1): it => {
    v(0.68em)
    set text(size: 11.6pt, weight: "bold", fill: rgb("#16324f"))
    block(sticky: true, it)
    v(0.16em)
  }
  show heading.where(level: 2): it => {
    v(0.46em)
    set text(size: 10.2pt, weight: "bold", fill: rgb("#24496e"))
    block(sticky: true, it)
    v(0.12em)
  }
  show table: set text(size: 8.5pt)
  show table.cell: set par(justify: false, leading: 0.46em)

  // Title block
  align(left)[
    #set text(hyphenate: false)
    #text(size: 15.2pt, weight: "bold", fill: rgb("#10253a"))[#title]
    #if subtitle != none [
      #v(0.2em)
      #text(size: 10.2pt, style: "italic", fill: luma(65))[#subtitle]
    ]
    #v(0.45em)
    #text(size: 10pt, weight: "semibold")[#authors.join(", ")] \
    #text(size: 8.8pt, fill: luma(75))[#affiliations.join(" · ")] \
    #text(size: 8.7pt, fill: luma(90))[#date]
  ]
  v(0.45em)
  line(length: 100%, stroke: 0.9pt + rgb("#16324f"))
  v(0.4em)

  // Abstract box
  block(
    fill: rgb("#f5f7fa"),
    stroke: (left: 2.5pt + rgb("#16324f")),
    inset: (x: 10pt, y: 7.5pt),
    width: 100%,
  )[
    #text(weight: "bold", size: 9.2pt, fill: rgb("#16324f"))[Abstract] \
    #set text(size: 9.2pt)
    #abstract
    #if keywords.len() > 0 [
      #v(0.28em)
      #text(weight: "bold", size: 8.5pt)[Keywords:] #text(size: 8.5pt)[#keywords.join("; ")]
    ]
  ]

  if epistemic_note != none [
    #v(0.38em)
    #block(
      breakable: false,
      fill: rgb("#fffaf0"),
      stroke: 0.6pt + rgb("#c47f17"),
      inset: (x: 10pt, y: 6pt),
      width: 100%,
    )[
      #set text(size: 8.4pt)
      #text(weight: "bold", fill: rgb("#8a5300"))[Clinical, Optical & Verification Scope Boundary: ]
      #epistemic_note
    ]
  ]

  if coi_note != none [
    #v(0.32em)
    #block(
      breakable: false,
      fill: rgb("#f7f7f7"),
      stroke: 0.5pt + luma(180),
      inset: (x: 10pt, y: 6pt),
      width: 100%,
    )[
      #set text(size: 8.4pt)
      #text(weight: "bold")[Commercialization & Disclosures: ]
      #coi_note
    ]
  ]

  v(0.45em)
  body
}
