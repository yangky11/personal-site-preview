#!/usr/bin/env python3
"""Render the dependency-free GitHub Pages site from structured data."""

from __future__ import annotations

import html
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PUBLICATIONS = json.loads((ROOT / "data/publications.json").read_text())
PREVIEW_ROOT = "https://yangky11.github.io/personal-site-preview/"

FEATURED_SUMMARIES = {
    "goedel-code-prover": "A proof-search system for producing code together with machine-checkable correctness arguments.",
    "goedel2": "An open theorem-proving model built around scaffolded data synthesis and iterative self-correction.",
    "verina": "A benchmark for the joint generation of code, specifications, and proofs in Lean.",
    "leandojo": "An open environment that connects Lean repositories, retrieval, training data, and learned proof search.",
    "formal-mathematical-reasoning": "A research agenda for AI systems whose mathematical outputs can be checked by formal proof assistants.",
    "proofoptimizer": "A verifier-guided system that makes correct formal proofs shorter, clearer, and easier to inspect.",
}

ARTIFACT_LABELS = {
    "arxiv": "arXiv",
    "cacm": "CACM",
}


def e(value: object) -> str:
    return html.escape(str(value), quote=True)


def head(title: str, description: str, canonical: str, page: str) -> str:
    preview_url = PREVIEW_ROOT + page
    image = PREVIEW_ROOT + "images/kaiyu-yang.jpg"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(description)}">
  <meta name="robots" content="noindex, nofollow">
  <link rel="canonical" href="{e(canonical)}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{e(preview_url)}">
  <meta property="og:image" content="{e(image)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#ffffff">
  <link rel="icon" href="images/favicon.svg?v=3" type="image/svg+xml">
  <link rel="icon" href="images/favicon-32x32.png?v=3" sizes="32x32" type="image/png">
  <link rel="icon" href="images/favicon-16x16.png?v=3" sizes="16x16" type="image/png">
  <link rel="apple-touch-icon" href="images/apple-touch-icon.png?v=3">
  <link rel="manifest" href="images/site.webmanifest?v=3">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&amp;family=Literata:opsz,wght@7..72,500;7..72,600&amp;family=Source+Sans+3:ital,wght@0,400;0,500;0,600;1,400&amp;display=swap" rel="stylesheet">
  <link rel="stylesheet" href="stylesheet.css?v=3">
