"""Estatísticas coletivas para a abertura da cerimônia."""
import pandas as pd

MONTHS = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro']
WEEKDAYS = ['segunda-feira','terça-feira','quarta-feira','quinta-feira','sexta-feira','sábado','domingo']

# Referências ilustrativas, ajustáveis.
RIO_SP_KM = 430
GASOLINA_KCAL_L = 7800
CARRO_KM_L = 15

def br(n, decimals=0):
    return f'{n:,.{decimals}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

def retrospective(r):
    c, a, m = r['checkins'], r['activities'], r['metadata']
    n = len(c); days = (m['end'] - m['start']).days + 1
    slides = []
    def add(title, value, curiosity, note=''):
        slides.append(dict(title=title, value=value, curiosity=curiosity, note=note))
    add('🐀 A invasão dos ratos', f'{br(n)} check-ins', f'Uma média de {br(n/days,1)} check-ins por dia de competição. O grupo não teve sossego!', f'{days} dias corridos no período de apuração.')
    if n:
        months = pd.to_datetime(c.day).dt.to_period('M').value_counts()
        top = months[months == months.max()]
        labels = ' / '.join(f'{MONTHS[p.month-1]} de {p.year}' for p in sorted(top.index))
        add('📅 O mês em que ninguém segurou os ratos', labels, f'{br(top.iloc[0])} check-ins: {br(100*top.iloc[0]/n,1)}% de todos os registros!', 'Mês com mais check-ins; meses parciais entram na comparação.')
    for col,title,unit,div,compare in [
        ('duration_millis','⏱️ Quanto tempo na academia?','horas',3600000,lambda v: f'Daria para passar {br(v/24,1)} dias inteiros treinando, sem dormir!'),
        ('calories','🔥 A fornalha dos ratos','kcal',1,lambda v: f'Com essa energia, um carro econômico rodaria aproximadamente {br(v/GASOLINA_KCAL_L*CARRO_KM_L)} km — o equivalente a {br(v/GASOLINA_KCAL_L,1)} litros de gasolina.')]:
        s = pd.to_numeric(c[col], errors='coerce'); valid = s[s>0]; v = valid.sum()/div
        if len(valid): add(title,f'{br(v,1 if div>1 else 0)} {unit}',compare(v),f'{len(valid)} de {n} check-ins com valor positivo registrado. Comparação ilustrativa.' + (f' Hipóteses: gasolina de {br(GASOLINA_KCAL_L)} kcal/L e consumo de {CARRO_KM_L} km/L.' if col == 'calories' else ''))
        else: add(title,'Sem dados suficientes','Nem todo rato registra tudo!')
    km = pd.to_numeric(a.distance_km, errors='coerce').sum(min_count=1)
    if pd.notna(km):
        add('🌍 Até onde os ratos chegaram?',f'{br(km,1)} km',f'Daria para fazer {br(km/RIO_SP_KM,2)} viagens de ida do Rio a São Paulo pela Dutra!',f'{m["distance_checkins"]} de {n} check-ins com distância. Referência rodoviária aproximada: {RIO_SP_KM} km por trecho.')
    else: add('🌍 Até onde os ratos chegaram?','Sem dados suficientes','A distância ficou no mistério!')
    if n:
        daily=c.groupby('day').size(); peak=daily[daily==daily.max()]
        add('🚀 O dia mais insano',f'{br(peak.iloc[0])} check-ins',f'Recorde atingido em: {", ".join(d.strftime("%d/%m/%Y") for d in sorted(peak.index))}. Isso representa {br(peak.iloc[0]/(n/days),1)} vezes a média diária!', 'Todos os dias empatados no recorde são exibidos.')
        weekday=pd.to_datetime(c.day).dt.dayofweek.value_counts(); best=weekday[weekday==weekday.max()]
        add('🗓️ Dia favorito dos ratos',' / '.join(WEEKDAYS[i] for i in sorted(best.index)),f'{br(best.iloc[0])} check-ins nesse dia da semana. Descanso? Só no papel!', 'Contagem total por dia da semana.')
        early=int(c.early.sum()); late=int(c.late.sum())
        add('🌅 Madrugadores vs. noturnos',f'{br(early)} × {br(late)}',f'{br(100*(early+late)/n,1)}% dos check-ins começaram antes das 7h ou depois das 19h. O despertador e a lua que lutem!', 'Horário local de início; usa o horário do check-in quando o início não está disponível.')
        types=a.activity.dropna(); types=types[~types.isin(['other',''])]; counts=types.value_counts()
        if len(counts):
            top=counts[counts==counts.max()]; translations={'strength_training':'Musculação','crossfit':'CrossFit','running':'Corrida','cycling':'Ciclismo','spinning':'Spinning','yoga':'Yoga','swimming':'Natação','hiking':'Trilha'}
            add('🎯 O esporte oficial da rataria',' / '.join(translations.get(x,x.replace('_',' ').capitalize()) for x in top.index),f'{br(top.iloc[0])} registros da modalidade mais popular, entre {types.nunique()} modalidades diferentes!', 'Somente atividades identificadas no JSON; exclui other.')
        active=c.day.nunique(); add('🤝 Nenhum rato fica para trás',f'{br(active)} dias com treino',f'Em {br(100*active/days,1)}% dos dias da competição, pelo menos um rato apareceu para representar o grupo.', 'Dias distintos com pelo menos um check-in.')
    all_days = pd.date_range(m['start'], m['end'], freq='D')
    inactive = all_days.difference(pd.DatetimeIndex(pd.to_datetime(c.day)).normalize())
    if len(inactive):
        dates = ', '.join(d.strftime('%d/%m/%Y') for d in inactive)
        fact = f'Até os ratos precisam descansar! Não houve check-ins em: {dates}.'
    else:
        fact = 'Nem um único dia de folga coletiva! Sempre teve um rato representando o grupo.'
    add('😴 O feriado da rataria', f'{br(len(inactive))} dias sem check-in', fact,
        'Dias corridos sem registros dentro do período de apuração, inclusive as extremidades. Não comprova ausência de exercício.')
    return slides
