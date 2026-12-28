from pathlib import Path
from datetime import date
import tempfile
import io
import zipfile
import hashlib
import pandas as pd
import plotly.express as px
import streamlit as st
from rankings import apurate, export, CUTOFF
from retrospectiva import retrospective
from ceremony_visual import CSS, render_stat, render_prize
from photo_awards import CATEGORIES, fetch_votes, photo_results

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='Ratos de Chandon Awards', page_icon='🏆', layout='wide')
ICONS = {'Vencedor do ano':'🏆','Ganhadores por casal':'💑','Vencedor de mais meses':'📅','Vencedor de mais semanas':'🗓️','Comeback of the Year':'🔥','Rei da corrida':'🏃','Rato quilométrico':'🌍','Rato polivalente':'🎯','Rato noturno':'🌙','Rato madrugador':'🌅','Maior sequência':'⚡','Rato viajante (experimental)':'🌎'}

ICONS.update(dict(zip(CATEGORIES.values(), ['📸','💑','✍️','😂'])))

def label(k): return ICONS.get(k,'🏅')+' '+k

def fmt(v): return f'{v:,.2f}'.replace(',','X').replace('.',',').replace('X','.') if v % 1 else str(int(v))

@st.cache_data(show_spinner=False)
def calculate(raw, couples, as_of):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp); (p/'data.json').write_bytes(raw); (p/'casais.txt').write_bytes(couples)
        return apurate(p/'data.json', as_of=as_of, couples_path=p/'casais.txt')

with st.sidebar:
    st.header('Ratos de Chandon')
    mode=st.radio('Modo', ['Apuração','Cerimônia'])
    with st.expander('Fonte de dados', expanded=mode=='Apuração'):
        upload=st.file_uploader('JSON do GymRats',type=['json'])
        pair_upload=st.file_uploader('Cadastro de casais',type=['txt'])
        explicit=st.checkbox('Informar data até a qual os dados estão completos')
        as_of=st.date_input('Data de referência',value=min(date.today(),CUTOFF),max_value=CUTOFF) if explicit else None
        st.caption('Sem data explícita, usa o último dia com check-in. Limite: 26/12/2026.')
        if st.button('Recarregar arquivos'): st.cache_data.clear()
    with st.expander('Votação popular'):
        photo_folder=st.text_input('Pasta Premiacoes',str(ROOT/'Premiacoes'))
        index_path=st.text_input('Arquivo index.csv',str(ROOT/'index.csv'))
        if st.button('Atualizar votos do Supabase'):
            try:
                cfg=st.secrets['supabase']
                rows=fetch_votes(cfg['url'],cfg['key'])
                st.session_state['photo_snapshot']=photo_results(rows,photo_folder,index_path)
                st.success('Votos atualizados.')
            except Exception as e:
                st.session_state.pop('photo_snapshot',None)
                st.error('Não foi possível apurar os votos. Confira secrets, permissão de leitura e index.csv.')
                st.caption(f'{type(e).__name__}: {e}' if isinstance(e,(ValueError,FileNotFoundError)) else type(e).__name__)
        snapshot=st.session_state.get('photo_snapshot')
        st.caption(f'{snapshot[1]} eleitores no snapshot' if snapshot else 'Votos ainda não carregados.')
    travel=st.checkbox('Incluir Rato viajante na cerimônia',value=False)
    if mode=='Apuração': st.caption('Painel privado • não publicar os dados pessoais.')

p=ROOT/'challenge-data.json'; q=ROOT/'casais.txt'
raw=upload.getvalue() if upload else p.read_bytes() if p.exists() else None
couples=pair_upload.getvalue() if pair_upload else q.read_bytes() if q.exists() else b''
if raw is None:
    st.title('🏆 Ratos de Chandon Awards 2026'); st.info('Carregue o JSON na barra lateral ou coloque challenge-data.json ao lado do app.py.'); st.stop()