</head>"""


def site_header(active: str) -> str:
    def nav_link(href: str, label: str, name: str) -> str:
        current = ' aria-current="page"' if active == name and "#" not in href else ""
        return f'<a href="{href}"{current}>{label}</a>'

    home_href = "index.html"
    return f"""<a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="shell nav-wrap">
      <a class="wordmark" href="{home_href}" aria-label="Kaiyu Yang, home"><span aria-hidden="true">KY</span><span>Kaiyu Yang</span></a>
      <nav aria-label="Primary navigation">
        {nav_link('index.html#research', 'Research', 'home')}
        {nav_link('index.html#selected-work', 'Selected work', 'home')}
        {nav_link('archive.html', 'Research record', 'record')}
        <a href="data/Kaiyu_Yang_Resume.pdf">CV</a>
      </nav>
    </div>
  </header>"""


def artifact_links(publication: dict[str, object]) -> str:
    links = []
    for artifact in publication["artifacts"]:
        label = ARTIFACT_LABELS.get(artifact["label"], str(artifact["label"]).capitalize())
        links.append(f'<a href="{e(artifact["url"])}">{e(label)}<span aria-hidden="true">↗</span></a>')
    return "".join(links)


def venue_line(publication: dict[str, object]) -> str:
    parts = [str(publication["venue"]), str(publication["year"])]
    parts.extend(str(item) for item in publication["distinctions"])
    return " · ".join(part for part in parts if part)


def title_markup(publication: dict[str, object]) -> str:
    title = e(publication["title"])
    if publication["title_url"]:
        return f'<a href="{e(publication["title_url"])}">{title}</a>'
    return title


def authors_markup(publication: dict[str, object]) -> str:
    output = []
    for author in publication["authors"]:
        name = e(author["name"])
        if author.get("url"):
            item = f'<a href="{e(author["url"])}">{name}</a>'
        else:
            item = name
        if author.get("self"):
            item = f"<strong>{item}</strong>"
        if author.get("note"):
            item += e(author["note"])
        output.append(item)
    return ", ".join(output) + "."


def media_markup(publication: dict[str, object]) -> str:
    if not publication["media"]:
        return ""
    media = publication["media"][0]
    if media["kind"] == "video":
        return f"""<figure class="pub-media video-media">
            <video controls preload="metadata" playsinline aria-label="{e(media['alt'])}">
              <source src="{e(media['src'])}" type="video/mp4">
            </video>
          </figure>"""
    hover = ""
    media_class = ""
    if media.get("hover_src"):
        media_class = " has-hover"
        hover = f'<img class="media-hover" src="{e(media["hover_src"])}" alt="" width="280" height="180" aria-hidden="true" loading="lazy">'
    return f"""<figure class="pub-media{media_class}">
            <img class="media-base" src="{e(media['src'])}" alt="{e(media['alt'])}" width="280" height="180" loading="lazy">
            {hover}
          </figure>"""


def featured_rows() -> str:
    featured = sorted(
        (item for item in PUBLICATIONS if item["featured"]),
        key=lambda item: item["featured_detail"]["order"],
    )
    rows = []
    for publication in featured:
        detail = publication["featured_detail"]
        links = artifact_links(publication)
        rows.append(f"""<article class="system-row" id="{e(publication['id'])}">
          <div class="system-heading">
            <p class="system-meta">{e(venue_line(publication))}</p>
            <h3>{title_markup(publication)}</h3>
            <p>{e(FEATURED_SUMMARIES[publication['id']])}</p>
            <div class="artifact-links">{links}</div>
          </div>
          <dl class="evidence-line">
            <div><dt>Problem</dt><dd>{e(detail['problem'])}</dd></div>
            <div><dt>System</dt><dd>{e(detail['system'])}</dd></div>
            <div><dt>Evidence</dt><dd>{e(detail['evidence'])}</dd></div>
          </dl>
        </article>""")
    return "\n".join(rows)


def footer() -> str:
    return """<footer class="site-footer">
    <div class="shell footer-grid">
      <div><p class="meta-label">Contact</p><a href="mailto:kaiyuy@alumni.princeton.edu">kaiyuy@alumni.princeton.edu</a></div>
      <div class="footer-links"><a href="archive.html">Research record</a><a href="data/Kaiyu_Yang_Resume.pdf">Résumé</a><a href="data/Kaiyu_Yang_Academic_CV.pdf">Academic CV</a></div>
      <p class="copyright">© <span id="year">2026</span> Kaiyu Yang</p>
    </div>
  </footer>"""


def render_home() -> str:
    description = "Kaiyu Yang leads the Verifiable AI Lab at Apodex, building mathematical capabilities and verification for reliable AI systems."
    return f"""{head('Kaiyu Yang — Verifiable AI', description, 'https://yangky11.github.io/', '')}
