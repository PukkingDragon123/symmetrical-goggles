"""r12-buildings: build the realistic building shells.  blender -b -P build.py -- [name ...]

Each spec mirrors the gable() call that places it in the game (src/world/reserve/sites.ts, `model: '<name>'`): the same
w/d/e/pitch/found/porch/chimney/openings, so the game keeps its colliders, door hinges and knock targets. Writes
games/bushed/public/assets/models/buildings/<name>.glb (materials by name only: bld_* are swapped for the shared scan
materials of src/world/reserve/bmats.ts, so every building shares one set of textures) and <name>.json (door hinges,
bounds, triangle counts) for checking against the game.
"""
import os, sys, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
import arch, lib
import tower, town, ruins, trailer
from arch import lin

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))
OUT = os.path.join(ROOT, 'games', 'bushed', 'public', 'assets', 'models', 'buildings')

GREEN = (0.24, 0.36, 0.25)
CREAM = (0.93, 0.9, 0.82)
BROWN = (0.36, 0.25, 0.17)


def home(name, wall, wall_c, roof, roof_c=(1, 1, 1), trim_c=(0.93, 0.92, 0.9), **kw):
    sp = dict(name=name, w=7, d=6.5, e=2.8, pitch=0.7, found=0.6, porch=1.8, chimney=[-2.2, -2.5], wall=wall, wall_c=wall_c,
              roof=roof, roof_c=roof_c, trim_c=trim_c, attic=0.7, door_style='panel',
              open=[dict(side='f', x=1.2, door=True), dict(side='f', x=-1.6, w=1.3), dict(side='l', x=-1), dict(side='l', x=1.4),
                    dict(side='r', x=0), dict(side='b', x=-1.5), dict(side='b', x=1.6)],
              meter=('r', -2.2), vent=(1.6, -1.0))
    sp.update(kw)
    return sp


def motel_open():
    W = 26
    op = []
    for k in range(6):
        x = -W / 2 + 2.2 + k * 3.4
        op += [dict(side='f', x=x, door=True), dict(side='f', x=x + 1.4, w=1.1, y0=1.0, h=1.0)]
    op += [dict(side='f', x=W / 2 - 3.2, door=True), dict(side='f', x=W / 2 - 1.4, w=1.8, y0=0.8, h=1.3), dict(side='r', x=0, w=1.4)]
    for k in range(6):
        op.append(dict(side='b', x=W / 2 - 2.9 - k * 3.4, w=0.6, y0=1.55, h=0.5))
    op.append(dict(side='b', x=-W / 2 + 2.0, w=1.2))
    return op


