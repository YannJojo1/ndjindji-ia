"""Bibliothèque d'expressions (mélanges de clés de forme) et planche de contrôle."""
E = {
 'neutre':  {'mouth-corner-puller': .15, 'eye-SS-opened-up': .1},
 'effort':  {'mouth-pursing': .25, 'eyebrows-SS-down': .7, 'mouth-retraction': .5, 'eye-SS-opened-up': .5, 'mouth-part-later': .4},
 'decue':   {'eyebrows-SS-inner-up': 1.1, 'mouth-depression': .9, 'mouth-elevation': .3},
 'curieux': {'eyebrows-SS-up': .6, 'eyebrows-left-extern-up': .5, 'eye-SS-opened-up': .5, 'mouth-corner-puller': .15},
 'amuse':   {'mouth-corner-puller': .75, 'eyebrows-SS-up': .35, 'eye-SS-slit': .25},
 'sourire': {'mouth-corner-puller': 1.0, 'mouth-part-later': .5, 'mouth-open': .12, 'eye-SS-slit': .35, 'eyebrows-SS-up': .3},
 'surprise':{'eyebrows-SS-up': 1.2, 'eyebrows-SS-inner-up': .4, 'eye-SS-opened-up': 1.1, 'mouth-open': .45, 'mouth-pursing': .2},
 'joie':    {'mouth-corner-puller': 1.15, 'mouth-open': .42, 'mouth-part-later': .5, 'eyebrows-SS-up': .8, 'eye-SS-opened-up': .3, 'mouth-elevation': .3},
 'rire':    {'mouth-corner-puller': 1.2, 'mouth-open': .5, 'mouth-part-later': .6, 'mouth-elevation': .45, 'eye-SS-slit': .5, 'eye-SS-closure': .55, 'eyebrows-SS-up': .55, 'nose-SS-elevation': .3},
}
def expand(d):
    o = {}
    for k, v in d.items():
        for q in ([k.replace('SS', 'left'), k.replace('SS', 'right')] if 'SS' in k else [k]): o[q] = o.get(q, 0)+v
    return o
if __name__ == '__main__':
    from cast import *
    init(); who = sys.argv[1]; c = junior() if who == 'j' else girl(); e = c.eye['l'][0]; studio_light()
    camera((.25, -1.5, e[2]+.03), (0, 0, e[2]-.03*c.hk), 105/c.hk**.5); s = setup_cycles(300, 360, 8)
    for i, (n, d) in enumerate(E.items()): expr_zero(c); mix(c, **d); still(SCR+f'/ex/{who}{i}.png')
