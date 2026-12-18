"""Render the bilingual fallback from the same YAML and front matter as Jekyll."""
import base64
import re
from datetime import datetime
from html import escape
from pathlib import Path
from string import Template

import yaml

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("zh", "en")


def text(value):
    return escape(str(value))


def pair(data, key):
    return "".join(f'<span class="{lang}">{text(data[lang][key])}</span>' for lang in LANGUAGES)


def items(values):
    return '<ul class="dash-list">' + "".join(f"<li>{text(v)}</li>" for v in values or []) + "</ul>"


def tags(values):
    return '<div class="tag-row">' + "".join(
        f'<span class="tag">{text(v)}</span>' for v in values or []
    ) + "</div>"


def collection(name):
    records = []
    for path in sorted((ROOT / name).rglob("*.md")):
        match = re.match(r"\A---\n(.*?)\n---\s*(?:\n|$)", path.read_text(encoding="utf-8"), re.S)
        if not match:
            raise ValueError(f"{path.name} 缺少 front matter")
        records.append((path.relative_to(ROOT / name).as_posix(), yaml.safe_load(match[1])))
    return records


def cards(records, lang, kind):
    result = []
    for index, (key, entry) in enumerate(records, 1):
        card = entry.get(lang) or entry["zh"]
        if kind == "project":
            badge = f'<span class="project-index" aria-hidden="true">{index:02}</span>'
            technology = tags(card.get("tech"))
        else:
            badge = f'<span class="tag tag-accent pub-type">{text(card["type"])}</span>'
            technology = ""
        result.append(f'''<article class="card {kind}-entry" data-source="{text(key)}">
  {badge}
  <h3 class="{kind}-title">{text(card["title"])}</h3>
  <div class="{kind}-meta">{text(card["meta"])}</div>
  <p class="{kind}-desc">{text(card["desc"])}</p>
{technology}
</article>''')
    return "\n".join(result)


def work(roles, lang):
    result = []
    for role in roles:
        entry = role.get(lang) or role["zh"]
        result.append(f'''<div class="card">
  <div class="work-header">
    <div><div class="work-role">{text(entry["role"])}</div>
    <div class="work-company">{text(entry["company"])}</div></div>
    <div class="work-meta">{text(entry["period"])}</div>
  </div>
  {items(entry.get("bullets"))}
</div>''')
    return "\n".join(result)


def skills(categories):
    groups = "".join(
        f'<div class="skill-category"><span class="skill-category-label">{text(c["category"])}</span>'
        f'{tags(c["items"])}</div>' for c in categories
    )
    return f'<div class="card">{groups}</div>'


def education(entry):
    details = ""
    if entry.get("courses"):
        details = (f'<details class="courses"><summary>{text(entry["courses_label"])}</summary>'
                   f'{tags(entry["courses"])}</details>')
    return f'''<div class="card">
  <div class="edu-header"><span class="edu-school">{text(entry["school"])}</span>
  <span class="edu-meta">{text(entry["period"])}</span></div>
  <p class="edu-detail">{text(entry["detail"])}</p>
  {items(entry.get("honors"))}
  {details}
</div>'''


def render(data):
    person = data["personal"]
    social = data["social"]
    roles = data.get("experience", {}).get("roles")
    if roles is None:
        roles = []
    if not isinstance(roles, list):
        raise ValueError("_data/experience.yml 的 roles 必须是数组或空值")
    projects, publications = collection("_projects"), collection("_publications")
    labels = {lang: {i["id"]: i["label"] for i in data["navigation"][lang]} for lang in LANGUAGES}
    sections = []
    nav = []

    def add(name, content=None):
        label = pair(labels, name)
        nav.append(f'<a href="#{name}">{label}</a>')
        if content:
            body = "\n".join(f'<div class="{lang}">{content(lang)}</div>' for lang in LANGUAGES)
            sections.append(f'<section class="section" id="{name}">\n'
                            f'<h2 class="section-title">{label}</h2>\n{body}\n</section>')

    add("about")
    link = ""
    if projects:
        add("projects", lambda lang: cards(projects, lang, "project"))
        link = ('<a href="#projects" class="primary-action"><span class="zh">查看项目</span>'
                '<span class="en">Projects</span> ↓</a>')
    if roles:
        add("experience", lambda lang: work(roles, lang))
    add("skills", lambda lang: skills(data["skills"][lang]))
    if publications:
        add("publications", lambda lang: cards(publications, lang, "pub"))
    add("education", lambda lang: education(data["education"][lang]))
    add("contact")

    zh_date = person["zh"]["footer_updated"].split("：")[-1]
    date = datetime.strptime(zh_date, "%Y 年 %m 月 %d 日")
    en_date = person["en"]["footer_updated"].removeprefix("Last updated: ")
    months = "January February March April May June July August September October November December".split()
    if en_date != f"{months[date.month-1]} {date.day}, {date.year}":
        raise ValueError("中英文页脚日期不一致，请运行 python update-date.py")

    def read(name):
        return (ROOT / name).read_text(encoding="utf-8").strip()

    links = {key: text(social[key]) for key in
             ("email", "github", "github_display", "gitee", "gitee_display", "x", "x_display")}
    for key in ("github", "gitee", "x"):
        if not links[key].lower().startswith(("https://", "http://")):
            links[key] = "#"
    return Template(read("docs/offline.template.html")).substitute(
        **links, date=date.date().isoformat(), zh_date=text(zh_date), en_date=text(en_date),
        name=text(person["zh"]["name"]), names=pair(person, "name"), taglines=pair(person, "tagline"),
        contact=pair(labels, "contact"), wechat=pair(social, "wechat"), copyright=pair(person, "footer_copyright"),
        updated=pair(person, "footer_updated"), avatar=base64.b64encode((ROOT / "assets/avatar.jpg").read_bytes()).decode(),
        theme_init=read("_includes/theme-init.html"), css=read("style.css"), js=read("script.js"),
        projects_link=link, nav="\n".join(nav), sections="\n".join(sections),
    ) + "\n"