SPECS = {
    # the park gate's booth: a little log kiosk with a service window, cedar shakes
    'gate_booth': dict(w=2.6, d=2.4, e=2.6, pitch=0.5, found=0.25, wall='log', log_r=0.12, trim_c=GREEN, roof='bld_shake', ov=0.4, stoop_mat='bld_stone', found_mat='bld_stone',
                       door_style='solid', door_c=GREEN, gutters=False,
                       open=[dict(side='f', x=0, w=1.5, y0=0.9, h=1.0), dict(side='l', x=-0.4, door=True), dict(side='r', x=0, w=1.0)]),
    # the ranger station: a peeled-log office with a green steel roof, a porch and a fieldstone chimney
    'ranger': dict(w=8, d=6, e=3.0, pitch=0.6, found=0.5, porch=2.2, found_mat='bld_stone', chimney=[2.4, -2], chimney_mat='bld_stone', wall='log',
                   trim_c=GREEN, roof='bld_corr', roof_c=(0.42, 0.55, 0.42), gutter_c=(0.3, 0.42, 0.3), door_style='panel', door_c=GREEN,
                   deck_c=(0.8, 0.76, 0.7), muntins=1, antenna=(-2.5, 1.0),
                   open=[dict(side='f', x=-0.8, door=True), dict(side='f', x=-2.8), dict(side='f', x=1.6, w=1.6), dict(side='l', x=0),
                         dict(side='r', x=-1), dict(side='b', x=1.5)]),
    # the campground comfort station: concrete block, low steel roof, two steel doors, high frosted windows
    'comfort': dict(w=6, d=4, e=2.6, pitch=0.35, found=0.2, wall='block', wall_c=(0.95, 0.94, 0.9), trim_c=(0.42, 0.3, 0.2),
                    roof='bld_corr', roof_c=(0.55, 0.36, 0.25), gutters=False, door_style='solid', door_c=(0.42, 0.3, 0.2), lights_all=True,
                    vent=(1.0, 0.0),
                    open=[dict(side='f', x=-1.5, door=True), dict(side='f', x=1.5, door=True), dict(side='l', x=0, y0=1.7, h=0.4),
                          dict(side='r', x=0, y0=1.7, h=0.4)]),
    # the campground outhouse: board-and-batten, a corrugated shed roof, a plank door with the moon
    'outhouse': dict(w=1.3, d=1.3, e=2.2, shed=True, shed_hi=0.3, shed_lo=-0.15, found=0.1, wall='board', wall_c=(0.82, 0.78, 0.72),
                     trim_c=(0.7, 0.62, 0.52), roof='bld_corr_rust', ov=0.25, gutters=False, door_style='plank', moon=True,
                     chimney=[0.35, -0.4], chimney_mat='pipe', pipe_r=0.05, pipe_h=0.45, nolights=True, plank_c=(0.66, 0.62, 0.58),
                     open=[dict(side='f', x=0, door=True, w=0.75, h=1.85)]),
    # the homes of Grosnez along the highway: storey-and-a-half Quebec houses with steep roofs and front porches
    'home_marcel': home('home_marcel', 'log', CREAM, 'bld_corr_rust', trim_c=(0.36, 0.3, 0.25), gable='stainlap', gable_c=(0.55, 0.42, 0.3),
                        door_c=(0.4, 0.27, 0.18), chimney_mat='bld_stone', antenna=(1.8, -1.0), found_mat='bld_stone'),
    'home_lucien': home('home_lucien', 'clap', (0.9, 0.78, 0.45), 'bld_shingle', roof_c=(0.75, 0.72, 0.7), door_c=(0.55, 0.15, 0.12),
                        shutters=(0.22, 0.34, 0.24)),
    'home_hollis': home('home_hollis', 'clap', (0.62, 0.72, 0.8), 'bld_corr', roof_c=(0.72, 0.72, 0.72), door_c=(0.2, 0.28, 0.38), antenna=(-1.6, -1.2)),
    'home_gagnon': home('home_gagnon', 'clap', (0.62, 0.2, 0.15), 'bld_shingle', roof_c=(0.62, 0.6, 0.6), door_c=(0.93, 0.92, 0.9),
                        shutters=(0.93, 0.92, 0.9), chimney_mat='bld_brick'),
    # Esko's trapper cabin: a shed-roofed log cabin, a plank door, a stovepipe
    'esko': dict(w=4.6, d=4.0, e=2.3, shed=True, shed_hi=0.35, shed_lo=-0.3, found=0.35, wall='log', log_r=0.14, trim_c=(0.55, 0.45, 0.35),
                 roof='bld_shake', roof_c=(0.62, 0.62, 0.62), gutters=False, door_style='plank', chimney=[1.6, -1.4], chimney_mat='pipe',
                 nolights=True, stoop_mat='bld_stone', plank_c=(0.7, 0.66, 0.62), found_mat='bld_stone',
                 open=[dict(side='f', x=-0.9, door=True, w=0.8, h=1.8), dict(side='f', x=1.1, w=0.7, h=0.6, y0=1.0),
                       dict(side='l', x=0, w=0.5, h=0.5, y0=1.1)]),
    # the Motel du Huard: a 1960s roadside strip, stained cedar siding, a covered walk, room doors in a row
    'motel': dict(w=26, d=7, e=2.9, pitch=0.33, hip=True, found=0.3, porch=2.0, wall='stain', wall_c=(0.62, 0.45, 0.32), trim_c=(0.93, 0.92, 0.9),
                  roof='bld_shingle', roof_c=(0.55, 0.5, 0.48), door_style='solid', door_c=(0.26, 0.4, 0.3), lights_all=False,
                  muntins=0, open=motel_open(), meter=('l', 1.5), ac=True),
}


