"""Deterministic WeChat-compatible HTML renderer. Handles layout/compatibility only, not writing."""
from __future__ import annotations
import html, json, re, statistics
from pathlib import Path
from typing import Any
try:
    from tools.base_tool import BaseTool, ToolResult, ToolRuntime, ToolStability, ToolTier, Determinism
except Exception:
    class BaseTool: pass
    class ToolResult:
        def __init__(self, success=True, data=None, artifacts=None, error=None, cost_usd=0.0, **kw): self.success=success; self.data=data or {}; self.artifacts=artifacts or []; self.error=error
    class _E: 
        def __init__(self,v): self.value=v
    ToolRuntime=ToolStability=ToolTier=Determinism=type('E',(),{'LOCAL':_E('local'),'BETA':_E('beta'),'PUBLISH':_E('publish'),'DETERMINISTIC':_E('deterministic')})

SEMANTIC_COLORS={'concept':'#1D4ED8','mechanism':'#047857','conclusion':'#C2410C','risk':'#B91C1C'}


def count_article_units(text:str)->int:
    """Count CJK characters plus non-CJK words."""
    plain=re.sub(r'<[^>]+>',' ',text)
    cjk=len(re.findall(r'[\u3400-\u9fff]', plain))
    noncjk=re.sub(r'[\u3400-\u9fff]',' ',plain)
    words=len(re.findall(r"[A-Za-z0-9][A-Za-z0-9_+.#/-]*", noncjk))
    return cjk+words


def _effective_len(v:Any)->int:
    s=re.sub(r'<[^>]+>','',str(v or ''))
    return max(1,count_article_units(s))


def dynamic_widths(headers:list[str], rows:list[list[Any]])->list[float]:
    n=len(headers)
    if n==0:return []
    weights=[]
    for i,h in enumerate(headers):
        lens=[_effective_len(r[i]) for r in rows if i<len(r)]
        med=statistics.median(lens) if lens else 1
        weights.append(_effective_len(h)*1.4+med)
    total=sum(weights) or 1
    raw=[w/total*100 for w in weights]
    lo=12.0; hi=72.0 if n==2 else 45.0
    vals=[min(hi,max(lo,x)) for x in raw]
    # Iteratively normalize while respecting clamps.
    for _ in range(8):
        diff=100-sum(vals)
        if abs(diff)<0.05: break
        candidates=[i for i,v in enumerate(vals) if (diff>0 and v<hi-0.01) or (diff<0 and v>lo+0.01)]
        if not candidates: break
        share=diff/len(candidates)
        for i in candidates: vals[i]=min(hi,max(lo,vals[i]+share))
    scale=100/sum(vals)
    vals=[round(v*scale,2) for v in vals]
    vals[-1]=round(100-sum(vals[:-1]),2)
    return vals


def choose_flow_layout(nodes:list[dict], preferred:str|None=None)->str:
    if preferred in ('horizontal','vertical','u_left','u_right'): return preferred
    n=len(nodes)
    avg=sum(_effective_len(x.get('label','')) for x in nodes)/max(1,n)
    long=any(_effective_len(x.get('description',''))>36 for x in nodes)
    if n<=4 and avg<=12 and not long:return 'horizontal'
    if 5<=n<=8 and avg<=18 and not long:return 'u_left' if n%2 else 'u_right'
    return 'vertical'


def render_table(headers,rows,body_px):
    widths=dynamic_widths(headers,rows)
    th=''.join(f'<th width="{widths[i]:.2f}%" style="width:{widths[i]:.2f}%;padding:7px 6px;border:1px solid #d1d5db;text-align:left;vertical-align:top;font-size:{body_px}px;font-weight:600;word-break:break-word;overflow-wrap:anywhere;">{html.escape(str(h))}</th>' for i,h in enumerate(headers))
    trs=[]
    for r in rows:
        tds=''.join(f'<td width="{widths[i]:.2f}%" style="width:{widths[i]:.2f}%;padding:7px 6px;border:1px solid #e5e7eb;vertical-align:top;font-size:{body_px}px;line-height:1.6;word-break:break-word;overflow-wrap:anywhere;">{html.escape(str(r[i] if i<len(r) else ""))}</td>' for i in range(len(headers)))
        trs.append('<tr>'+tds+'</tr>')
    return '<table style="width:100%;border-collapse:collapse;table-layout:fixed;margin:12px 0;">'+'<thead><tr>'+th+'</tr></thead><tbody>'+''.join(trs)+'</tbody></table>', widths