try: r=calculate(raw,couples,as_of)
except Exception as e: st.error(f'Não foi possível apurar: {e}'); st.stop()
m=r['metadata']; ranks=dict(r['rankings']); members=r['members']; names=members.set_index('account_id').name

if snapshot: ranks.update(snapshot[0])

def named(df):
    d=df.copy()
    if 'account_id' in d: d.insert(0,'participante',d.account_id.map(names))
    return d.drop(columns=['account_id'],errors='ignore')

def show_table(df):
    cols=['rank','name','value','unit','awarded','modalidades','member_1','days_1','member_2','days_2']
    st.dataframe(df[[c for c in cols if c in df]].rename(columns={'rank':'Posição','name':'Participante','value':'Resultado','unit':'Unidade','awarded':'Premiado','modalidades':'Modalidades','member_1':'Integrante 1','member_2':'Integrante 2','days_1':'Dias 1','days_2':'Dias 2'}),hide_index=True,width="stretch")

def person_card(row, medal='🏅'):
    if 'photo_id' in row:
        if row.get('image'): st.image(row['image'],width="stretch")
        st.subheader(f"{medal} {row['name']}")
        st.metric('Votos',int(row['value']))
        st.caption(row.get('caption',''))
        st.caption(f"Foto {row['photo_id']} · {row['percent']:.1f}% dos eleitores")
        return
    pics=[]
    if pd.notna(row.get('profile_picture_url')) and row.get('profile_picture_url'): pics=[row['profile_picture_url']]
    elif 'member_1_id' in row:
        pics=members[members.account_id.isin([row['member_1_id'],row['member_2_id']])].profile_picture_url.dropna().tolist()
    if pics:
        cs=st.columns(len(pics))
        for c,pic in zip(cs,pics): c.image(pic,width=100)
    st.subheader(f"{medal} {row['name']}")
    st.metric('Resultado',f"{fmt(row['value'])} {row['unit']}")
    if 'modalidades' in row and isinstance(row['modalidades'],str): st.caption(row['modalidades'])
    if 'days_1' in row: st.caption(f"{row['member_1']}: {row['days_1']} dias · {row['member_2']}: {row['days_2']} dias")

if mode=='Cerimônia':
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="award-brand">🏆 RATOS DE CHANDON AWARDS 2026</div>', unsafe_allow_html=True)
    stages=[(k,1) for k in ranks if k!='Vencedor do ano' and (travel or 'experimental' not in k)] + [('Vencedor do ano',3),('Vencedor do ano',2),('Vencedor do ano',1)]
    stats=retrospective(r)
    stages=[('__intro__',j) for j in range(len(stats))]+stages
    signature=hashlib.sha256(raw+couples+str(as_of).encode()+str(travel).encode()+str(stages).encode()+str(snapshot).encode()).hexdigest()
    if st.session_state.get('ceremony_signature')!=signature:
        st.session_state.update(ceremony_signature=signature,stage=0,revealed=False)
    i=st.session_state.stage; k,position=stages[i]; medals={1:'🥇',2:'🥈',3:'🥉'}
    intro=k=='__intro__'
    st.progress((i+1)/len(stages),text=(f'Retrospectiva {i+1} de {len(stats)}' if intro else f'Prêmio {i-len(stats)+1} de {len(stages)-len(stats)}'))
    revealed=st.session_state.revealed
    if intro:
        st.markdown(render_stat(stats[position], position, len(stats), revealed), unsafe_allow_html=True)
    else:
        title=label(k)+(f' — {position}º lugar' if k=='Vencedor do ano' else '')
        df=ranks[k]; winners=df[(df['rank']==position)&(df.value>0)].copy()
        winners['value']=winners['value'].map(fmt)
        st.markdown(render_prize(title,winners.to_dict('records'),medals[position],revealed,i-len(stats)+1,len(stages)-len(stats)),unsafe_allow_html=True)
        if revealed and not winners.empty:
            for _,row in winners.iterrows():
                if k in CATEGORIES.values():
                    if row.get('image'): st.image(row['image'],width="stretch")
                    st.markdown(row.get('caption',''))
                    st.caption(f"{row['percent']:.1f}% dos eleitores")
                    continue
                pics=[]
                if pd.notna(row.get('profile_picture_url')) and row.get('profile_picture_url'): pics=[row['profile_picture_url']]
                elif 'member_1_id' in row: pics=members[members.account_id.isin([row['member_1_id'],row['member_2_id']])].profile_picture_url.dropna().tolist()
                if pics:
                    cols=st.columns([1]+[1]*len(pics)+[1])
                    for col,pic in zip(cols[1:],pics): col.image(pic,width=145)
                if isinstance(row.get('modalidades'),str): st.caption(row['modalidades'])
    def navigate(step):
        st.session_state.update(stage=st.session_state.stage+step,revealed=False)
    def reveal(): st.session_state.revealed=True
    if revealed and st.session_state.get("celebrated_stage") != (signature,i):
        st.session_state.celebrated_stage=(signature,i)
        if not intro: st.balloons()
    def reset(): st.session_state.update(stage=0,revealed=False)
    a,b,c,d=st.columns([1,2,1,1])
    a.button('← Anterior',disabled=i==0,on_click=navigate,args=(-1,),width="stretch")
    b.button('Revelar',type='primary',disabled=revealed,on_click=reveal,width="stretch")
    c.button('Próximo →',disabled=i==len(stages)-1,on_click=navigate,args=(1,),width="stretch")
    d.button('Reiniciar',on_click=reset,width="stretch")
    st.stop()

