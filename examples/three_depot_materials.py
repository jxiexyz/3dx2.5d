"""Material direction comparison on the same Riso actor, set and native lenses."""
import argparse
from pathlib import Path
from kampung.model import episode,write,load
from kampung.style import json_read
from .three_depot_hamlet_trial import author as depot


def bind(target,field,**assignments):
    return {'target':target,field:assignments}


def design():
    return dict(earth='dusty_tan',cover='yard_grass',cool_shadows=.90,air='#9caaad',
        bindings=[
            bind('kanopi','roles',timber='dark_support',edge='dark_clay',
                 roof='zinc_olive',rear='cream_plaster',concrete='pale_terrace',mezz='aged_plank'),
            bind('isi_ulang','roles',counter='counter_wood',legs='cool_legs',
                 panel='steel_teal',label='zinc_gray'),
            bind('nama_depot','roles',trim='aged_plank'),
            *[bind(k,'roles',blue='blue_jug',blue_dark='teal_jug',blue_light='lit_jug',cap='ochre_cap')
              for k in ('galon_1','galon_2','galon_3','galon_siap')],
            bind('jalur_depot','slots',color='ochre_tread'),
            bind('gang_kebun','slots',color='beige_tread'),
            bind('rumah_teras_timur','slots',wall='olive_plaster',roof='terracotta'),
            bind('rumah_jalan_belok','slots',wall='gray_plaster',roof='zinc_gray'),
            bind('rumah_di_batas_kebun','slots',wall='olive_plaster',roof='zinc_olive'),
            bind('serambi_lintasan','slots',wall='beige_plaster',roof='dark_clay'),
            bind('rumah_pagar_barat','slots',wall='cream_plaster',roof='charcoal_tile'),
            bind('rumah_dapur_barat','slots',wall='beige_plaster',roof='terracotta'),
            bind('rumah_atas_gang','slots',wall='gray_plaster',roof='zinc_gray'),
            bind('ketapang','slots',leaf_color='dusty_leaf',stem_color='aged_plank'),
            bind('bambu_belakang','slots',leaf_color='bamboo_leaf',stem_color='bamboo_fence'),
            bind('ompreng_jauh','slots',leaf_color='distant_leaf'),
            bind('tepi_jalan','slots',leaf_color='banana_leaf'),
            bind('pekarangan_pisang','slots',leaf='banana_leaf',stem='bamboo_fence'),
            bind('daun_di_belakang','slots',leaf='distant_leaf'),
            bind('batas_dusun','slots',leaf='bamboo_leaf',stem='aged_plank'),
        ])


def riso(ep):
    rows=json_read(ep/'cast.json')
    yadi=rows[0]
    yadi.update(illustration=dict(version='kampung_riso',model='rana',
        palette=dict(skin_base=yadi['skin'],hair='#201c1b',shirt_base='#bea082',pants='#283638')))
    write(ep/'cast.json',rows)


def apply(ep):
    old=json_read(ep/'worlds.json')
    old[0]['environment']['material_design']=design()
    write(ep/'worlds.json',old)
    load(ep)


def author(ep,control=False,source=None):
    depot(ep,False,source)
    riso(ep)
    if not control:apply(ep)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--episode',required=True)
    ap.add_argument('--control',action='store_true')
    ap.add_argument('--source',type=Path)
    a=ap.parse_args()
    author(episode(a.episode),a.control,a.source)