<body class="home-page" data-preview="true">
  {site_header('home')}
  <main id="main">
    <section class="hero shell" aria-labelledby="page-title">
      <div class="hero-copy">
        <h1 id="page-title">Kaiyu Yang <span aria-hidden="true">/</span> <span lang="zh-Hans">杨凯峪</span></h1>
        <p class="role">Lead Scientist, Verifiable AI Lab at <a href="https://www.apodex.ai/">Apodex</a></p>
        <p class="thesis">Building capable AI that can be trusted.</p>
        <p class="lede">I lead a small team working across the full stack of mathematical reasoning—from pre-training and mid-training to post-training and agents—and on verification, from formally verified training infrastructure to efficient, reliable verifiers for long-horizon agents.</p>
        <div class="profile-links" aria-label="Profile links">
          <a href="data/Kaiyu_Yang_Resume.pdf">Professional résumé<span aria-hidden="true">↗</span></a>
          <a href="https://scholar.google.com/citations?user=FciCu4EAAAAJ">Google Scholar<span aria-hidden="true">↗</span></a>
          <a href="https://github.com/yangky11">GitHub<span aria-hidden="true">↗</span></a>
          <a href="mailto:kaiyuy@alumni.princeton.edu">Email<span aria-hidden="true">↗</span></a>
        </div>
      </div>
      <figure class="portrait">
        <img src="images/kaiyu-yang.webp" width="176" height="220" alt="Portrait of Kaiyu Yang">
        <figcaption>Redwood City, California</figcaption>
      </figure>
    </section>

    <section class="section section-tinted" id="research" aria-labelledby="research-title">
      <div class="shell">
        <div class="section-intro">
          <p class="meta-label">Research programs</p>
          <h2 id="research-title">Capability and assurance, developed together.</h2>
          <p>Two connected programs define the lab’s work: improve what models can do, and make consequential outputs easier to verify.</p>
        </div>
        <div class="program-grid">
          <article class="program program-math">
            <p class="program-label"><span aria-hidden="true"></span>Mathematical capabilities</p>
            <h3>Reasoning across the model stack</h3>
            <p>Full-stack model development for mathematical reasoning, spanning data, pre-training, mid-training, post-training, inference, and agents.</p>
          </article>
          <article class="program program-verification">
            <p class="program-label"><span aria-hidden="true"></span>Verification</p>
            <h3>Systems worthy of reliance</h3>
            <p>Formal verification for training infrastructure and verifier-driven agents that remain efficient and reliable across long-horizon tasks.</p>
          </article>
        </div>
        <aside class="current-note" aria-label="Current work note">
          <p class="meta-label">Current work</p>
          <p>I also contributed to <a href="https://www.apodex.ai/">Apodex 1.0</a>, a verification-centric system for deep research.</p>
        </aside>
      </div>
    </section>

    <section class="section shell" id="selected-work" aria-labelledby="selected-title">
      <div class="section-intro selected-intro">
        <p class="meta-label">Representative systems</p>
        <h2 id="selected-title">Selected work</h2>
        <p>Public systems and research artifacts spanning model capability, formal methods, and reliable agents.</p>
      </div>
      <div class="system-list">
        {featured_rows()}
      </div>
      <p class="record-link"><a href="archive.html">View the complete research record<span aria-hidden="true">→</span></a></p>
    </section>

    <section class="section section-tinted" aria-labelledby="background-title">
      <div class="shell background-grid">
        <div class="section-intro">
          <p class="meta-label">Background</p>
          <h2 id="background-title">Research, systems, and leadership.</h2>
        </div>
        <ol class="compact-timeline">
          <li><span>Now</span><div><strong>Apodex</strong><p>Lead Scientist, Verifiable AI Lab</p></div></li>
          <li><span>2024–25</span><div><strong>Meta FAIR</strong><p>Research Scientist</p></div></li>
          <li><span>2022–24</span><div><strong>Caltech</strong><p>Computing, Data, and Society Postdoctoral Fellow</p></div></li>
          <li><span>PhD 2022</span><div><strong>Princeton</strong><p>Computer Science</p></div></li>
        </ol>
      </div>
    </section>
  </main>
  {footer()}
  <script>
    document.getElementById('year').textContent = new Date().getFullYear();
    const legacy = new Set(['proofoptimizer','leanfinder','formal-mathematical-reasoning','lips','goedel','goedel2','leancopilot','sciglm','ntp-survey','ntp_survey','leaneuclid','infinigen','metaqnl','nlproofs','imagenet-privacy','attach-juxtapose','rel3d','imagenet-fairness','coqgym','spatialsense','hourglass']);
    const fragment = location.hash.slice(1);
    if (legacy.has(fragment)) location.replace('archive.html#' + fragment);
  </script>
