"""Visual da cerimônia: HTML/CSS e SVG locais, sem dependências externas."""
from html import escape
import re
from datetime import datetime

CSS = '''<style>
.award-brand{text-align:center;color:#dbbb73;font-size:clamp(18px,2.5vw,34px);font-weight:800;letter-spacing:.10em;margin:12px 0 8px}
.award-panel{background:radial-gradient(ellipse at 50% 0%,#343039 0%,#191b22 65%);color:#f5efe2;border:1px solid #77623d;border-radius:24px;padding:clamp(20px,4vw,55px);text-align:center;min-height:360px;box-shadow:0 12px 35px #0002;margin:12px 0 22px;overflow-wrap:anywhere}
.award-kicker{color:#d8b769;font-size:14px;letter-spacing:.2em;text-transform:uppercase}
.award-heading{color:#f1d695;font-size:clamp(24px,3vw,42px);font-weight:700;margin:16px 0}
.award-value{color:#f1d695;font-size:clamp(36px,6vw,90px);font-weight:800;line-height:1.15;margin:14px 0}
.award-fact{font-size:clamp(18px,2.3vw,30px);line-height:1.45;max-width:1000px;margin:20px auto}
.award-note{color:#c4bdb0;font-size:13px;margin:24px auto 0;max-width:850px}
.award-art{max-width:420px;margin:12px auto}.award-art svg{width:100%;height:auto;display:block}
.award-dates{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;margin:20px auto;max-width:950px}
.award-date{width:100px;border:1px solid #8c7447;border-radius:12px;overflow:hidden;background:#252832}.award-month{background:#b18b45;color:white;padding:6px;font-weight:700}.award-day{font-size:36px;font-weight:800;padding:8px}.award-weekday{font-size:12px;color:#ddd1bb;padding-bottom:9px}
.award-question{border:2px dashed #d8b769;border-radius:50%;width:104px;height:104px;line-height:100px;font-size:70px;margin:35px auto;color:#d8b769}
.award-emoji{font-size:72px;margin:16px auto}.award-photo{width:145px;height:145px;border-radius:50%;object-fit:cover;border:3px solid #d8b769;margin:8px}
</style>'''
QUESTIONS = ['Quantos check-ins fizemos juntos?','Em qual mês a rataria estava mais motivada?','Quanto tempo passamos treinando?','Quanta energia gastamos treinando?','Até onde conseguimos chegar juntos?','Qual foi nosso recorde diário?','Qual foi nosso dia favorito para treinar?','Quem domina: os madrugadores ou os noturnos?','Qual foi a modalidade favorita?','Em quantos dias pelo menos um rato treinou?','Quantos dias ficaram sem nenhum check-in?']
MONTHS='JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ'.split()
WEEKDAYS=['Segunda','Terça','Quarta','Quinta','Sexta','Sábado','Domingo']

def svg(body, height=110):
    return f'<div class="award-art"><svg viewBox="0 0 320 {height}" xmlns="http://www.w3.org/2000/svg">{body}</svg></div>'

def artwork(slide):
    title=slide['title']; fact=slide['curiosity']
    if 'fornalha' in title:
        return svg('<path d="M15 90 H305" stroke="#8c826d" stroke-width="2"/><path d="M90 72 L104 42 Q110 33 125 33 H174 Q187 33 195 45 L209 68 L231 73 Q239 77 239 90 H83 V80Z" fill="#d8b769"/><path d="M113 42 H140 V67 H101Z M148 42 H173 Q181 42 190 55 L199 67 H148Z" fill="#dce7eb"/><circle cx="113" cy="90" r="13" fill="#11151c" stroke="#999" stroke-width="3"/><circle cx="211" cy="90" r="13" fill="#11151c" stroke="#999" stroke-width="3"/><path d="M19 50 H68 M35 64 H77 M12 78 H61" stroke="#d8b769" stroke-width="3" stroke-linecap="round"/>')
    if 'chegaram' in title:
        return svg('<path d="M45 45 Q160 -15 275 45" fill="none" stroke="#65c5a6" stroke-width="3" stroke-dasharray="7 5"/><path d="M45 45 Q160 105 275 45" fill="none" stroke="#65c5a6" stroke-width="2" stroke-dasharray="7 5"/><circle cx="45" cy="45" r="7" fill="#65c5a6"/><circle cx="275" cy="45" r="7" fill="#65c5a6"/><g fill="#f5efe2" font-size="12" text-anchor="middle"><text x="45" y="91">Rio de Janeiro</text><text x="275" y="91">São Paulo</text><text x="160" y="47" font-size="19" font-weight="bold">430 km</text></g>')
    if 'insano' in title or 'feriado' in title:
        dates=re.findall(r'\b\d{2}/\d{2}/\d{4}\b',fact)
        if dates:
            cards=[]
            for text in dates:
                d=datetime.strptime(text,'%d/%m/%Y')
                cards.append(f'<div class="award-date"><div class="award-month">{MONTHS[d.month-1]} {d.year}</div><div class="award-day">{d.day:02}</div><div class="award-weekday">{WEEKDAYS[d.weekday()]}</div></div>')
            return '<div class="award-dates">'+''.join(cards)+'</div>'
    if 'Madrugadores' in title:
        nums=re.findall(r'[\d.]+',slide['value']); vals=[int(x.replace('.','')) for x in nums[:2]]
        if len(vals)==2 and sum(vals):
            w=280*vals[0]/sum(vals)
            return svg(f'<g fill="#f5efe2" font-size="15" text-anchor="middle"><text x="80" y="24">☀ Manhã</text><text x="240" y="24">☾ Noite</text></g><rect x="20" y="42" width="{w}" height="22" rx="5" fill="#d8a24e"/><rect x="{20+w}" y="42" width="{280-w}" height="22" rx="5" fill="#898bc9"/>',85)
    return f'<div class="award-emoji">{escape(title.split()[0])}</div>'

def render_stat(slide, index, total, revealed):
    heading=escape(slide['title']); question=QUESTIONS[index] if total==11 and index<len(QUESTIONS) else 'Qual será o resultado?'
    body=(f'<div class="award-value">{escape(slide["value"])}</div>'+artwork(slide)+f'<div class="award-fact">{escape(slide["curiosity"])}</div><div class="award-note">{escape(slide["note"])}</div>') if revealed else f'<div class="award-question">?</div><div class="award-fact">{escape(question)}</div>'
    return f'<div class="award-panel"><div class="award-kicker">Retrospectiva · {index+1} de {total}</div><div class="award-heading">{heading}</div>{body}</div>'

def render_prize(title, winners, medal, revealed, index, total):
    body='<div class="award-question">?</div><div class="award-fact">E o prêmio vai para...</div>'
    if revealed:
        body=''.join(f'<div class="award-emoji">{medal}</div><div class="award-heading">{escape(str(w["name"]))}</div><div class="award-value">{escape(str(w["value"]))} {escape(str(w["unit"]))}</div>' for w in winners) or '<div class="award-fact">Sem premiado elegível nesta posição.</div>'
    return f'<div class="award-panel"><div class="award-kicker">Prêmio · {index} de {total}</div><div class="award-heading">{escape(title)}</div>{body}</div>'