st.title('🏆 Ratos de Chandon Awards 2026')
st.caption(f"Apuração: {m['start']:%d/%m/%Y} a {m['end']:%d/%m/%Y} • resultados provisórios")
cols=st.columns(4)
for col,(title,value) in zip(cols,[('Participantes',len(members)),('Check-ins',m['checkins']),('Dias ativos',m['active_days']),('Casais cadastrados',m['couples_registered'])]): col.metric(title,value)
tabs=st.tabs(['🏆 Awards','📊 Rankings','📅 Histórico','🔎 Check-ins','🛡️ Auditoria'])
with tabs[0]:
    st.subheader('Pódio geral')
    podium=ranks['Vencedor do ano']; cols=st.columns(3)
    for pos,col in enumerate(cols,1):
        with col:
            for _,row in podium[(podium['rank']==pos)&podium.awarded].iterrows(): person_card(row,{1:'🥇',2:'🥈',3:'🥉'}[pos])
            if podium[(podium['rank']==pos)&podium.awarded].empty: st.caption(f'{pos}º lugar: sem premiado')
    st.divider(); st.subheader('Demais categorias')
    keys=[k for k in ranks if k!='Vencedor do ano']
    for idx in range(0,len(keys),3):
        for col,k in zip(st.columns(3),keys[idx:idx+3]):
            with col:
                with st.container(border=True):
                    st.markdown('**'+label(k)+'**'); w=ranks[k][ranks[k].winner.astype(bool)]
                    if w.empty: st.caption('Sem vencedor elegível')
                    for _,row in w.iterrows(): person_card(row)
with tabs[1]:
    k=st.selectbox('Categoria',list(ranks),format_func=label); df=ranks[k]
    if not df.empty:
        plot_df=df.copy()
        if k in CATEGORIES.values(): plot_df['name']=plot_df['photo_id']+' — '+plot_df['name']
        fig=px.bar(plot_df.sort_values('value'),x='value',y='name',orientation='h',labels={'value':df.unit.iloc[0],'name':'Participante'},color=plot_df.awarded.map({True:'Premiado',False:'Não premiado'})); st.plotly_chart(fig,width="stretch")
    show_table(df)
    if k in CATEGORIES.values():
        st.dataframe(df[['photo_id','name','caption','value','percent']],hide_index=True)
        st.download_button('Exportar votos agregados',df.drop(columns=['image']).to_csv(index=False).encode('utf-8-sig'),'ranking_fotos.csv')