</body>
</html>
"""


def publication_row(publication: dict[str, object]) -> str:
    aliases = "".join(
        f'<span class="anchor-alias" id="{e(alias)}" aria-hidden="true"></span>'
        for alias in publication["aliases"]
    )
    media = media_markup(publication)
    no_media = " no-media" if not media else ""
    summary = f'<p class="pub-summary">{publication["summary_html"]}</p>' if publication["summary_html"] else ""
    artifacts = artifact_links(publication)
    artifacts_block = f'<div class="artifact-links pub-artifacts">{artifacts}</div>' if artifacts else ""
    return f"""<li class="publication{no_media}" id="{e(publication['id'])}">
        {aliases}
        {media}
        <article class="pub-content">
          <h4>{title_markup(publication)}</h4>
          <p class="pub-authors">{authors_markup(publication)}</p>
          <p class="pub-venue">{e(venue_line(publication))}</p>
          {artifacts_block}
          {summary}
        </article>
      </li>"""


def publication_groups() -> str:
    grouped: dict[int, list[dict[str, object]]] = defaultdict(list)
    for publication in PUBLICATIONS:
        grouped[int(publication["year"])].append(publication)
    output = []
    for year in sorted(grouped, reverse=True):
        rows = "\n".join(publication_row(item) for item in grouped[year])
        output.append(f"""<section class="year-group" aria-labelledby="year-{year}">
      <h3 id="year-{year}">{year}</h3>
      <ol class="publication-list">
        {rows}
      </ol>
    </section>""")
    return "\n".join(output)


def render_archive() -> str:
    description = "Kaiyu Yang’s complete research record: publications, systems, talks, teaching, mentoring, service, and professional timeline."
    return f"""{head('Research record — Kaiyu Yang', description, 'https://yangky11.github.io/archive.html', 'archive.html')}
