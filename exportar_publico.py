"""Gera um pacote de publicação apenas com resultados agregados."""
from io import BytesIO
from pathlib import Path
import json
import zipfile
import pandas as pd
from PIL import Image, ImageOps
from retrospectiva import retrospective
from photo_awards import CATEGORIES

ROOT = Path(__file__).resolve().parent
PHOTO_CATEGORIES = set(CATEGORIES.values())

def build_package(r, ranks, include_travel=False, include_photos=False):
    missing = PHOTO_CATEGORIES.difference(ranks)
    if missing:
        raise ValueError('Atualize os votos antes de exportar. Faltam: '+', '.join(sorted(missing)))
    m = r['metadata']
    payload = {
        'start': str(m['start']), 'end': str(m['end']),
        'participants': len(r['members']), 'checkins': int(m['checkins']),
        'stats': retrospective(r), 'categories': {},
    }
    output = BytesIO()
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as z:
        for filename in ('app_publico.py', 'ceremony_visual.py'):
            z.write(ROOT / filename, filename)
        z.writestr('requirements.txt', 'streamlit>=1.52,<2\n')
        for k, df in ranks.items():
            if 'experimental' in k and not include_travel:
                continue
            is_photo = k in PHOTO_CATEGORIES
            rows = []
            for _, row in df.iterrows():
                awarded = bool(row['awarded'])
                if is_photo and not awarded:
                    continue
                item = {'name': str(row['name']), 'rank': int(row['rank']),
                        'value': float(row['value']), 'unit': str(row['unit']),
                        'awarded': awarded}
                if is_photo:
                    item['percent'] = float(row['percent'])
                    if include_photos:
                        item['caption'] = str(row.get('caption', ''))
                        photo = Path(row['image'])
                        img = BytesIO()
                        with Image.open(photo) as im:
                            im = ImageOps.exif_transpose(im).convert('RGB')
                            im.thumbnail((1800, 1800))
                            im.save(img, 'JPEG', quality=88)
                        dest = f'fotos/{len(payload["categories"])}_{len(rows)}.jpg'
                        z.writestr(dest, img.getvalue())
                        item['image'] = dest
                rows.append(item)
            payload['categories'][k] = rows
        z.writestr('resultados.json', json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
    return output.getvalue()

def public_export_button(r, ranks, travel):
    import streamlit as st
    st.divider()
    st.subheader('Publicar resultado para o grupo')
    st.caption('Gera um site independente: retrospectiva, premiados e ranking agregado das categorias esportivas. Não inclui o JSON original, os votos individuais nem os secrets.')
    photos = st.checkbox('Incluir fotos e legendas vencedoras (com autorização para publicação)')
    confirmed = st.checkbox('Confirmo que os dados e os votos acima são os resultados finais e que posso compartilhar os nomes e resultados.')
    if not confirmed:
        return
    try:
        data = build_package(r, ranks, include_travel=travel, include_photos=photos)
        st.download_button('Baixar site público (ZIP)', data, 'gymrats_site_publico.zip', 'application/zip', type='primary')
    except Exception as e:
        st.error(f'Não foi possível gerar o pacote: {e}')