with tabs[2]:
    selected=st.multiselect('Participantes',members.name.tolist(),default=members.name.tolist())
    days=r['checkins'][['account_id','day']].drop_duplicates(); days=named(days); days=days[days.participante.isin(selected)]
    if not days.empty:
        idx=pd.date_range(m['start'],m['end']); daily=days.assign(day=pd.to_datetime(days.day)).groupby(['day','participante']).size().unstack(fill_value=0).reindex(idx,fill_value=0)
        st.plotly_chart(px.line(daily.cumsum(),labels={'index':'Data','value':'Dias ativos','participante':'Participante'},title='Evolução acumulada'),width="stretch")
        st.plotly_chart(px.imshow(daily.T,aspect='auto',labels={'x':'Data','y':'Participante','color':'Check-in'},title='Calendário de atividade'),width="stretch")
    for title,key in [('Vencedores mensais','monthly'),('Vencedores semanais','weekly'),('Sequências','streaks'),('Comebacks','comebacks')]:
        st.subheader(title); t=named(r[key]); t=t[t.participante.isin(selected)]
        if key in ('monthly','weekly'): t=t[t.winner]
        elif key=='streaks': t=t.sort_values('length',ascending=False)
        else: t=t.sort_values('score',ascending=False)
        st.dataframe(t,hide_index=True,width="stretch")
with tabs[3]:
    who=st.selectbox('Participante',['Todos']+members.name.tolist()); data=named(r['checkins']); acts=named(r['activities'])
    if who!='Todos': data=data[data.participante==who]; acts=acts[acts.participante==who]
    dates=st.date_input('Intervalo',value=(m['start'],m['end']),min_value=m['start'],max_value=m['end'])
    if len(dates)==2: data=data[data.day.between(*dates)]; acts=acts[acts.day.between(*dates)]
    st.plotly_chart(px.histogram(data,x='hour',nbins=24,title='Horários dos check-ins'),width="stretch")
    st.dataframe(data.drop(columns=['lat','lon'],errors='ignore'),hide_index=True,width="stretch")
    st.subheader('Atividades estruturadas'); st.dataframe(acts,hide_index=True,width="stretch")
    if len(data):
        chosen=st.selectbox('Foto do check-in',data.checkin_id.tolist(),format_func=lambda x: str(data.loc[data.checkin_id==x,'title'].iloc[0])+' — '+str(data.loc[data.checkin_id==x,'day'].iloc[0]))
        pic=data.loc[data.checkin_id==chosen,'photo_url'].iloc[0]
        if isinstance(pic,str) and pic: st.image(pic,width=350)
        else: st.caption('Sem foto disponível.')
with tabs[4]:
    st.subheader('Cobertura dos dados'); total=max(m['checkins'],1)
    for title,key in [('Atividade estruturada','structured_checkins'),('Distância registrada','distance_checkins'),('Localização registrada','located_checkins')]:
        st.progress(m[key]/total,text=f'{title}: {m[key]}/{m["checkins"]} ({m[key]/total:.1%})')
    st.warning('Rato viajante é experimental: registros sem coordenadas não contam. Por padrão, fica fora da cerimônia.')
    st.dataframe(r['coverage'],hide_index=True,width="stretch")
    st.json(m)
    with tempfile.TemporaryDirectory() as tmp:
        export(r,tmp); buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
            for f in Path(tmp).iterdir(): z.write(f,f.name)
    st.download_button('Exportar apuração (ZIP de CSVs)',buffer.getvalue(),'apuracao.zip','application/zip')
    from exportar_publico import public_export_button
    public_export_button(r, ranks, travel)
