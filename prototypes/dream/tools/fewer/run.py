import sys, json; sys.path.insert(0, sys.argv[1]); from fit import *; from measure import *; from quant import *; from pack import price, settle; from dag import arrange;
if __name__ == '__main__':
    C, name, tag = sys.argv[1:4]; o = dict(to=14000, art=.5, frac=.08, steps=10, wide=1.5, cycles=4, move=.06, settle=60, final=300, fade=False, lr=1., allow=.3, even=.6, face=1., share=.3, resize=1., passes=8, spec={}); o.update(json.loads(sys.argv[4])); spec = {**SPEC, **o['spec']}; t0 = time.time(); paint = KIND[name] == 0; rng = np.random.default_rng(5)
    ref = np.load(C+'/data/ref2.npz')[name]; L = Layer(name, ref, art=o['art'] if paint else 0, even=o['even'], face=o['face']); L.share = o['share']; say = lambda s: print(f'{tag} {time.time()-t0:4.0f}s {s}', flush=True)
    P = (np.load(f"{C}/out/{o['start']}.npy") if 'start' in o else ref).copy(); P = P if P.shape[1] == 11 else np.column_stack([P, np.zeros(len(P), np.float32)]); ad = Adam(len(P)); ad.fade = paint and o['fade']; ad.LR = ad.LR.copy(); ad.LR[5] *= o['resize']; snap = snapper(spec, paint)
    def sort(P): k = arrange(P, spec, o['allow'], o['passes'])[0]; ad.keep(k); return P[k].copy()
    if len(P) > o['to']*o['wide']: P = prune(L, P, ad, int(o['to']*o['wide']), o['frac']*1.5, o['steps'])
    P = sort(P); refine(L, P, ad, o['settle'], 1, .7); say(f'sorted {len(P)} {L.psnr(P)[:4]}')
    P = prune(L, P, ad, o['to'], o['frac'], o['steps'], .8*o['lr'])
    for c in range(o['cycles']): P = grow(L, P, ad, int(o['to']*o['move']), rng); P = sort(P); refine(L, P, ad, o['settle'], .8*o['lr'], .6); P = prune(L, P, ad, o['to'], .02, 6, .6); say(f'cycle {c} {L.psnr(P)[:4]}')
    L.fixed = True
    say(f'before rounding {L.psnr(P)[:4]}')
    for part in range(4): P = sort(P); refine(L, P, ad, o['final']//6, .6*.75**part, .6*.75**(part+1), snap)
    say(f'rounded {L.psnr(snap(P))[:4]}'); P = sort(P); say(f'sorted {L.psnr(snap(P))[:4]}'); P = settle(snap(P), spec, paint=paint); held = P[:, [0, 1, 5]]
    def hold(P): P[:, [0, 1, 5]] = held; return P
    for part in range(o['final']//3): refine(L, hold(P), ad, 1, .3*.05**(part/(o['final']//3)), 1, snap)
    P = settle(snap(hold(P)), spec, 0, paint); np.save(f'{C}/out/{tag}.npy', P); size, bits = price(P, spec, paint); A = L.targets[0] if not o['art'] or not paint else call(ref, ref[:, 9], KIND[name]); B = L.render(P, L.views[0])
    if name == 'shadow': A, B = [np.repeat(x[..., 3:4], 4, 2) for x in (A, B)]
    rows = [f'{tag} {name} {len(P)} strokes {size/1024:.1f} KB {size*8/len(P):.1f} bits {time.time()-t0:.0f}s', f'  views {L.psnr(P)}', f'  bits {bits}', '  all  '+show(compare(A, B, (A[..., 3] > .5) if name == 'man' else (A[..., 3] > .02) if name in ('ghost', 'shadow') else None))]
    if name == 'man': rows.append('  face '+show(compare(A, B, FACEMASK)))
    if name == 'room': full = np.dstack([np.load(C+'/data/target.npz')['room'], np.ones((H, W), np.float32)]); rows.append('  art  '+show(compare(full, B)))
    if name == 'man': art = np.repeat(np.load(C+'/data/art.npz')[name].astype(np.float32)[..., None], 3, 2); hard = trust(art[..., 0], A) > .5; rows.append('  art  '+show(compare(art, B, hard)));
    if name == 'man': rows.append('  art face '+show(compare(art, B, hard & FACEMASK)))
    print('\n'.join(rows), flush=True); open(C+'/ledger.txt', 'a').write('\n'.join(rows)+'\n  '+json.dumps(o)+'\n')
