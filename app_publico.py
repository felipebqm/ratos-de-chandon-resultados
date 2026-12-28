"""Ratos de Chandon Awards — edição pública, sem banco de dados."""
from pathlib import Path
from datetime import date
import json
import streamlit as st
from ceremony_visual import CSS, render_stat

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='Ratos de Chandon Awards 2026', page_icon='🏆', layout='wide')
st.markdown(CSS, unsafe_allow_html=True)
st.markdown('<div class="award-brand">🐀 RATOS DE CHANDON AWARDS 2026</div>', unsafe_allow_html=True)
if not (ROOT/'resultados.json').exists():
    st.error('Arquivo resultados.json não encontrado. Gere o ZIP pelo painel de apuração.')
    st.stop()
data = json.loads((ROOT/'resultados.json').read_text(encoding='utf-8'))
def fmt(v):
    return f'{v:,.0f}'.replace(',', '.') if v == int(v) else f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
def show(row, medal='🏅'):
    if row.get('image'):
        st.image(str(ROOT/row['image']), width='stretch')
    st.subheader(f"{medal} {row['name']}")
    st.metric('Resultado', f"{fmt(row['value'])} {row['unit']}")
    if row.get('caption'):
        st.text(row['caption'])
    if 'percent' in row:
        st.caption(f"{fmt(row['percent'])}% dos eleitores")
def d(x):
    return date.fromisoformat(x).strftime('%d/%m/%Y')
st.caption(f"Resultados • {d(data['start'])} a {d(data['end'])}")
a,b = st.columns(2)
a.metric('Participantes', data['participants'])
b.metric('Check-ins', fmt(data['checkins']))
tabs = st.tabs(['🏆 Premiação', '📊 Rankings', '📸 Retrospectiva'])
cats = data['categories']
with tabs[0]:
    st.header('Pódio geral')
    for pos, col in zip((1,2,3), st.columns(3)):
        with col:
            st.caption(f'{pos}º lugar')
            winners = [r for r in cats.get('Vencedor do ano',[]) if r['rank']==pos and r['awarded']]
            if not winners: st.caption('Sem premiado nesta posição')
            for row in winners: show(row, ('🥇','🥈','🥉')[pos-1])
    st.divider()
    st.header('Demais categorias')
    others = [(k,v) for k,v in cats.items() if k!='Vencedor do ano']
    for i in range(0,len(others),2):
        for col,(k,rows) in zip(st.columns(2),others[i:i+2]):
            with col, st.container(border=True):
                st.markdown(f'**{k}**')
                winners = [r for r in rows if r['awarded']]
                if not winners: st.caption('Sem vencedor elegível')
                for row in winners: show(row)
with tabs[1]:
    options = [k for k,rows in cats.items() if not any('percent' in r for r in rows) and not k.startswith(('Prêmio National','Prêmio Casal','Prêmio Machado','Prêmio Vergonha'))]
    if options:
        k = st.selectbox('Categoria',options)
        rows = cats[k]
        st.dataframe([{'Posição':r['rank'],'Participante':r['name'],'Resultado':fmt(r['value']),'Unidade':r['unit'],'Premiado': 'Sim' if r['awarded'] else ''} for r in rows], hide_index=True, width='stretch')
    st.caption('Nas categorias de fotos, apenas os vencedores são divulgados.')
with tabs[2]:
    for i,s in enumerate(data['stats']):
        st.markdown(render_stat(s,i,len(data['stats']),True),unsafe_allow_html=True)
