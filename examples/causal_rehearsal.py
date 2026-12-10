"""Opt-in story causality rehearsals. Authors sources, not approvals."""
import argparse

from kampung.model import episode, write,untouched_story
from kampung.style import ROOT, json_read
from . import narrative_rehearsals


def ledger(kind):
    if kind == 'trail':
        return dict(
            drivers=[
                dict(beat='lampu_memanggil', actor='dani', presentation='withheld', result='information',
                     routine='Dani routinely checks his own guide mark when he comes home.',
                     why_now='This is the point where the marker should answer which route he needs.',
                     trigger=dict(beat='kenal_tanda', channel='picture'),
                     orientation='Cut from the questioned marker to the knot he tied earlier in evening light, then return to the route.',
                     consequences_in=['bayang_pasangan']),
                dict(beat='putuskan_tidak', actor='dani', presentation='witnessed', result='choice',
                     routine='He uses his familiar route until the marker no longer guides safely.',
                     why_now='The distinct knot lies on the wrong figure; retreat can still prevent a wrong turn.',
                     trigger=dict(beat='bayang_pasangan', channel='picture'))],
            topics=[], topic_bridges=[])

    entry = dict(beat='duduk', actor='mira', presentation='witnessed', result='relationship',
                 routine='Sepulang kerja, Mira biasanya singgah sebentar, lalu bereskan barangnya sendiri.',
                 why_now='Tawaran teh di luar bingkai memperlihatkan bahwa Ibu masih menunggu. Bangku menjadi ajakan.',
                 trigger=dict(beat='jawaban', channel='dialogue', cue='teh_untukmu'))
    topics = [dict(cue='teh_untukmu',thread='teh'), dict(cue='belum_tidur',thread='ibu_masih_bangun')]
    bridge = {'from':'teh_untukmu','to':'belum_tidur','source':dict(beat='jawaban',channel='dialogue',cue='teh_untukmu'),
              'reason':'Dengar Ibu menyisihkan cangkir yang masih hangat. Mira spontan sadar Ibu sengaja belum tidur.'}
    return dict(drivers=[entry], topics=topics, topic_bridges=[] if kind == 'jump' else [bridge])


def author(ep, kind):
    narrative_rehearsals.author(ep, 'trail' if kind == 'trail' else 'room')
    p = ep / 'project.json'
    write(p, {**json_read(p),'script_causality':True})
    p = ep / 'narrative.json'
    write(p, {**json_read(p),'causality':ledger(kind)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--episode', required=True)
    parser.add_argument('--kind', choices=('room','trail','jump'), default='room')
    args = parser.parse_args()
    ep = episode(args.episode)
    if not untouched_story(ep):
        raise ValueError('Run init --causal on a fresh episode; this example does not replace existing authored work.')
    author(ep, args.kind)
