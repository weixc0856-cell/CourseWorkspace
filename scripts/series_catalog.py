"""Refresh local delivery and build navigation without following legacy junctions."""
from pathlib import Path
import sys
from html import escape
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'CourseControl/src'))
from course_control.platform.workspace_layout import content_root

GROUPS = {
    'ai-physics-system-engineering': 'AI 底层物理与系统工程',
    'automotive-aerodynamics': '汽车空气动力学',
    'economic-stories': '经济史纪录片',
    '_experiments': '独立试作与测试',
}
MARK = '<!doctype html><!-- series-catalog -->'


def render(root, area):
    base = root/area
    title = '交付物' if area == 'deliver' else '制作过程文件'
    other = 'build' if area == 'deliver' else 'deliver'
    out = base/'index.html'
    if out.exists() and not out.read_text('utf8').startswith(MARK):
        raise ValueError(out)
    stray = [f.name for f in base.iterdir() if f.suffix == '.lnk' or f.resolve() != f.absolute()
             or (f.is_dir() and f.name not in GROUPS and (area == 'deliver' or f.name.startswith(('ep0','ep1','t1-','t2-','t3-','south-sea','tulip-'))))]
    if stray:
        raise ValueError(f"Unexpected flat paths in {base}: {stray}")
    sections = []
    nav = []
    for key, label in GROUPS.items():
        group = base/key
        if group.resolve() != base.resolve()/key or not group.is_dir():
            raise ValueError(group)
        items = [p for p in group.iterdir() if p.is_dir()]
        items.sort(key=lambda p: (p.name != 'tulip-mania-v2', p.name))
        nav.append(f'<a href="#{key}">{label} · {len(items)}</a>')
        rows = []
        for item in items:
            folder = item
            if not folder.is_dir() or folder.resolve() != folder.absolute():
                raise ValueError(folder)
            href = quote(folder.relative_to(base).as_posix())
            preview = ''
            if area == 'deliver':
                for file in ('final-v2/review.html','index.html','review.html','v5/watch.html'):
                    if (folder/file).is_file():
                        preview = f'<a href="{href}/{file}">审阅 ↗</a>'
                        break
            badge = ''
            rows.append(f'<article><a href="{href}/">{escape(folder.name)}</a>{badge}{preview}</article>')
        sections.append(f'<section id="{key}"><h2>{label}</h2>{"".join(rows)}</section>')
    css = """body{font:16px/1.6 system-ui;margin:5vw auto;padding:0 4vw;max-width:1080px;
    background:#f4f7fa;color:#173455}nav,article{display:flex;gap:14px;align-items:center;flex-wrap:wrap}
    a{color:#1263ac;text-decoration:none}a:hover{text-decoration:underline}
    nav a,section{background:white;padding:10px 20px;border-radius:12px}
    section{margin-top:28px}article{border-top:1px solid #e5ecf2;padding:12px 0}
    article a:first-child{flex:1;overflow-wrap:anywhere;color:#173455}small{color:#637588}"""
    switch = '查看制作过程文件' if area == 'deliver' else '返回交付物'
    out.write_text(f'{MARK}<html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                   f'<title>{title}</title><style>{css}</style><body><a href="../{other}/index.html">{switch} ↗</a>'
                   f'<h1>{title}</h1><nav>{"".join(nav)}</nav>{"".join(sections)}</body></html>', 'utf8')
    print(out)


if __name__ == '__main__':
    root = content_root(Path(__file__).resolve().parents[1])
    for area in ('deliver', 'build'):
        render(root, area)