<body class="record-page" data-preview="true">
  {site_header('record')}
  <main id="main">
    <section class="record-hero shell" aria-labelledby="record-title">
      <div>
        <p class="meta-label">Research record / 2016–2026</p>
        <h1 id="record-title">Research record</h1>
        <p class="lede">Publications, open-source systems, talks, teaching, mentoring, service, and the professional history behind my current work.</p>
      </div>
      <div class="cv-downloads" aria-label="Curriculum vitae downloads">
        <a href="data/Kaiyu_Yang_Resume.pdf"><strong>Professional résumé</strong><span>2 pages · default CV</span></a>
        <a href="data/Kaiyu_Yang_Academic_CV.pdf"><strong>Academic CV</strong><span>Complete scholarly record</span></a>
      </div>
    </section>

    <div class="section section-tinted">
      <div class="shell record-layout">
        <aside class="record-nav" aria-label="Research record sections">
          <p class="meta-label">On this page</p>
          <a href="#agenda">Research agenda</a>
          <a href="#publications">Publications</a>
          <a href="#open-source">Open source</a>
          <a href="#workshops">Workshops & talks</a>
          <a href="#media">Media</a>
          <a href="#mentoring">Mentoring</a>
          <a href="#teaching">Teaching</a>
          <a href="#service">Service</a>
          <a href="#timeline">Timeline</a>
        </aside>

        <div class="record-main">
          <section class="record-section research-agenda" id="agenda" aria-labelledby="agenda-title">
            <p class="meta-label">Research agenda</p>
            <h2 id="agenda-title">Verifiable AI</h2>
            <p>I aim to build <strong>verifiable AI</strong> that produces results whose correctness can be trusted without labor-intensive human checking. Today’s AI can generate code, proofs, and arguments at scale, but verifying their correctness often takes more time than doing the work manually. I address this bottleneck by developing <a href="#formal-mathematical-reasoning"><strong>AI capable of formal reasoning</strong></a>. Grounded in formal systems such as Lean, AI can generate solutions paired with concise specifications and machine-checkable proofs. Humans then verify only the specification, while the formal system guarantees correctness. This shifts the role of humans from tedious verification to high-level guidance, enabling faster and more reliable progress in AI-accelerated mathematics, software development, and scientific discovery.</p>
            <p>My research spans AI for formal theorem proving (<a href="#leandojo">LeanDojo</a>, <a href="#coqgym">CoqGym</a>, <a href="#goedel2">Goedel-Prover</a>), autoformalization (<a href="#leaneuclid">LeanEuclid</a>), and applications in formal mathematics and verification, including solving competition-level problems (<a href="#lips">LIPS</a>), assisting mathematicians (<a href="#leancopilot">Lean Copilot</a>, <a href="#leanfinder">Lean Finder</a>), and generating verifiable code (<a href="#verina">Verina</a>). Together, these efforts point towards integrated AI systems that reason rigorously across informal and formal domains and produce verifiable solutions with guaranteed correctness.</p>
          </section>

          <section class="record-section publications-section" id="publications" aria-labelledby="publications-title">
            <p class="meta-label">Research</p>
            <div class="record-heading-row">
              <h2 id="publications-title">Publications & preprints</h2>
              <p>Full bibliography on <a href="https://scholar.google.com/citations?user=FciCu4EAAAAJ">Google Scholar</a>.<br>* Equal contribution; † equal advising.</p>
            </div>
            {publication_groups()}
          </section>

          <section class="record-section" id="open-source" aria-labelledby="open-source-title">
            <p class="meta-label">Systems</p>
            <h2 id="open-source-title">Open-source contributions</h2>
            <p>I’m a core developer of the following repositories:</p>
            <ul class="repo-list">
              <li><a href="https://github.com/lean-dojo/LeanDojo">LeanDojo</a><img src="https://img.shields.io/github/stars/lean-dojo/LeanDojo" alt="GitHub stars for LeanDojo" loading="lazy"></li>
              <li><a href="https://github.com/lean-dojo/ReProver">ReProver</a><img src="https://img.shields.io/github/stars/lean-dojo/ReProver" alt="GitHub stars for ReProver" loading="lazy"></li>
              <li><a href="https://github.com/lean-dojo/LeanCopilot">LeanCopilot</a><img src="https://img.shields.io/github/stars/lean-dojo/LeanCopilot" alt="GitHub stars for LeanCopilot" loading="lazy"></li>
              <li><a href="https://github.com/princeton-vl/CoqGym">CoqGym</a><img src="https://img.shields.io/github/stars/princeton-vl/CoqGym" alt="GitHub stars for CoqGym" loading="lazy"></li>
            </ul>
            <p class="secondary-record">Additional public systems include <a href="https://github.com/Goedel-LM/Goedel-Prover-V2">Goedel-Prover-V2</a>, <a href="https://github.com/Goedel-LM/Goedel-Prover">Goedel-Prover</a>, <a href="https://github.com/sunblaze-ucb/verina">Verina</a>, <a href="https://github.com/loganrjmurphy/LeanEuclid">LeanEuclid</a>, <a href="https://github.com/princeton-nlp/NLProofS">NLProofS</a>, <a href="https://github.com/princeton-vl/MetaQNL">MetaQNL</a>, and <a href="https://github.com/princeton-vl/infinigen">Infinigen</a>.</p>
          </section>

          <section class="record-section" id="workshops" aria-labelledby="workshops-title">
            <p class="meta-label">Community</p>
            <h2 id="workshops-title">Workshops & invited talks</h2>
            <ul class="detail-list">
              <li><span>Organizer · 2026</span><p><a href="https://mathai-2026.github.io/">6th Workshop on Mathematical Reasoning and AI</a>, NeurIPS 2026.</p></li>
              <li><span>Organizer · 2025</span><p><a href="https://mathai2025.github.io/">5th Workshop on Mathematical Reasoning and AI</a>, NeurIPS 2025.</p></li>
              <li><span>Organizer · 2023</span><p><a href="https://mathai2023.github.io/">3rd Workshop on Mathematical Reasoning and AI</a> (<a href="https://neurips.cc/virtual/2023/workshop/66522">video</a>) and <a href="https://machine-learning-for-theorem-proving.github.io/">Machine Learning for Theorem Proving tutorial</a> (<a href="https://neurips.cc/virtual/2023/tutorial/73946">video</a>), NeurIPS 2023.</p></li>
              <li><span>2025</span><p><strong>Formal Reasoning Meets LLMs.</strong> USC, Duke, Georgia Tech, ICERM, Simons Institute, UC Berkeley, and Rutgers.</p></li>
              <li><span>2024</span><p><strong>Towards an AI Mathematician.</strong> Brown, UCLA, University of Chicago, Meta FAIR, and UT Austin.</p></li>
              <li><span>2023–24</span><p>Talks on Lean Copilot, theorem proving, and LeanDojo at Lean Together, NeurIPS, Stanford, AITP, CMU, and Rutgers.</p></li>
              <li><span>2022–23</span><p>Talks on neurosymbolic reasoning and verifier-guided search at UCLA, UCSB, USC, Google, and N2Formal.</p></li>
              <li><span>2022</span><p><strong>Teaching Machines to Reason Symbolically.</strong> OpenAI, Google, University of Pennsylvania, NSF Expeditions, and Caltech.</p></li>
            </ul>
          </section>

          <section class="record-section" id="media" aria-labelledby="media-title">
            <p class="meta-label">Press</p>
            <h2 id="media-title">Selected media</h2>
            <ul class="detail-list">
              <li><span>Scientific American · 2024</span><p><a href="https://www.scientificamerican.com/article/mathematicians-newest-assistants-are-artificially-intelligent/">Mathematicians’ Newest Assistants Are Artificially Intelligent</a></p></li>
              <li><span>MarkTechPost · 2023</span><p><a href="https://www.marktechpost.com/2023/07/01/can-llms-generate-mathematical-proofs-that-can-be-rigorously-checked-meet-leandojo-an-open-source-ai-playground-with-toolkits-benchmarks-and-models-for-large-language-models-to-prove-formal-theore/">Can LLMs Generate Mathematical Proofs that can be Rigorously Checked?</a></p></li>
              <li><span>Princeton · 2022</span><p><a href="https://insights.princeton.edu/2022/01/tradeoff-privacy-algorithm-performance/">Exploring the Tradeoff Between Privacy and Algorithm Performance</a></p></li>
              <li><span>Princeton · 2020</span><p><a href="https://engineering.princeton.edu/news/2020/02/12/researchers-devise-approach-reduce-biases-computer-vision-data-sets">Researchers Devise Approach to Reduce Biases in Computer Vision Data Sets</a></p></li>
              <li><span>Wired · 2019</span><p><a href="https://www.wired.com/story/ai-biased-how-scientists-trying-fix">AI Is Biased. Here’s How Scientists Are Trying to Fix It</a></p></li>
            </ul>
          </section>

          <section class="record-section" id="mentoring" aria-labelledby="mentoring-title">
            <p class="meta-label">People</p>
            <h2 id="mentoring-title">Research mentoring</h2>
            <p>I’m fortunate to have worked with many talented students and junior researchers:</p>
            <ul class="detail-list">
              <li><span>2025</span><p><a href="https://www.zhaoyu-li.com/">Zhaoyu Li</a> · PhD student, University of Toronto</p></li>
              <li><span>2024–25</span><p><a href="https://jc-chen1.github.io/">Jiacheng Chen</a> · undergraduate, SCUT → PhD student, CUHK</p></li>
              <li><span>2023–24</span><p><a href="https://peiyang-song.github.io/">Peiyang Song</a> · undergraduate, UCSB → undergraduate, Caltech</p></li>
              <li><span>2023</span><p><a href="https://chalamala.com/">Rahul Chalamala</a> · undergraduate, Caltech → researcher, Together AI</p></li>
              <li><span>2022–23</span><p><a href="https://billysx.github.io/">Shixing Yu</a> · master’s student, UT Austin → PhD student, Cornell</p></li>
              <li><span>2021</span><p><a href="https://genechou.com/">Gene Chou</a> · undergraduate, Princeton → PhD student, Cornell</p></li>
              <li><span>2019–20</span><p><a href="https://www.linkedin.com/in/jacqueline-yau-836b0a132/">Jacqueline Yau</a> · master’s student, Stanford → PhD student, UIUC</p></li>
            </ul>
          </section>

          <section class="record-section" id="teaching" aria-labelledby="teaching-title">
            <p class="meta-label">Education</p>
            <h2 id="teaching-title">Teaching</h2>
            <ul class="detail-list">
              <li><span>Spring 2025</span><p>Guest co-instructor, <a href="https://llmagents-learning.org/sp25">Advanced Large Language Model Agents</a>, UC Berkeley & MOOC.</p></li>
              <li><span>Spring 2025</span><p>Guest lecturer, <a href="https://awesome-genai.github.io/">AIST 5030: Generative Artificial Intelligence</a>, CUHK.</p></li>
              <li><span>2024</span><p>Guest lecturer, <a href="https://sites.google.com/view/cs-159-2024/home">CS 159: Large Language Models for Reasoning</a>, Caltech.</p></li>
              <li><span>2021</span><p>Teaching assistant, <a href="https://nlp.cs.princeton.edu/cos484-sp21/">COS 485/585: Natural Language Processing</a>, Princeton.</p></li>
              <li><span>2013–16</span><p>Head teaching assistant, <a href="https://dsa.cs.tsinghua.edu.cn/~deng/ds/index.htm">Data Structures and Algorithms</a>, Tsinghua.</p></li>
            </ul>
          </section>

          <section class="record-section" id="service" aria-labelledby="service-title">
            <p class="meta-label">Field service</p>
            <h2 id="service-title">Professional service</h2>
            <ul class="detail-list">
              <li><span>Area chair</span><p>ICML 2025 & 2026; NeurIPS 2026; ECCV 2024.</p></li>
              <li><span>Reviewer</span><p>NSF panel; National Academies workshop proceedings; ERC Advanced Grant; ICML, NeurIPS, ICLR, JMLR, TPAMI, CVPR, ICCV, and ECCV.</p></li>
              <li><span>Awards</span><p>Siebel Scholar (2022); CVPR Outstanding Reviewer (2020, 2021); Tsinghua Outstanding Teaching Assistant (2015, 2016).</p></li>
            </ul>
          </section>

          <section class="record-section" id="timeline" aria-labelledby="timeline-title">
            <p class="meta-label">Background</p>
            <h2 id="timeline-title">Professional timeline</h2>
            <ul class="detail-list timeline-list">
              <li><span>2026–present</span><p><strong>Apodex</strong><br>Lead Scientist, Verifiable AI Lab</p></li>
              <li><span>2024–25</span><p><strong>Meta Fundamental AI Research</strong><br>Research Scientist</p></li>
              <li><span>2022–24</span><p><strong>California Institute of Technology</strong><br>Computing, Data, and Society Postdoctoral Fellow<br>Advisors: <a href="https://www.yisongyue.com/">Yisong Yue</a> and <a href="https://www.eas.caltech.edu/people/perona">Pietro Perona</a>. Research collaborator: <a href="https://www.cs.utexas.edu/~swarat/">Swarat Chaudhuri</a>.</p></li>
              <li><span>2022</span><p><strong>Princeton University</strong><br>PhD in Computer Science. PhD advisor: <a href="https://www.cs.princeton.edu/~jiadeng/">Jia Deng</a>.</p></li>
              <li><span>2018</span><p><strong>University of Michigan</strong><br>MS in Computer Science and Engineering</p></li>
              <li><span>2016</span><p><strong>Tsinghua University</strong><br>BEng in Computer Science; BS in Mathematics</p></li>
            </ul>
          </section>
        </div>
      </div>
    </div>
  </main>
  {footer()}
  <script>document.getElementById('year').textContent = new Date().getFullYear();</script>
</body>
</html>
"""


def main() -> None:
    if len(PUBLICATIONS) != 29:
        raise ValueError(f"Expected 29 publications, found {len(PUBLICATIONS)}")
    # Keep committed build artifacts reviewable even when optional template
    # fragments render as empty strings on otherwise indented lines.
    clean = lambda html: "\n".join(line.rstrip() for line in html.splitlines()) + "\n"
    (ROOT / "index.html").write_text(clean(render_home()))
    (ROOT / "archive.html").write_text(clean(render_archive()))
    print("Rendered index.html and archive.html")


if __name__ == "__main__":
    main()