def render_flow(nodes,layout,body_px):
    def card(n):
        label=html.escape(str(n.get('label',''))); desc=html.escape(str(n.get('description','')))
        return f'<section style="padding:9px 10px;border:1px solid #dbe3ee;border-radius:8px;background:#ffffff;"><strong style="font-size:15px;color:#1D4ED8;">{label}</strong>'+ (f'<p style="margin:5px 0 0 0;font-size:{body_px}px;line-height:1.6;text-indent:0;">{desc}</p>' if desc else '') + '</section>'
    if layout=='horizontal':
        cells=[]
        for i,n in enumerate(nodes):
            cells.append(f'<td style="width:{100/max(1,len(nodes)):.2f}%;vertical-align:top;padding:3px;">{card(n)}</td>')
            if i<len(nodes)-1: cells.append('<td style="width:18px;text-align:center;vertical-align:middle;font-size:16px;">→</td>')
        return '<table role="presentation" style="width:100%;table-layout:fixed;border-collapse:collapse;margin:12px 0;"><tr>'+''.join(cells)+'</tr></table>'
    if layout in ('u_left','u_right'):
        rows=[]
        right_first=layout=='u_left'
        for i,n in enumerate(nodes):
            right=(i%2==0)==right_first
            left=card(n) if not right else '&nbsp;'; rgt=card(n) if right else '&nbsp;'
            arrow='↙' if right else '↘'
            rows.append(f'<tr><td style="width:44%;vertical-align:top;">{left}</td><td style="width:12%;text-align:center;vertical-align:middle;font-size:18px;color:#64748b;">{arrow if i<len(nodes)-1 else "•"}</td><td style="width:44%;vertical-align:top;">{rgt}</td></tr>')
        return '<table role="presentation" style="width:100%;border-collapse:separate;border-spacing:0 7px;margin:12px 0;">'+''.join(rows)+'</table>'
    rows=[]
    for i,n in enumerate(nodes):
        arrow='<div style="text-align:center;color:#64748b;font-size:16px;line-height:1;">↓</div>' if i<len(nodes)-1 else ''
        rows.append('<tr><td style="width:100%;vertical-align:top;">'+card(n)+arrow+'</td></tr>')
    return '<table role="presentation" style="width:100%;border-collapse:collapse;margin:12px 0;">'+''.join(rows)+'</table>'


