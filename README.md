# Ratos de Chandon Awards — motor de apuração
Python 3.10+.

```bash
pip install -r requirements.txt
python rankings.py challenge-data.json
```

O JSON original não está incluído. Coloque-o na pasta do código ou informe o caminho completo. Os CSVs são gravados em `exports/` e substituídos a cada execução. A data de referência padrão é o último check-in observado; informe `--as-of 2026-12-26` somente se a exportação cobrir todo o dia 26.

```python
from rankings import apurate
result = apurate('challenge-data.json')
print(result['rankings']['Vencedor do ano'])
```

Regras: dias distintos na data local do check-in; semanas segunda a domingo; períodos parciais com atividade também contam (provisórios enquanto não encerrados); períodos sem atividade não geram vencedores. Empates com valor positivo recebem vitória. Horários estritos, antes de 07:00 e depois de 19:00; um check-in por contagem, início da primeira atividade ou occurred_at. Rei da corrida: soma das distâncias válidas de running, sem esteira. Rato quilométrico: soma de todas as distâncias positivas registradas, independentemente da modalidade, inclusive corrida. Milhas convertidas para km. A distância total do check-in só é utilizada quando nenhuma atividade estruturada contém distância válida, evitando dupla contagem. Participantes sem distância válida não entram nesses rankings. Comeback após atividade anterior e hiato de 14 dias, janela de 28 dias a partir do retorno, mínimo 12 dias ativos, janela completa. Localização details ou EXIF, raio de 50 km do centro do Rio, sem geocodificação externa. Dados faltantes não são imputados. O fuso padrão quando ausente/inválido é America/Sao_Paulo. Os CSVs contêm dados pessoais e devem permanecer privados.

### Rato polivalente
Conta modalidades distintas em `check_in_activities.platform_activity`, excluindo valores ausentes, vazios e `other`. Modalidades diferentes do GymRats permanecem separadas. O ranking inclui a lista de modalidades para auditoria.

### Ganhadores por casal
Edite `casais.txt` (UTF-8), um casal por linha, no formato `Nome 1;Nome 2`. Linhas vazias e comentários iniciados por `#` são ignorados. Nomes devem corresponder aos do GymRats (maiúsculas/minúsculas são ignoradas; acentos e emojis são preservados). Nomes desconhecidos, ambíguos ou participantes repetidos geram erro. A pontuação é a soma dos dias ativos individuais; treinos de ambos no mesmo dia valem dois pontos. Empates positivos recebem vitória. Sem casais cadastrados, não há vencedor. O arquivo `exports/couples.csv` contém os totais individuais e combinados. A categoria também integra rankings.csv e winners.csv. Para usar outro arquivo: `python rankings.py challenge-data.json --couples outro.txt`. Em Python: `apurate('challenge-data.json', couples_path='outro.txt')`.

## Dashboard Streamlit

Instale `pip install -r requirements.txt` e execute `streamlit run app.py`.
Coloque `challenge-data.json` ao lado de `app.py` ou carregue pela barra lateral.
Edite `casais.txt` ou carregue outro TXT pela interface. O exemplo está comentado.
Modo Apuração: Awards, Rankings, Histórico, Check-ins e Auditoria (download ZIP dos CSVs).
Modo Cerimônia: anúncios individuais, com pódio geral em ordem bronze, prata, ouro.
Rato viajante fica fora da cerimônia por padrão; pode ser habilitado pela barra lateral.
O arquivo `awarded.csv` inclui o pódio geral; `winners.csv` continua contendo somente primeiros lugares.
Não hospede publicamente o JSON ou o painel sem controle de acesso.

## Retrospectiva da cerimônia (v4)
Antes dos prêmios, o modo Cerimônia apresenta estatísticas coletivas, uma por tela, com revelação pelo botão Revelar. As comparações são recalculadas a partir dos dados filtrados. O módulo `retrospectiva.py` contém os títulos, cálculos e curiosidades. Duração, calorias e passos usam o total do check-in quando positivo, com fallback para a soma das atividades estruturadas; duração em minutos é o último fallback. Distância usa a mesma base do Rato quilométrico. A cobertura é exibida nas notas; ausência de dados não significa ausência de exercício. Calorias são gasto energético registrado, não ingestão alimentar. Meses parciais são incluídos. A retrospectiva não exibe mais passos. As comparações usam 430 km por trecho Rio–São Paulo, gasolina de 7.800 kcal/L e carro de 15 km/L (hipóteses ilustrativas ajustáveis em retrospectiva.py). São exibidas todas as datas empatadas no recorde diário e todos os dias sem check-in no período de apuração.

## V5 — Visual da cerimônia
Copie app.py e ceremony_visual.py para a pasta atual. O módulo novo gera cartões HTML/CSS e desenhos SVG locais; não exige novos pacotes. As datas e valores são calculados a partir dos dados, sem números fixos (exceto referências ilustrativas). A apuração não foi alterada.

## Votação popular (V6)
Copie a pasta Premiacoes original (com as quatro subpastas de finalistas) e o index.csv original para junto de app.py. O CSV usa a coluna index; os IDs são normalizados para quatro dígitos. Os votos são listas de IDs (1 a 5 por categoria). Todas as fotos finalistas, inclusive as sem votos, entram no ranking; votos com IDs fora da categoria geram erro. Configure .streamlit/secrets.toml com [supabase], url e key com acesso autorizado de leitura; não publique o arquivo. Em Votação popular clique Atualizar votos do Supabase. O snapshot fica na sessão e é descartado se a atualização falhar. Nenhuma conexão real foi testada aqui. Atualize o Streamlit com pip install -r requirements.txt.