def mats_create():
    for name in arch.ORDER:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes.get('Principled BSDF')
        if b:
            b.inputs['Roughness'].default_value = 0.85


def motel_ac(b):
    """through-wall air conditioners under the room windows (1960s strip motels all have them)"""
    g = b.g
    M, L = arch.wall_frame(b.sp, 'f')
    with g.at(M):
        for h in arch.holes_of(b.sp, 'f'):
            if h['door'] or h['u1'] - h['u0'] > 1.5:
                continue
            uc = (h['u0'] + h['u1']) / 2
            with g.tinted((0.82, 0.8, 0.74)):
                g.boxat('bld_metal', uc, h['y0'] - 0.36, 0.17, 0.62, 0.38, 0.34)
            with g.tinted((0.25, 0.25, 0.25)):
                for k in range(7):
                    g.boxat('bld_metal', uc - 0.24 + k * 0.08, h['y0'] - 0.36, 0.345, 0.012, 0.28, 0.012)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    names = [a for a in args if not a.startswith('--')] or list(SPECS) + ['tower', 'ruins', 'trailer', 'town_canopy'] + list(town.SPECS)
    os.makedirs(OUT, exist_ok=True)
    for name in names:
        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats_create()
        if name == 'tower':
            g, tcols, extra = tower.build()
            b = type('B', (), {})()
            b.doors, b.cols, b.R, b.F, b.E = [], tcols, tower.TH + 3.1, tower.TH, tower.TH + 2.32
        elif name == 'trailer':
            g, d = trailer.build()
            b = arch.Building(dict(name=name, w=trailer.W, d=trailer.D, e=trailer.YT, found=trailer.F, door_style='solid',
                                   door_c=(0.9, 0.87, 0.8)), seed=5)
            b.g = g
            b.doors = [d]
            b.R, b.E = trailer.YT, trailer.YT
            b.door_leaf(d)
        elif name == 'ruins':
            g, rcols = ruins.build()
            b = type('B', (), {})()
            b.doors, b.cols, b.R, b.F, b.E = [], rcols, 3.0, 0.0, 2.0
        elif name == 'town_canopy':
            g = town.canopy()
            b = type('B', (), {})()
            b.doors, b.cols, b.R, b.F, b.E = [], [], 5.45, 0.0, 4.7
        elif name in town.SPECS:
            b = town.make(name, sum(map(ord, name)))
            g = b.build()
        else:
            sp = dict(SPECS[name]); sp['name'] = name
            b = arch.Building(sp, seed=sum(map(ord, name)))
            g = b.build()
            if sp.get('ac'):
                motel_ac(b)
        objs = []
        nodes = sorted(set(k[0] for k in g.parts))
        meta = {'doors': b.doors, 'cols': b.cols, 'nodes': {}, 'R': b.R, 'E': b.E, 'F': b.F}
        for nd in nodes:
            ob = lib.build_object(g, nd, arch.ORDER, name=nd)
            if ob is None:
                continue
            if nd.startswith('door_'):
                d = b.doors[int(nd.split('_')[1])]
                ob.location = tuple(lib.g2b(np.array([[d['x'], d['y'], d['z']]]))[0])
                ob.rotation_euler = (0, 0, d['ry'])
            if nd == 'shell':
                ob['bld'] = json.dumps({'cols': b.cols, 'doors': [{k: d[k] for k in ('x', 'y', 'z', 'ry', 'w', 'h')} for d in b.doors], 'R': b.R, 'F': b.F, 'E': b.E})
            objs.append(ob)
            meta['nodes'][nd] = lib.tri_count(ob)
        bpy.ops.object.select_all(action='DESELECT')
        for ob in objs:
            ob.select_set(True)
        path = os.path.join(OUT, name + '.glb')
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
                                  export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='NONE',
                                  export_tangents=False, export_extras=True, export_materials='EXPORT')
        json.dump(meta, open(os.path.join(OUT, name + '.json'), 'w'), indent=1)
        print('[bld]', name, 'tris', sum(meta['nodes'].values()), meta['nodes'], os.path.getsize(path) // 1024, 'KB', round(time.time() - t0, 1), 's', flush=True)


if __name__ == '__main__':
    main()