def render_wechat(payload:dict)->tuple[str,dict]:
    # Required semantic structure: summary -> conclusions -> navigation -> body.
    texts=[payload.get('core_summary','')]+[str(x) for x in payload.get('key_conclusions',[])]+[str(x) for x in payload.get('section_navigation',[])]
    for sec in payload.get('sections',[]):
        texts.append(str(sec.get('title','')))
        for block in sec.get('blocks',[]):
            typ=block.get('type','paragraph')
            if typ=='paragraph': texts.append(str(block.get('text','')))
            elif typ=='table':
                texts.extend(str(x) for x in block.get('headers',[]))
                for row in block.get('rows',[]): texts.extend(str(x) for x in row)
            elif typ in ('flow','timeline'):
                for node in block.get('nodes',[]): texts.extend([str(node.get('label','')),str(node.get('description',''))])
            elif typ=='image': texts.extend([str(block.get('alt','')),str(block.get('caption',''))])
    raw_text=' '.join(texts)
    units=count_article_units(raw_text)
    body_px=14 if units>5000 else 15
    key_px=15
    parts=[]
    parts.append(f'<section data-block="core-summary" style="margin:0 0 14px 0;padding:12px 14px;border-left:4px solid #1D4ED8;background:#f8fafc;font-size:{key_px}px;line-height:1.75;"><strong style="font-size:15px;color:#1D4ED8;">'+html.escape(payload.get('labels',{}).get('core_summary','Core Summary'))+'</strong><p style="margin:8px 0 0 0;font-size:15px;line-height:1.75;text-indent:2em;">'+html.escape(payload.get('core_summary',''))+'</p></section>')
    concl=''.join(f'<li style="margin:4px 0;font-size:15px;line-height:1.7;"><strong style="color:#C2410C;">{html.escape(str(x))}</strong></li>' for x in payload.get('key_conclusions',[]))
    parts.append('<section data-block="key-conclusions" style="margin:0 0 14px 0;padding:12px 14px;background:#fffaf5;border:1px solid #fed7aa;"><strong style="font-size:15px;color:#C2410C;">'+html.escape(payload.get('labels',{}).get('key_conclusions','Key Conclusions'))+'</strong><ol style="margin:8px 0 0 1.3em;padding:0;">'+concl+'</ol></section>')
    nav=''.join(f'<li style="margin:3px 0;font-size:15px;line-height:1.65;">{html.escape(str(x))}</li>' for x in payload.get('section_navigation',[]))
    parts.append('<section data-block="section-navigation" style="margin:0 0 16px 0;padding:11px 14px;background:#f8fafc;border:1px solid #e2e8f0;"><strong style="font-size:15px;color:#047857;">'+html.escape(payload.get('labels',{}).get('section_navigation','Section Navigation'))+'</strong><ol style="margin:8px 0 0 1.3em;padding:0;">'+nav+'</ol></section>')
    table_reports=[]; flow_reports=[]
    for sec in payload.get('sections',[]):
        parts.append('<section style="margin:18px 0 0 0;"><h2 style="margin:0 0 10px 0;font-size:15px;line-height:1.5;font-weight:700;color:#1D4ED8;">'+html.escape(sec.get('title',''))+'</h2>')
        for b in sec.get('blocks',[{'type':'paragraph','text':sec.get('text','')}]):
            typ=b.get('type','paragraph')
            if typ=='paragraph':
                txt=html.escape(str(b.get('text','')))
                # Semantic emphasis markers.
                for kind,color in SEMANTIC_COLORS.items():
                    pat=re.compile(r'\x7b\x7b'+kind+r'\|([^\x7b\x7d]+)\x7d\x7d')
                    txt=pat.sub(lambda m:f'<strong style="color:{color};font-weight:600;">{m.group(1)}</strong>',txt)
                parts.append(f'<p style="margin:0 0 0.9em 0;font-size:{body_px}px;line-height:1.85;text-indent:2em;">{txt}</p>')
            elif typ=='table':
                h,widths=render_table(b.get('headers',[]),b.get('rows',[]),body_px); parts.append(h); table_reports.append({'columns':len(widths),'widths':widths})
            elif typ in ('flow','timeline'):
                layout=choose_flow_layout(b.get('nodes',[]),b.get('layout')); parts.append(render_flow(b.get('nodes',[]),layout,body_px)); flow_reports.append({'layout':layout,'node_count':len(b.get('nodes',[]))})
            elif typ=='image':
                src=html.escape(str(b.get('src',''))); alt=html.escape(str(b.get('alt','')))
                parts.append(f'<img src="{src}" alt="{alt}" style="display:block;width:100%;height:auto;margin:12px 0;" />')
                cap=str(b.get('caption','')).strip()
                if cap: parts.append('<p style="margin:4px 0 10px 0;font-size:12px;line-height:1.5;text-align:center;color:#64748b;text-indent:0;">'+html.escape(cap)+'</p>')
        parts.append('</section>')
    out=''.join(parts)
    html_chars=len(out)
    html_bytes=len(out.encode('utf-8'))
    checks={
      'no_script': '<script' not in out.lower(),
      'inline_style_only': '<style' not in out.lower(),
      'paragraph_indent': 'text-indent:2em' in out,
      'font_size_rule': body_px in (14,15),
      'content_char_limit': html_chars < 20000,
      'content_byte_limit': html_bytes < 1024*1024,
      'table_width_rule': all(abs(sum(x['widths'])-100)<0.2 for x in table_reports),
      'metadata_firewall': not any(x in out for x in ['Gateway','article_decision_log','process_metadata_scan','user preference','writing requirement']),
      'front_order': out.find('data-block="core-summary"') < out.find('data-block="key-conclusions"') < out.find('data-block="section-navigation"')
    }
    warnings=[]
    if not checks['content_char_limit']: warnings.append('WeChat draft content exceeds the conservative 20,000-character API limit')
    if not checks['content_byte_limit']: warnings.append('WeChat draft content exceeds the 1 MiB API payload limit')
    report={'article_units':units,'body_font_px':body_px,'key_block_font_px':15,'caption_font_px':12,'paragraph_indent_em':2.0,'html_chars':html_chars,'html_bytes':html_bytes,'table_reports':table_reports,'flow_reports':flow_reports,'checks':checks,'warnings':warnings}
    return out,report

class WechatHtmlRenderer(BaseTool):
    name='wechat_html_renderer'; version='1.0.0'; capability='wechat_html_render'; provider='article-lab'
    dependencies=[]; side_effects=['write rendered HTML and report']
    def execute(self,inputs:dict[str,Any])->ToolResult:
        project_dir=Path(inputs['project_dir']).expanduser().resolve(); outdir=project_dir/'renders'; outdir.mkdir(parents=True,exist_ok=True)
        content,report=render_wechat(inputs['article'])
        p=outdir/(inputs.get('output_name') or 'article-wechat.html'); r=outdir/(p.stem+'.render-report.json')
        p.write_text(content,encoding='utf-8'); r.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        ok=all(report['checks'].values())
        return ToolResult(success=ok,data={'content_path':str(p),'report_path':str(r),'report':report},artifacts=[str(p),str(r)],error=None if ok else 'render checks failed',cost_usd=0.0)
